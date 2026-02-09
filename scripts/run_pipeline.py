#!/usr/bin/env python3
"""Run the Vespa CI/CD build pipeline.

Usage:
    python scripts/run_pipeline.py
    python scripts/run_pipeline.py --stages version-prep java-build
    python scripts/run_pipeline.py --dry-run
    python scripts/run_pipeline.py --config config/pipeline.yaml --dry-run
"""

import argparse
import logging
import sys
from pathlib import Path

# Ensure the project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.config import PipelineConfig
from src.utils.logging import setup_logging
from src.pipeline import Pipeline, STAGES

logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to pipeline configuration YAML (default: config/pipeline.yaml)",
    )
    parser.add_argument(
        "--stages",
        nargs="+",
        choices=[name for name, _ in STAGES],
        default=None,
        help="Run only the specified stages (default: all stages)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print commands without executing them",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )
    args = parser.parse_args()

    setup_logging(args.log_level)
    config = PipelineConfig(config_path=args.config)
    pipeline = Pipeline(config)

    try:
        timings = pipeline.run(stages=args.stages, dry_run=args.dry_run)
    except RuntimeError as exc:
        logger.error("Pipeline failed: %s", exc)
        sys.exit(1)

    total = sum(timings.values())
    logger.info("Total pipeline time: %.1fs", total)


if __name__ == "__main__":
    main()
