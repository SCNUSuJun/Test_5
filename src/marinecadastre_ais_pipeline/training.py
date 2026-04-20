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

from .common import advisory_lock, ensure_dir, read_json, write_json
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
    grouped = {group_name: sequences for group_name, sequences in grouped.items() if sequences}
    return _maybe_add_global_baseline_group(grouped, config)


def _maybe_add_global_baseline_group(
    grouped: dict[str, list[dict[str, object]]],
    config: PipelineConfig,
) -> dict[str, list[dict[str, object]]]:
    if not config.training.global_baseline_enabled:
        return grouped

    global_name = config.training.global_baseline_name
    if global_name in grouped:
        raise ValueError(
            f"Global baseline group name {global_name!r} collides with an existing group mapping entry."
        )

    global_items: list[dict[str, object]] = []
    seen_ids: set[str] = set()
    for items in grouped.values():
        for item in items:
            trajectory_id = str(item["trajectory_id"])
            if trajectory_id in seen_ids:
                continue
            seen_ids.add(trajectory_id)
            global_items.append(item)

    if not global_items:
        return grouped

    augmented = dict(grouped)
    augmented[global_name] = global_items
    return augmented


def _models_for_group(config: PipelineConfig, group_name: str) -> list[str]:
    if config.training.global_baseline_enabled and group_name == config.training.global_baseline_name:
        return config.training.global_baseline_models
    return config.training.models


def _online_models_for_group(config: PipelineConfig, group_name: str) -> list[str]:
    if config.training.global_baseline_enabled and group_name == config.training.global_baseline_name:
        return config.training.global_baseline_online_models
    return config.training.online_models


def resolve_training_output_dir(config: PipelineConfig) -> Path:
    base_dir = config.paths.training_dir
    namespace = config.training.output_namespace
    if not namespace:
        return base_dir
    return base_dir / "_namespaced" / namespace


def _is_complete_fold_dir(path: Path) -> bool:
    required = ["model.pt", "scaler.json", "split.json", "history.csv"]
    return all((path / name).exists() for name in required)


def _load_existing_fold_entry(fold_dir: Path, fold_index: int) -> dict[str, object]:
    split = read_json(fold_dir / "split.json")
    return {
        "fold": fold_index,
        "train_ids": [str(item) for item in split["train_ids"]],
        "val_ids": [str(item) for item in split["val_ids"]],
    }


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


def _evaluate_sequence_loss(
    model: SequenceRegressor,
    sequences: list[np.ndarray],
    batch_size: int,
    device: torch.device,
) -> float:
    if not sequences:
        return float("nan")

    dataset = TrajectorySequenceDataset(sequences)
    loader = DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=False,
        collate_fn=_collate_sequences,
    )

    total_loss = 0.0
    total_weight = 0.0
    model.eval()
    with torch.no_grad():
        for inputs, targets, mask in loader:
            inputs = inputs.to(device)
            targets = targets.to(device)
            mask = mask.to(device)
            predictions, _ = model(inputs)
            per_step = ((predictions - targets) ** 2).mean(dim=-1)
            weighted = (per_step * mask).sum()
            weight = mask.sum().clamp_min(1.0)
            total_loss += float(weighted.item())
            total_weight += float(weight.item())
    return total_loss / max(total_weight, 1.0)


def _iter_epochs(epochs: int) -> Iterator[int]:
    for epoch in range(1, epochs + 1):
        yield epoch


