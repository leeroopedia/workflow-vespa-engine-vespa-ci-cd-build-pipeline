"""Stage 4: C++ Compilation.

Compiles all C++ components using Make with parallel thread support, producing
Vespa core binaries including the proton search engine, storage nodes, and
supporting libraries.

Reference:
    Vespa source ``.buildkite/cpp.sh``.
"""

import logging
import os
from pathlib import Path

from src.utils.config import PipelineConfig
from src.utils.shell import run_command

logger = logging.getLogger(__name__)


class CppBuildStage:
    """Compile Vespa C++ components.

    Args:
        config: Pipeline configuration instance.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def run(self, *, dry_run: bool = False) -> None:
        """Execute the C++ compilation stage.

        Args:
            dry_run: If True, print the make command without executing it.
        """
        logger.info("=== Stage 4: C++ Compilation ===")
        build_dir = self.config.work_dir / "build"
        num_threads = int(self.config.get("cpp.num_threads", 8))

        # Ensure dependency binaries are on PATH
        deps_path = self.config.get("cmake.deps_path", "/opt/vespa-deps/bin")
        current_path = os.environ.get("PATH", "")
        if deps_path not in current_path:
            os.environ["PATH"] = f"{deps_path}:{current_path}"

        cmd = f"make -j {num_threads}"
        logger.info("Compiling with %d threads", num_threads)
        run_command(cmd, cwd=build_dir, dry_run=dry_run)
