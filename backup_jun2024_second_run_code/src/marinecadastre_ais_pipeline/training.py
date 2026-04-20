from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import numpy as np
import pandas as pd
import torch
import yaml
from sklearn.model_selection import KFold
from torch.nn.utils import clip_grad_norm_
from torch.utils.data import DataLoader, Dataset

from .common import ensure_dir, write_json
from .config import PipelineConfig
from .models import SequenceRegressor

LOGGER = logging.getLogger(__name__)

FEATURE_NAMES = ["lat", "lon", "cog", "sog"]


@dataclass(slots=True)
class StandardizationStats:
    mean: np.ndarray
    std: np.ndarray


class TrajectorySequenceDataset(Dataset):
    def __init__(self, sequences: list[np.ndarray]) -> None:
        self.sequences = sequences

    def __len__(self) -> int:
        return len(self.sequences)

    def __getitem__(self, index: int) -> np.ndarray:
        return self.sequences[index]


def _collate_sequences(batch: list[np.ndarray]) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    lengths = torch.tensor([len(item) - 1 for item in batch], dtype=torch.long)
    max_len = int(lengths.max().item())
    inputs = torch.zeros((len(batch), max_len, 4), dtype=torch.float32)
    targets = torch.zeros((len(batch), max_len, 4), dtype=torch.float32)
    mask = torch.zeros((len(batch), max_len), dtype=torch.float32)
    for row, sequence in enumerate(batch):
        input_seq = sequence[:-1]
        target_seq = sequence[1:]
        seq_len = len(input_seq)
        inputs[row, :seq_len] = torch.from_numpy(input_seq.astype(np.float32))
        targets[row, :seq_len] = torch.from_numpy(target_seq.astype(np.float32))
        mask[row, :seq_len] = 1.0
    return inputs, targets, mask


def _detect_device(config: PipelineConfig) -> torch.device:
    requested = config.training.device.lower()
    if requested == "cpu":
        return torch.device("cpu")
    if requested == "cuda":
        return torch.device("cuda")
    if requested == "mps":
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def _load_group_mapping(path: Path) -> dict[str, list[int]]:
    if not path.exists():
        raise FileNotFoundError(f"Group mapping file not found at {path}. Run export-cluster-review and fill it first.")
    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}
    groups = payload.get("groups", {})
    return {str(name): [int(cluster_id) for cluster_id in cluster_ids] for name, cluster_ids in groups.items() if cluster_ids}


def _load_grouped_trajectories(config: PipelineConfig) -> dict[str, list[dict[str, object]]]:
    clustered_path = config.paths.clustering_dir / "clustered_trajectories.parquet"
    if not clustered_path.exists():
        raise FileNotFoundError(f"Clustered trajectories file not found at {clustered_path}.")
    frame = pd.read_parquet(clustered_path)
    mapping = _load_group_mapping(config.paths.review_dir / "group_mapping.yaml")

    grouped: dict[str, list[dict[str, object]]] = {group_name: [] for group_name in mapping}
    for row in frame.itertuples(index=False):
        cluster_id = int(row.cluster_id)
        for group_name, cluster_ids in mapping.items():
            if cluster_id in cluster_ids:
                sequence = np.column_stack(
                    [
                        np.asarray(row.lat_seq, dtype=float),
                        np.asarray(row.lon_seq, dtype=float),
                        np.asarray(row.cog_seq, dtype=float),
                        np.asarray(row.sog_seq, dtype=float),
                    ]
                )
                grouped[group_name].append(
                    {
                        "trajectory_id": str(row.trajectory_id),
                        "sequence": sequence,
                    }
                )
                break
    return {group_name: sequences for group_name, sequences in grouped.items() if sequences}


def _compute_standardization(sequences: list[np.ndarray]) -> StandardizationStats:
    stacked = np.concatenate(sequences, axis=0)
    mean = stacked.mean(axis=0)
    std = stacked.std(axis=0)
    std[std == 0.0] = 1.0
    return StandardizationStats(mean=mean, std=std)


def _apply_standardization(sequence: np.ndarray, stats: StandardizationStats) -> np.ndarray:
    return (sequence - stats.mean) / stats.std


