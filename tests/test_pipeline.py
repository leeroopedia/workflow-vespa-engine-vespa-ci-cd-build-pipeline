"""Tests for the pipeline orchestrator."""

from src.utils.config import PipelineConfig
from src.pipeline import Pipeline, STAGES


def test_stage_names():
    """Verify all expected stages are registered."""
    names = [name for name, _ in STAGES]
    assert names == [
        "version-prep",
        "java-build",
        "cmake-config",
        "cpp-build",
        "rpm-build",
        "container-build",
        "publish",
    ]


def test_unknown_stage_raises():
    """Verify that requesting an unknown stage raises ValueError."""
    config = PipelineConfig()
    pipeline = Pipeline(config)
    try:
        pipeline.run(stages=["nonexistent"], dry_run=True)
        assert False, "Should have raised ValueError"
    except ValueError as exc:
        assert "nonexistent" in str(exc)
