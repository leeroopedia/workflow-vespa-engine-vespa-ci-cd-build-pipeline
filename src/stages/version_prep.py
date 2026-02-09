"""Stage 1: Version Preparation.

Updates SNAPSHOT version strings in all Maven POM files to the target build
version and creates the artifact staging directory structure organized by
architecture.

Reference:
    Vespa source ``.buildkite/prepare.sh`` and
    ``.buildkite/replace-vespa-version-in-poms.sh``.
"""

import logging
import platform
import re
from pathlib import Path
from typing import Optional

from src.utils.config import PipelineConfig
from src.utils.shell import run_command

logger = logging.getLogger(__name__)

# Regex patterns matching the sed transformations in the original script
_VERSION_PATTERNS = [
    (
        re.compile(r"<version>.*SNAPSHOT.*</version>"),
        "<version>{version}</version>",
    ),
    (
        re.compile(r"<vespaversion>.*project\.version.*</vespaversion>"),
        "<vespaversion>{version}</vespaversion>",
    ),
    (
        re.compile(
            r"<test-framework\.version>.*project\.version.*</test-framework\.version>"
        ),
        "<test-framework.version>{version}</test-framework.version>",
    ),
]


class VersionPrepStage:
    """Replace SNAPSHOT versions in POM files and prepare artifact directories.

    Args:
        config: Pipeline configuration instance.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def run(self, *, dry_run: bool = False) -> None:
        """Execute the version preparation stage.

        Args:
            dry_run: If True, report what would change without modifying files.
        """
        version = self.config.vespa_version
        source_dir = self.config.source_dir
        arch = self.config.arch

        logger.info("=== Stage 1: Version Preparation ===")
        logger.info("Target version: %s", version)
        logger.info("Source directory: %s", source_dir)

        self._replace_versions(source_dir, version, dry_run=dry_run)
        self._create_artifact_dirs(self.config.work_dir, arch, dry_run=dry_run)

    def _replace_versions(
        self, source_dir: Path, version: str, *, dry_run: bool = False
    ) -> int:
        """Replace SNAPSHOT version strings in all pom.xml files.

        Args:
            source_dir: Root directory to search for POM files.
            version: The concrete version string to substitute.
            dry_run: If True, count changes without writing.

        Returns:
            Number of POM files modified.
        """
        pom_files = list(source_dir.rglob("pom.xml"))
        if not pom_files:
            logger.warning("No pom.xml files found under %s", source_dir)
            return 0

        logger.info("Found %d POM files to process", len(pom_files))
        modified_count = 0

        for pom_path in pom_files:
            original = pom_path.read_text(encoding="utf-8")
            updated = original

            for pattern, replacement_template in _VERSION_PATTERNS:
                replacement = replacement_template.format(version=version)
                updated = pattern.sub(replacement, updated)

            if updated != original:
                modified_count += 1
                if dry_run:
                    logger.info("[DRY RUN] Would update %s", pom_path)
                else:
                    pom_path.write_text(updated, encoding="utf-8")
                    logger.debug("Updated %s", pom_path)

        logger.info(
            "Updated version to %s in %d/%d POM files",
            version,
            modified_count,
            len(pom_files),
        )
        return modified_count

    def _create_artifact_dirs(
        self, work_dir: Path, arch: str, *, dry_run: bool = False
    ) -> None:
        """Create the artifact staging directories.

        Args:
            work_dir: Root workspace directory.
            arch: Target architecture (e.g. ``x86_64``, ``aarch64``).
            dry_run: If True, log without creating directories.
        """
        dirs = [
            work_dir / "artifacts" / arch / "rpms",
            work_dir / "artifacts" / arch / "maven-repo",
        ]
        for d in dirs:
            if dry_run:
                logger.info("[DRY RUN] Would create %s", d)
            else:
                d.mkdir(parents=True, exist_ok=True)
                logger.info("Created directory: %s", d)
