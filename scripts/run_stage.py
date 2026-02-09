#!/usr/bin/env python3
"""Run a single pipeline stage by name.

Usage:
    python scripts/run_stage.py version-prep
    python scripts/run_stage.py java-build --dry-run
    python scripts/run_stage.py --list
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.config import PipelineConfig
from src.utils.logging import setup_logging
from src.pipeline import STAGES

logger = logging.getLogger(__name__)


def main() -> None:
    stage_names = [name for name, _ in STAGES]

    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "stage",
        nargs="?",
        choices=stage_names,
        help="Name of the stage to run",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available stages and exit",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print commands without executing them",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to pipeline configuration YAML",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    args = parser.parse_args()

    if args.list:
        print("Available stages:")
        for i, (name, _) in enumerate(STAGES, 1):
            print(f"  {i}. {name}")
        sys.exit(0)

    if not args.stage:
        parser.error("stage is required (or use --list)")

    setup_logging(args.log_level)
    config = PipelineConfig(config_path=args.config)

    stage_map = dict(STAGES)
    stage_cls = stage_map[args.stage]
    stage = stage_cls(config)

    try:
        stage.run(dry_run=args.dry_run)
    except Exception:
        logger.exception("Stage %s failed", args.stage)
        sys.exit(1)

    logger.info("Stage %s completed", args.stage)


if __name__ == "__main__":
    main()