def _masked_mse(predictions: torch.Tensor, targets: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    per_step = ((predictions - targets) ** 2).mean(dim=-1)
    return (per_step * mask).sum() / mask.sum().clamp_min(1.0)


def _iter_epochs(epochs: int) -> Iterator[int]:
    for epoch in range(1, epochs + 1):
        yield epoch


def _train_single_fold(
    model_name: str,
    train_sequences: list[np.ndarray],
    config: PipelineConfig,
    device: torch.device,
) -> tuple[SequenceRegressor, list[dict[str, float]]]:
    dataset = TrajectorySequenceDataset(train_sequences)
    loader = DataLoader(
        dataset,
        batch_size=config.training.batch_size,
        shuffle=True,
        collate_fn=_collate_sequences,
    )

    model = SequenceRegressor(
        model_name=model_name,
        input_size=4,
        hidden_size=config.training.hidden_size,
        num_layers=config.training.num_layers,
    ).to(device)

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=config.training.learning_rate,
        betas=(config.training.adam_beta1, config.training.adam_beta2),
        eps=config.training.adam_eps,
        weight_decay=config.training.weight_decay,
    )
    history: list[dict[str, float]] = []

    for epoch in _iter_epochs(config.training.epochs):
        model.train()
        epoch_loss = 0.0
        batches = 0
        for inputs, targets, mask in loader:
            inputs = inputs.to(device)
            targets = targets.to(device)
            mask = mask.to(device)
            optimizer.zero_grad(set_to_none=True)
            predictions, _ = model(inputs)
            loss = _masked_mse(predictions, targets, mask)
            loss.backward()
            clip_grad_norm_(model.parameters(), config.training.gradient_clip)
            optimizer.step()
            epoch_loss += float(loss.item())
            batches += 1

        if epoch == config.training.learning_rate_after_epoch:
            for group in optimizer.param_groups:
                group["lr"] *= config.training.learning_rate_decay

        history.append(
            {
                "epoch": float(epoch),
                "train_loss": epoch_loss / max(batches, 1),
                "learning_rate": float(optimizer.param_groups[0]["lr"]),
            }
        )
    return model, history


def _save_stats(path: Path, stats: StandardizationStats) -> None:
    write_json(path, {"mean": stats.mean.tolist(), "std": stats.std.tolist()})


def train_models(config: PipelineConfig) -> None:
    ensure_dir(config.paths.training_dir)
    grouped = _load_grouped_trajectories(config)
    device = _detect_device(config)
    LOGGER.info("Training on device %s", device)

    manifest: dict[str, object] = {"device": str(device), "groups": {}}
    rng = np.random.default_rng(config.random_seed)
    torch.manual_seed(config.random_seed)

    for group_name, items in grouped.items():
        if len(items) < config.training.folds:
            LOGGER.warning(
                "Skipping group %s because it only has %d trajectories (< %d folds).",
                group_name,
                len(items),
                config.training.folds,
            )
            continue

        group_dir = ensure_dir(config.paths.training_dir / group_name)
        trajectory_ids = [item["trajectory_id"] for item in items]
        sequences = [item["sequence"] for item in items]
        indices = np.arange(len(items))
        rng.shuffle(indices)
        kfold = KFold(n_splits=config.training.folds, shuffle=True, random_state=config.random_seed)

        group_manifest: dict[str, object] = {"trajectory_ids": trajectory_ids, "models": {}}
        for model_name in config.training.models:
            model_dir = ensure_dir(group_dir / model_name)
            fold_entries: list[dict[str, object]] = []
            for fold_index, (train_idx, val_idx) in enumerate(kfold.split(indices), start=1):
                train_indices = indices[train_idx]
                val_indices = indices[val_idx]
                train_sequences_raw = [sequences[idx] for idx in train_indices]
                stats = _compute_standardization(train_sequences_raw)
                train_sequences = [_apply_standardization(seq, stats) for seq in train_sequences_raw]
                val_ids = [trajectory_ids[idx] for idx in val_indices]
                train_ids = [trajectory_ids[idx] for idx in train_indices]

                model, history = _train_single_fold(model_name, train_sequences, config, device)
                fold_dir = ensure_dir(model_dir / f"fold_{fold_index}")
                torch.save(model.state_dict(), fold_dir / "model.pt")
                _save_stats(fold_dir / "scaler.json", stats)
                write_json(
                    fold_dir / "split.json",
                    {"train_ids": train_ids, "val_ids": val_ids},
                )
                pd.DataFrame(history).to_csv(fold_dir / "history.csv", index=False)
                fold_entries.append(
                    {
                        "fold": fold_index,
                        "train_ids": train_ids,
                        "val_ids": val_ids,
                    }
                )
                LOGGER.info("Trained %s / %s / fold_%d", group_name, model_name, fold_index)

            group_manifest["models"][model_name] = fold_entries
        manifest["groups"][group_name] = group_manifest

    write_json(config.paths.training_dir / "training_manifest.json", manifest)