def _train_single_fold(
    model_name: str,
    train_sequences: list[np.ndarray],
    val_sequences: list[np.ndarray],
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
    best_val_loss = float("inf")
    best_epoch = 0
    best_state: dict[str, torch.Tensor] | None = None
    epochs_without_improvement = 0

    for epoch in _iter_epochs(config.training.epochs):
        model.train()
        epoch_loss = 0.0
        epoch_weight = 0.0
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
            weight = float(mask.sum().item())
            epoch_loss += float(loss.item()) * weight
            epoch_weight += weight

        val_loss = _evaluate_sequence_loss(model, val_sequences, config.training.batch_size, device)

        if epoch == config.training.learning_rate_after_epoch:
            for group in optimizer.param_groups:
                group["lr"] *= config.training.learning_rate_decay

        history.append(
            {
                "epoch": float(epoch),
                "train_loss": epoch_loss / max(epoch_weight, 1.0),
                "val_loss": val_loss,
                "learning_rate": float(optimizer.param_groups[0]["lr"]),
            }
        )

        if val_loss < best_val_loss - config.training.early_stopping_min_delta:
            best_val_loss = val_loss
            best_epoch = epoch
            best_state = {name: tensor.detach().cpu().clone() for name, tensor in model.state_dict().items()}
            epochs_without_improvement = 0
        else:
            epochs_without_improvement += 1

        if (
            config.training.early_stopping_enabled
            and epoch >= config.training.early_stopping_min_epochs
            and epochs_without_improvement >= config.training.early_stopping_patience
        ):
            LOGGER.info(
                "Early stopped %s at epoch %d (best epoch %d, best val_loss %.6f).",
                model_name,
                epoch,
                best_epoch,
                best_val_loss,
            )
            break

    if best_state is not None:
        model.load_state_dict(best_state)
    return model, history


def _save_stats(path: Path, stats: StandardizationStats) -> None:
    write_json(path, {"mean": stats.mean.tolist(), "std": stats.std.tolist()})


def _merge_manifest_with_existing(
    existing: dict[str, object],
    current: dict[str, object],
) -> dict[str, object]:
    merged: dict[str, object] = {
        "device": current.get("device", existing.get("device")),
        "groups": {},
    }
    existing_groups = existing.get("groups", {})
    current_groups = current.get("groups", {})

    ordered_group_names: list[str] = []
    for source in (existing_groups, current_groups):
        for group_name in source:
            if group_name not in ordered_group_names:
                ordered_group_names.append(group_name)

    merged_groups: dict[str, object] = {}
    for group_name in ordered_group_names:
        existing_group = existing_groups.get(group_name, {})
        current_group = current_groups.get(group_name, {})
        merged_models = dict(existing_group.get("models", {}))
        merged_models.update(current_group.get("models", {}))
        merged_groups[group_name] = {
            "trajectory_ids": current_group.get(
                "trajectory_ids",
                existing_group.get("trajectory_ids", []),
            ),
            "models": merged_models,
        }

    merged["groups"] = merged_groups
    return merged


def train_models(config: PipelineConfig) -> None:
    output_dir = ensure_dir(resolve_training_output_dir(config))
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

        group_dir = ensure_dir(output_dir / group_name)
        trajectory_ids = [item["trajectory_id"] for item in items]
        sequences = [item["sequence"] for item in items]
        indices = np.arange(len(items))
        rng.shuffle(indices)
        kfold = KFold(n_splits=config.training.folds, shuffle=True, random_state=config.random_seed)

        group_manifest: dict[str, object] = {"trajectory_ids": trajectory_ids, "models": {}}
        for model_name in _models_for_group(config, group_name):
            model_dir = ensure_dir(group_dir / model_name)
            fold_entries: list[dict[str, object]] = []
            for fold_index, (train_idx, val_idx) in enumerate(kfold.split(indices), start=1):
                fold_dir = model_dir / f"fold_{fold_index}"
                if config.training.skip_existing_folds and _is_complete_fold_dir(fold_dir):
                    fold_entries.append(_load_existing_fold_entry(fold_dir, fold_index))
                    LOGGER.info("Skipping existing %s / %s / fold_%d", group_name, model_name, fold_index)
                    continue

                train_indices = indices[train_idx]
                val_indices = indices[val_idx]
                train_sequences_raw = [sequences[idx] for idx in train_indices]
                val_sequences_raw = [sequences[idx] for idx in val_indices]
                stats = _compute_standardization(train_sequences_raw)
                train_sequences = [_apply_standardization(seq, stats) for seq in train_sequences_raw]
                val_sequences = [_apply_standardization(seq, stats) for seq in val_sequences_raw]
                val_ids = [trajectory_ids[idx] for idx in val_indices]
                train_ids = [trajectory_ids[idx] for idx in train_indices]

                model, history = _train_single_fold(model_name, train_sequences, val_sequences, config, device)
                fold_dir = ensure_dir(fold_dir)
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

    manifest_path = output_dir / "training_manifest.json"
    if config.training.skip_existing_folds:
        lock_path = manifest_path.with_name(f"{manifest_path.name}.lock")
        with advisory_lock(lock_path):
            if manifest_path.exists():
                existing_manifest = read_json(manifest_path)
                manifest = _merge_manifest_with_existing(existing_manifest, manifest)
            write_json(manifest_path, manifest)
    else:
        write_json(manifest_path, manifest)
