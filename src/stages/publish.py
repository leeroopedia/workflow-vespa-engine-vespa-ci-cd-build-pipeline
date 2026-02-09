"""Stage 7: Artifact Signing and Publishing.

Creates compressed archives of RPM and Maven repositories, cryptographically
signs all artifacts using Cosign with Buildkite OIDC authentication, and
uploads everything via the Buildkite agent API.

Reference:
    Vespa source ``.buildkite/publish-artifacts.sh``.
"""

import logging
import os
from pathlib import Path
from typing import Optional

from src.utils.config import PipelineConfig
from src.utils.shell import run_command

logger = logging.getLogger(__name__)


class PublishStage:
    """Sign and upload build artifacts.

    Args:
        config: Pipeline configuration instance.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def run(self, *, dry_run: bool = False) -> None:
        """Execute the artifact signing and publishing stage.

        Args:
            dry_run: If True, print commands without executing them.
        """
        logger.info("=== Stage 7: Artifact Signing and Publishing ===")

        work_dir = self.config.work_dir
        version = self.config.vespa_version
        arch = self.config.arch
        artifact_dir = work_dir / "artifacts" / arch

        self._create_archives(artifact_dir, dry_run=dry_run)
        self._sign_artifacts(artifact_dir, dry_run=dry_run)
        self._upload_artifacts(artifact_dir, version, arch, dry_run=dry_run)

    def _create_archives(self, artifact_dir: Path, *, dry_run: bool = False) -> None:
        """Create tar archives of the RPM and Maven repositories."""
        logger.info("Creating archive tarballs")
        run_command("tar -cf rpm-repo.tar rpms", cwd=artifact_dir, dry_run=dry_run)
        run_command("tar -cf maven-repo.tar maven-repo", cwd=artifact_dir, dry_run=dry_run)

        # Copy the config-model-fat RPM for standalone signing
        run_command(
            "cp -a rpms/vespa-config-model-fat-*.rpm . 2>/dev/null || true",
            cwd=artifact_dir,
            dry_run=dry_run,
        )

    def _sign_artifacts(self, artifact_dir: Path, *, dry_run: bool = False) -> None:
        """Sign each artifact with Cosign using Buildkite OIDC."""
        oidc_provider = self.config.get("signing.oidc_provider", "buildkite-agent")
        extensions = self.config.get("signing.artifact_extensions", [".tar", ".rpm"])

        files_to_sign: list[str] = []
        if not dry_run:
            for ext in extensions:
                files_to_sign.extend(
                    str(f.name)
                    for f in artifact_dir.iterdir()
                    if f.name.endswith(ext) and not f.name.endswith((".sig", ".pem"))
                )
        else:
            files_to_sign = ["*.tar", "*.rpm"]

        for filename in files_to_sign:
            cmd = (
                f"cosign sign-blob -y "
                f"--oidc-provider={oidc_provider} "
                f'--output-signature "{filename}.sig" '
                f'--output-certificate "{filename}.pem" '
                f'"{filename}"'
            )
            logger.info("Signing: %s", filename)
            run_command(cmd, cwd=artifact_dir, dry_run=dry_run)

    def _upload_artifacts(
        self,
        artifact_dir: Path,
        version: str,
        arch: str,
        *,
        dry_run: bool = False,
    ) -> None:
        """Upload signed artifacts via the Buildkite agent."""
        bucket = os.environ.get("VESPA_ENGINE_ARTIFACTS_BUCKET", "")
        prefix = os.environ.get("VESPA_ENGINE_ARTIFACTS_PREFIX", "")

        if not bucket:
            logger.warning(
                "VESPA_ENGINE_ARTIFACTS_BUCKET not set; skipping upload"
            )
            return

        destination = f"{bucket}/{prefix}/{version}/artifacts/{arch}"
        pattern = "*.tar;*.tar.sig;*.tar.pem;*.rpm;*.rpm.sig;*.rpm.pem"

        cmd = f'buildkite-agent artifact upload "{pattern}" "{destination}"'
        logger.info("Uploading artifacts to %s", destination)
        run_command(cmd, cwd=artifact_dir, dry_run=dry_run)
