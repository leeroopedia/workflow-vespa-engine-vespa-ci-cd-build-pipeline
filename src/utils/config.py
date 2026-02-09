"""Pipeline configuration management.

Loads pipeline settings from YAML config files and environment variables.
Environment variables take precedence over file-based configuration.
"""

import os
import logging
from pathlib import Path
from typing import Any, Optional

import yaml

logger = logging.getLogger(__name__)

_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config" / "pipeline.yaml"


class PipelineConfig:
    """Centralized configuration for the Vespa build pipeline.

    Loads settings from a YAML file and overlays environment variable overrides.
    Access nested values via dot-separated keys with :meth:`get`.

    Args:
        config_path: Path to the YAML configuration file.
            Defaults to ``config/pipeline.yaml`` in the project root.
    """

    def __init__(self, config_path: Optional[Path] = None) -> None:
        self._path = config_path or _DEFAULT_CONFIG_PATH
        self._data: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        if self._path.exists():
            with open(self._path) as fh:
                self._data = yaml.safe_load(fh) or {}
            logger.info("Loaded config from %s", self._path)
        else:
            logger.warning("Config file not found at %s; using defaults", self._path)

    def get(self, key: str, default: Any = None) -> Any:
        """Retrieve a configuration value by dot-separated key.

        Environment variables are checked first using an uppercased,
        underscore-separated form of the key (e.g. ``java.num_threads``
        maps to ``JAVA_NUM_THREADS``).

        Args:
            key: Dot-separated path into the config hierarchy.
            default: Value returned when the key is absent everywhere.

        Returns:
            The resolved configuration value.

        Examples:
            >>> cfg = PipelineConfig()
            >>> cfg.get("java.maven_target", "install")
            'install'
        """
        env_key = key.replace(".", "_").upper()
        env_val = os.environ.get(env_key)
        if env_val is not None:
            return env_val

        parts = key.split(".")
        node = self._data
        for part in parts:
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return default
        return node

    @property
    def vespa_version(self) -> str:
        """Resolve the target Vespa version from env or config."""
        return os.environ.get("VESPA_VERSION", self.get("version.default", "8.0.0"))

    @property
    def source_dir(self) -> Path:
        """Resolve the source directory."""
        return Path(os.environ.get("SOURCE_DIR", os.getcwd()))

    @property
    def work_dir(self) -> Path:
        """Resolve the working/build directory."""
        return Path(os.environ.get("WORKDIR", "/tmp/vespa-build"))

    @property
    def arch(self) -> str:
        """Resolve the target architecture."""
        import platform
        machine = platform.machine()
        mapping = {"x86_64": "x86_64", "aarch64": "aarch64", "arm64": "aarch64"}
        default = mapping.get(machine, "x86_64")
        return os.environ.get("ARCH", default)
