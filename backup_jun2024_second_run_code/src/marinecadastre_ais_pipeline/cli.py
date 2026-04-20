from __future__ import annotations

import argparse

from .clustering import cluster_trajectories
from .common import configure_logging
from .config import load_config
from .evaluation import evaluate_models
from .prepare import prepare_raw_points
from .review import export_cluster_review
from .training import train_models
from .trajectories import build_trajectories


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="marinecadastre-ais")
    parser.add_argument("--config", default="configs/lalb_jan2023.yaml")
    parser.add_argument("--verbose", action="store_true")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("prepare-raw")
    subparsers.add_parser("build-trajectories")
    subparsers.add_parser("cluster-trajectories")
    subparsers.add_parser("export-cluster-review")
    subparsers.add_parser("train-models")
    subparsers.add_parser("evaluate-models")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    configure_logging(args.verbose)
    config = load_config(args.config)

    if args.command == "prepare-raw":
        prepare_raw_points(config)
    elif args.command == "build-trajectories":
        build_trajectories(config)
    elif args.command == "cluster-trajectories":
        cluster_trajectories(config)
    elif args.command == "export-cluster-review":
        export_cluster_review(config)
    elif args.command == "train-models":
        train_models(config)
    elif args.command == "evaluate-models":
        evaluate_models(config)
    else:
        raise ValueError(f"Unsupported command: {args.command}")


if __name__ == "__main__":
    main()
