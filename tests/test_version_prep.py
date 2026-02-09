"""Tests for the version preparation stage."""

import tempfile
from pathlib import Path

from src.utils.config import PipelineConfig
from src.stages.version_prep import VersionPrepStage


def test_replace_snapshot_versions():
    """Verify SNAPSHOT version strings are replaced in POM files."""
    pom_content = """<project>
  <version>8.0.0-SNAPSHOT</version>
  <vespaversion>${project.version}</vespaversion>
  <test-framework.version>${project.version}</test-framework.version>
</project>"""

    with tempfile.TemporaryDirectory() as tmpdir:
        pom_path = Path(tmpdir) / "pom.xml"
        pom_path.write_text(pom_content)

        config = PipelineConfig()
        stage = VersionPrepStage(config)
        count = stage._replace_versions(Path(tmpdir), "8.1.0")

        assert count == 1
        updated = pom_path.read_text()
        assert "<version>8.1.0</version>" in updated
        assert "<vespaversion>8.1.0</vespaversion>" in updated
        assert "<test-framework.version>8.1.0</test-framework.version>" in updated
        assert "SNAPSHOT" not in updated


def test_no_pom_files():
    """Verify graceful handling when no POM files exist."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = PipelineConfig()
        stage = VersionPrepStage(config)
        count = stage._replace_versions(Path(tmpdir), "8.1.0")
        assert count == 0


def test_create_artifact_dirs():
    """Verify artifact directories are created."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = PipelineConfig()
        stage = VersionPrepStage(config)
        stage._create_artifact_dirs(Path(tmpdir), "x86_64")

        assert (Path(tmpdir) / "artifacts" / "x86_64" / "rpms").is_dir()
        assert (Path(tmpdir) / "artifacts" / "x86_64" / "maven-repo").is_dir()
