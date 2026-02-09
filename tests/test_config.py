"""Tests for pipeline configuration loading."""

import os
import tempfile
from pathlib import Path

import yaml

from src.utils.config import PipelineConfig


def test_load_default_config():
    """Verify the default config file loads without error."""
    config = PipelineConfig()
    assert config.get("pipeline.name") == "vespa-ci-cd-build"


def test_get_nested_key():
    """Verify dot-separated key access works."""
    config = PipelineConfig()
    assert config.get("java.maven_target") == "install"


def test_get_missing_key_returns_default():
    """Verify missing keys return the specified default."""
    config = PipelineConfig()
    assert config.get("nonexistent.key", "fallback") == "fallback"


def test_env_var_override(monkeypatch):
    """Verify environment variables take precedence over file config."""
    monkeypatch.setenv("JAVA_MAVEN_TARGET", "package")
    config = PipelineConfig()
    assert config.get("java.maven_target") == "package"


def test_vespa_version_from_env(monkeypatch):
    """Verify VESPA_VERSION env var is used."""
    monkeypatch.setenv("VESPA_VERSION", "9.1.2")
    config = PipelineConfig()
    assert config.vespa_version == "9.1.2"


def test_vespa_version_default():
    """Verify default version when env var is not set."""
    os.environ.pop("VESPA_VERSION", None)
    config = PipelineConfig()
    assert config.vespa_version == "8.0.0"


def test_custom_config_path():
    """Verify loading from a custom YAML path."""
    data = {"pipeline": {"name": "custom"}, "version": {"default": "1.0"}}
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(data, f)
        f.flush()
        config = PipelineConfig(config_path=Path(f.name))
        assert config.get("pipeline.name") == "custom"
    os.unlink(f.name)
