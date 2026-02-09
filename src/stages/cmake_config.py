"""Stage 3: CMake Configuration.

Configures the C++ build environment using CMake with project-specific options
including sanitizer support, Valgrind integration, and compiler toolset setup.

Reference:
    Vespa source ``.buildkite/bootstrap-cmake.sh``.
"""

import logging
import os
from pathlib import Path
from typing import Optional

from src.utils.config import PipelineConfig
from src.utils.shell import run_command

logger = logging.getLogger(__name__)


class CMakeConfigStage:
    """Configure the CMake build system for Vespa C++ components.

    Args:
        config: Pipeline configuration instance.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def run(self, *, dry_run: bool = False) -> None:
        """Execute the CMake configuration stage.

        Args:
            dry_run: If True, print the cmake command without executing it.
        """
        logger.info("=== Stage 3: CMake Configuration ===")
        source_dir = self.config.source_dir
        build_dir = self.config.work_dir / "build"

        if not dry_run:
            build_dir.mkdir(parents=True, exist_ok=True)

        self._source_toolset(dry_run=dry_run)
        cmake_cmd = self._build_cmake_command(source_dir)
        logger.info("CMake command: %s", cmake_cmd)
        run_command(cmake_cmd, cwd=build_dir, dry_run=dry_run)

    def _source_toolset(self, *, dry_run: bool = False) -> None:
        """Source the GCC toolset environment if available."""
        toolset_script = Path("/etc/profile.d/enable-gcc-toolset.sh")
        if toolset_script.exists():
            logger.info("Sourcing GCC toolset from %s", toolset_script)
            run_command(f"source {toolset_script}", dry_run=dry_run)

        # Ensure dependency binaries are on PATH
        deps_path = self.config.get("cmake.deps_path", "/opt/vespa-deps/bin")
        current_path = os.environ.get("PATH", "")
        if deps_path not in current_path:
            os.environ["PATH"] = f"{deps_path}:{current_path}"
            logger.debug("Added %s to PATH", deps_path)

    def _build_cmake_command(self, source_dir: Path) -> str:
        """Construct the cmake command line with all options.

        Args:
            source_dir: Path to the Vespa source root containing CMakeLists.txt.

        Returns:
            The full cmake command string.
        """
        install_prefix = self.config.get("cmake.install_prefix", "/opt/vespa")
        unprivileged = self.config.get("cmake.unprivileged", False)
        valgrind = self.config.get("cmake.valgrind_unit_tests", True)
        sanitizer = self.config.get("cmake.sanitizer", None)
        use_ccache = self.config.get("cmake.use_ccache", True)

        # Disable valgrind when sanitizers are active or on PRs
        is_pr = os.environ.get("BUILDKITE_PULL_REQUEST", "false") != "false"
        if sanitizer or is_pr:
            valgrind = False

        parts = [
            "cmake",
            f"-DVESPA_UNPRIVILEGED={'no' if not unprivileged else 'yes'}",
            f"-DVALGRIND_UNIT_TESTS={'true' if valgrind else 'false'}",
            f"-DCMAKE_INSTALL_PREFIX={install_prefix}",
        ]

        if sanitizer and sanitizer != "null":
            parts.append(f"-DVESPA_USE_SANITIZER={sanitizer}")
            # Disable ccache when sanitizers are active
            parts.append("-DVESPA_USE_CCACHE=false")
        elif not use_ccache:
            parts.append("-DVESPA_USE_CCACHE=false")

        parts.append(str(source_dir))
        return " ".join(parts)
