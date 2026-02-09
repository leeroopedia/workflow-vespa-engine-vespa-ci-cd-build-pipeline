"""Pipeline orchestrator.

Coordinates the execution of all build stages in the correct dependency
order, with timing, error handling, and optional stage selection.
"""

import logging
import time
from typing import Optional

from src.utils.config import PipelineConfig
from src.stages.version_prep import VersionPrepStage
from src.stages.java_build import JavaBuildStage
from src.stages.cmake_config import CMakeConfigStage
from src.stages.cpp_build import CppBuildStage
from src.stages.rpm_build import RpmBuildStage
from src.stages.container_build import ContainerBuildStage
from src.stages.publish import PublishStage

logger = logging.getLogger(__name__)

# Ordered list of (stage_name, stage_class) tuples
STAGES = [
    ("version-prep", VersionPrepStage),
    ("java-build", JavaBuildStage),
    ("cmake-config", CMakeConfigStage),
    ("cpp-build", CppBuildStage),
    ("rpm-build", RpmBuildStage),
    ("container-build", ContainerBuildStage),
    ("publish", PublishStage),
]


class Pipeline:
    """Orchestrates the complete Vespa CI/CD build pipeline.

    Args:
        config: Pipeline configuration instance.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def run(
        self,
        *,
        stages: Optional[list[str]] = None,
        dry_run: bool = False,
    ) -> dict[str, float]:
        """Execute pipeline stages in order.

        Args:
            stages: If provided, only run the named stages (in pipeline order).
                Valid names: ``version-prep``, ``java-build``, ``cmake-config``,
                ``cpp-build``, ``rpm-build``, ``container-build``, ``publish``.
            dry_run: If True, print commands without executing them.

        Returns:
            Dictionary mapping stage name to elapsed seconds.

        Raises:
            RuntimeError: If a stage fails.
        """
        timings: dict[str, float] = {}
        stage_names = {name for name, _ in STAGES}

        if stages:
            unknown = set(stages) - stage_names
            if unknown:
                raise ValueError(f"Unknown stages: {unknown}. Valid: {stage_names}")

        logger.info(
            "Starting Vespa CI/CD build pipeline (version=%s, arch=%s)",
            self.config.vespa_version,
            self.config.arch,
        )

        for name, cls in STAGES:
            if stages and name not in stages:
                logger.info("Skipping stage: %s", name)
                continue

            stage = cls(self.config)
            start = time.monotonic()

            try:
                stage.run(dry_run=dry_run)
            except Exception:
                logger.exception("Stage %s failed", name)
                raise RuntimeError(f"Pipeline failed at stage: {name}")

            elapsed = time.monotonic() - start
            timings[name] = elapsed
            logger.info("Stage %s completed in %.1fs", name, elapsed)

        logger.info("Pipeline completed successfully")
        for name, elapsed in timings.items():
            logger.info("  %s: %.1fs", name, elapsed)

        return timings
