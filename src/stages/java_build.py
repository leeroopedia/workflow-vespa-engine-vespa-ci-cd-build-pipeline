"""Stage 2: Java Bootstrap and Maven Build.

Bootstraps the Maven environment by building foundational plugins and parent
POMs first, then runs the full Maven build across all Java modules.

Reference:
    Vespa source ``bootstrap.sh``, ``.buildkite/bootstrap.sh``, and
    ``.buildkite/java.sh``.
"""

import logging
from pathlib import Path

from src.utils.config import PipelineConfig
from src.utils.shell import run_command

logger = logging.getLogger(__name__)


class JavaBuildStage:
    """Bootstrap Maven and compile all Java modules.

    Args:
        config: Pipeline configuration instance.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def run(self, *, dry_run: bool = False) -> None:
        """Execute the Java bootstrap and Maven build stage.

        Args:
            dry_run: If True, print commands without executing them.
        """
        logger.info("=== Stage 2: Java Bootstrap and Maven Build ===")
        source_dir = self.config.source_dir
        version = self.config.vespa_version

        self._setup_maven_wrapper(source_dir, dry_run=dry_run)
        self._bootstrap(source_dir, dry_run=dry_run)
        self._maven_build(source_dir, dry_run=dry_run)
        self._collect_test_jars(source_dir, dry_run=dry_run)

    def _setup_maven_wrapper(self, source_dir: Path, *, dry_run: bool = False) -> None:
        """Set up the Maven wrapper at the specified version."""
        wrapper_version = self.config.get("java.maven_wrapper_version", "3.9.12")
        extra_opts = self.config.get("java.extra_opts", "")
        cmd = f"mvn -B wrapper:wrapper -Dmaven={wrapper_version} -N {extra_opts}"
        run_command(cmd, cwd=source_dir, dry_run=dry_run)

    def _bootstrap(self, source_dir: Path, *, dry_run: bool = False) -> None:
        """Build parent POMs and plugins required before the main build.

        Maven cannot resolve plugin references that are built in the same
        reactor, so plugins must be installed in a preliminary step.
        """
        maven_cmd = str(source_dir / "mvnw")
        target = self.config.get("java.maven_target", "install")
        extra_opts = self.config.get("java.extra_opts", "")
        base = f"{maven_cmd} --batch-mode --no-snapshot-updates -Dmaven.wagon.http.retryHandler.count=5 clean {target} {extra_opts}"

        # Parent POMs
        bootstrap_modules = self.config.get(
            "java.bootstrap_modules",
            ["dependency-versions", "container-dependency-versions", "parent"],
        )
        for module in bootstrap_modules:
            module_dir = source_dir / module
            if module_dir.is_dir():
                logger.info("Bootstrapping module: %s", module)
                run_command(base, cwd=module_dir, dry_run=dry_run)

        # Root POM (non-recursive)
        run_command(base, cwd=source_dir, dry_run=dry_run)

        # Plugins
        plugins_pom = source_dir / "maven-plugins" / "pom.xml"
        if plugins_pom.exists():
            logger.info("Building Maven plugins")
            run_command(f"{base} -f maven-plugins/pom.xml", cwd=source_dir, dry_run=dry_run)

        # Full bootstrap: also build jrt, linguistics, messagebus for C++ tests
        full_modules = self.config.get(
            "java.full_bootstrap_modules", ["jrt", "linguistics", "messagebus"]
        )
        module_list = ",".join(full_modules)
        logger.info("Building full bootstrap modules: %s", module_list)
        run_command(
            f"{base} -am -T1C -Dmaven.test.skip=true -Dmaven.javadoc.skip=true "
            f"-Dmaven.source.skip=true -pl {module_list}",
            cwd=source_dir,
            dry_run=dry_run,
        )

    def _maven_build(self, source_dir: Path, *, dry_run: bool = False) -> None:
        """Run the full Maven build with parallel threads."""
        num_threads = self.config.get("java.num_threads", 4)
        target = self.config.get("java.maven_target", "install")
        extra_opts = self.config.get("java.extra_opts", "")
        maven_cmd = str(source_dir / "mvnw")

        cmd = f"{maven_cmd} -T {num_threads} {extra_opts} {target}"
        logger.info("Running full Maven build (threads=%s, target=%s)", num_threads, target)
        run_command(cmd, cwd=source_dir, dry_run=dry_run)

    def _collect_test_jars(self, source_dir: Path, *, dry_run: bool = False) -> None:
        """Collect JAR files from build targets for C++ integration tests."""
        import os

        test_jars_dir = Path(os.environ.get(
            "VESPA_CPP_TEST_JARS",
            str(self.config.work_dir / "cpp-test-jars"),
        ))

        if dry_run:
            logger.info("[DRY RUN] Would collect test JARs to %s", test_jars_dir)
            return

        test_jars_dir.mkdir(parents=True, exist_ok=True)
        jar_count = 0
        for target_dir in source_dir.rglob("target"):
            if target_dir.is_dir():
                for jar in target_dir.glob("*.jar"):
                    dest = test_jars_dir / jar.name
                    if not dest.exists():
                        import shutil
                        shutil.copy2(jar, dest)
                        jar_count += 1

        logger.info("Collected %d JAR files to %s", jar_count, test_jars_dir)
