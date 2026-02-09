"""Stage 5: RPM Package Creation.

Creates installable RPM packages from compiled artifacts: generates a source
RPM via the COPR Makefile, rebuilds it into binary RPMs with zstd compression,
and generates YUM repository metadata.

Reference:
    Vespa source ``.buildkite/build-rpms.sh``.
"""

import logging
from pathlib import Path

from src.utils.config import PipelineConfig
from src.utils.shell import run_command

logger = logging.getLogger(__name__)


class RpmBuildStage:
    """Build RPM packages and YUM repository metadata.

    Args:
        config: Pipeline configuration instance.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def run(self, *, dry_run: bool = False) -> None:
        """Execute the RPM package creation stage.

        Args:
            dry_run: If True, print commands without executing them.
        """
        logger.info("=== Stage 5: RPM Package Creation ===")

        source_dir = self.config.source_dir
        work_dir = self.config.work_dir
        version = self.config.vespa_version
        arch = self.config.arch
        compression = self.config.get("rpm.compression", "w10T4.zstdio")
        rpms_dir = work_dir / "artifacts" / arch / "rpms"

        self._create_source_rpm(source_dir, work_dir, dry_run=dry_run)
        self._build_binary_rpms(work_dir, version, compression, dry_run=dry_run)
        self._move_and_create_repo(work_dir, rpms_dir, dry_run=dry_run)

    def _create_source_rpm(
        self, source_dir: Path, work_dir: Path, *, dry_run: bool = False
    ) -> None:
        """Create a source RPM using the COPR Makefile."""
        spec_makefile = self.config.get("rpm.spec_makefile", ".copr/Makefile")
        cmd = f"make -f {spec_makefile} srpm outdir={work_dir}"
        logger.info("Creating source RPM")
        run_command(cmd, cwd=source_dir, dry_run=dry_run)

    def _build_binary_rpms(
        self,
        work_dir: Path,
        version: str,
        compression: str,
        *,
        dry_run: bool = False,
    ) -> None:
        """Rebuild the source RPM into binary RPMs."""
        rpmbuild_dir = work_dir / "vespa-rpmbuild"
        install_dir = work_dir / "vespa-install"
        src_rpm_pattern = f"{work_dir}/vespa-{version}-*.src.rpm"

        cmd = (
            f'rpmbuild --rebuild '
            f'--define="_topdir {rpmbuild_dir}" '
            f'--define "_debugsource_template %{{nil}}" '
            f'--define "_binary_payload {compression}" '
            f'--define "installdir {install_dir}" '
            f'{src_rpm_pattern}'
        )
        logger.info("Building binary RPMs (compression=%s)", compression)
        run_command(cmd, cwd=work_dir, dry_run=dry_run)

    def _move_and_create_repo(
        self, work_dir: Path, rpms_dir: Path, *, dry_run: bool = False
    ) -> None:
        """Move RPMs to artifact directory and create YUM repository metadata."""
        rpmbuild_rpms = work_dir / "vespa-rpmbuild" / "RPMS"

        cmd_move = f'mv {rpmbuild_rpms}/*/*.rpm "{rpms_dir}"'
        cmd_repo = f'createrepo "{rpms_dir}"'

        logger.info("Moving RPMs and creating repository metadata")
        run_command(cmd_move, dry_run=dry_run)
        run_command(cmd_repo, dry_run=dry_run)
