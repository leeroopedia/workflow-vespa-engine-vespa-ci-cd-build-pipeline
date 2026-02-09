"""Stage 6: Container Image Building.

Builds Docker container images for the Vespa runtime preview and system
testing environments using the RPMs and Maven repository from prior stages.

Reference:
    Vespa source ``.buildkite/build-container.sh``.
"""

import logging
import os
from pathlib import Path

from src.utils.config import PipelineConfig
from src.utils.shell import run_command

logger = logging.getLogger(__name__)

_BUILD_OS_MAP = {
    "alma8": {"vespa_base": "el8", "system_test_base": "almalinux:8"},
    "alma9": {"vespa_base": "el9", "system_test_base": "almalinux:9"},
}


class ContainerBuildStage:
    """Build Vespa preview and system-test Docker images.

    Args:
        config: Pipeline configuration instance.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def run(self, *, dry_run: bool = False) -> None:
        """Execute the container image building stage.

        Args:
            dry_run: If True, print commands without executing them.
        """
        logger.info("=== Stage 6: Container Image Building ===")

        work_dir = self.config.work_dir
        version = self.config.vespa_version
        arch = self.config.arch
        build_os = os.environ.get("VESPA_BUILDOS_LABEL", "alma8")
        tag_suffix = os.environ.get("VESPA_CONTAINER_IMAGE_VERSION_TAG_SUFFIX", "")

        os_config = _BUILD_OS_MAP.get(build_os)
        if not os_config:
            raise ValueError(
                f"Unknown build OS: {build_os}. Expected one of: {list(_BUILD_OS_MAP)}"
            )

        vespa_base = os_config["vespa_base"]
        system_test_base = os_config["system_test_base"]

        preview_tag = self._build_preview_image(
            work_dir, version, arch, vespa_base, tag_suffix, dry_run=dry_run
        )
        self._build_systemtest_image(
            work_dir, version, arch, system_test_base, preview_tag, tag_suffix,
            dry_run=dry_run,
        )

    def _build_preview_image(
        self,
        work_dir: Path,
        version: str,
        arch: str,
        vespa_base: str,
        tag_suffix: str,
        *,
        dry_run: bool = False,
    ) -> str:
        """Clone the docker-image repo and build the Vespa preview container.

        Returns:
            The full GHCR tag for the built image.
        """
        registry = self.config.get(
            "container.preview_registry", "ghcr.io/vespa-engine"
        )
        docker_repo = self.config.get(
            "container.docker_image_repo",
            "https://github.com/vespa-engine/docker-image",
        )
        docker_dir = work_dir / "docker-image"

        if not (docker_dir / ".git").exists():
            logger.info("Cloning docker-image repository")
            run_command(
                f"git clone --quiet --depth 1 {docker_repo} {docker_dir}",
                dry_run=dry_run,
            )

        # Copy RPMs into the docker-image build context
        rpms_src = work_dir / "artifacts" / arch / "rpms"
        run_command(f"rm -rf {docker_dir}/rpms", dry_run=dry_run)
        run_command(f"cp -a {rpms_src} {docker_dir}/", dry_run=dry_run)

        tag = f"{registry}/vespa-preview-{arch}:{version}{tag_suffix}"
        cmd = (
            f"docker build --progress plain "
            f'--build-arg VESPA_VERSION="{version}" '
            f'--build-arg VESPA_BASE_IMAGE="{vespa_base}" '
            f"--tag vespaengine/vespa "
            f'--tag "{tag}" '
            f"--file Dockerfile ."
        )
        logger.info("Building preview container: %s", tag)
        run_command(cmd, cwd=docker_dir, dry_run=dry_run)
        return tag

    def _build_systemtest_image(
        self,
        work_dir: Path,
        version: str,
        arch: str,
        system_test_base: str,
        preview_tag: str,
        tag_suffix: str,
        *,
        dry_run: bool = False,
    ) -> str:
        """Clone the system-test repo and build the system-test container.

        Returns:
            The full Docker Hub tag for the built image.
        """
        registry = self.config.get(
            "container.systemtest_registry", "docker.io/vespaengine"
        )
        system_test_repo = self.config.get(
            "container.system_test_repo",
            "https://github.com/vespa-engine/system-test",
        )
        system_test_dir = work_dir / "system-test"

        if not (system_test_dir / ".git").exists():
            logger.info("Cloning system-test repository")
            run_command(
                f'git clone --quiet --filter="blob:none" {system_test_repo} {system_test_dir}',
                dry_run=dry_run,
            )

        tag = f"{registry}/vespa-systemtest-preview-{arch}:{version}{tag_suffix}"
        docker_dir = system_test_dir / "docker"

        cmd = (
            f"docker build --progress=plain "
            f'--build-arg BASE_IMAGE="{system_test_base}" '
            f'--build-arg VESPA_BASE_IMAGE="{preview_tag}" '
            f"--target systemtest "
            f'--tag "{tag}" '
            f"--file Dockerfile ."
        )
        logger.info("Building system-test container: %s", tag)
        run_command(cmd, cwd=docker_dir, dry_run=dry_run)
        return tag
