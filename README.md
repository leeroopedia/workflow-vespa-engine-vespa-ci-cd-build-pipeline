# Vespa CI/CD Build Pipeline

> A Python orchestration framework modeling Vespa's complete Buildkite CI/CD pipeline — from source checkout to signed RPM packages and container images.

## Overview

### What is this?

This project provides a structured, configurable Python implementation of the [Vespa](https://github.com/vespa-engine/vespa) build pipeline. It models each stage of the CI/CD process as an independent, composable module: version preparation, Java/Maven compilation, CMake/C++ builds, RPM packaging, Docker container image creation, and cryptographic artifact signing.

### Why use this?

Building Vespa from source involves a carefully ordered sequence of shell scripts with interdependent environment variables, architecture-specific paths, and external tool invocations. This project makes that pipeline:

- **Observable** — structured logging at every stage with timing data
- **Configurable** — YAML-based configuration with environment variable overrides
- **Testable** — each stage is a Python class with a dry-run mode
- **Composable** — run the full pipeline or individual stages selectively

### When to use this?

- Studying or adapting the Vespa build process for custom deployments
- Running a subset of build stages during development (e.g. only Java + RPM)
- Integrating Vespa builds into a different CI system (GitHub Actions, Jenkins, etc.)
- Debugging build failures with structured logging and dry-run support

**Example use cases:**

- Run the full pipeline in dry-run mode to preview all commands
- Execute only the version preparation and Java build stages
- Customize CMake flags (sanitizers, Valgrind) via configuration
- Integrate with the Vespa Factory release management API

---

## Quick Start

### Prerequisites

- Python 3.10+
- PyYAML (`pip install pyyaml`)
- For actual builds: Maven, CMake, GCC 12+, rpmbuild, Docker, Cosign

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-vespa-engine-vespa-ci-cd-build-pipeline.git
cd workflow-vespa-engine-vespa-ci-cd-build-pipeline
pip install -r requirements.txt
```

### Basic Usage

```bash
# Preview all pipeline commands without executing them
python scripts/run_pipeline.py --dry-run

# Run only specific stages
python scripts/run_pipeline.py --stages version-prep java-build --dry-run

# Run a single stage
python scripts/run_stage.py version-prep --dry-run

# List available stages
python scripts/run_stage.py --list
```

---

## Project Structure

```
workflow-vespa-engine-vespa-ci-cd-build-pipeline/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── pipeline.yaml          # Pipeline configuration (versions, threads, flags)
├── src/
│   ├── __init__.py
│   ├── pipeline.py            # Pipeline orchestrator (stage sequencing and timing)
│   ├── stages/
│   │   ├── __init__.py
│   │   ├── version_prep.py    # Stage 1: POM version replacement
│   │   ├── java_build.py      # Stage 2: Maven bootstrap and build
│   │   ├── cmake_config.py    # Stage 3: CMake configuration
│   │   ├── cpp_build.py       # Stage 4: C++ compilation
│   │   ├── rpm_build.py       # Stage 5: RPM package creation
│   │   ├── container_build.py # Stage 6: Docker image building
│   │   └── publish.py         # Stage 7: Artifact signing and upload
│   ├── factory/
│   │   ├── __init__.py
│   │   └── client.py          # Vespa Factory API client (release management)
│   └── utils/
│       ├── __init__.py
│       ├── config.py          # YAML + env var configuration loader
│       ├── shell.py           # Shell command execution with logging
│       └── logging.py         # Structured logging setup
├── scripts/
│   ├── run_pipeline.py        # Entry point: run full or partial pipeline
│   └── run_stage.py           # Entry point: run a single stage
└── tests/
    ├── __init__.py
    ├── test_config.py         # Configuration loading tests
    ├── test_version_prep.py   # Version preparation logic tests
    └── test_pipeline.py       # Pipeline orchestration tests
```

**Why this structure?** CI/CD pipelines are naturally decomposed into sequential stages with shared configuration. The `src/stages/` directory mirrors the 7-step pipeline, `src/utils/` provides cross-cutting concerns (config, shell, logging), and `src/factory/` isolates the external API integration. This separation allows each stage to be tested and run independently.

---

## Configuration

All pipeline behavior is controlled through `config/pipeline.yaml`. Environment variables override file-based values using an uppercased, underscore-separated naming convention.

### Key Parameters

| Parameter | Env Override | Description | Default |
|-----------|-------------|-------------|---------|
| `version.default` | `VESPA_VERSION` | Target Vespa version | `8.0.0` |
| `java.num_threads` | `JAVA_NUM_THREADS` | Maven parallel threads | `4` |
| `java.maven_target` | `JAVA_MAVEN_TARGET` | Maven build target | `install` |
| `cmake.sanitizer` | `CMAKE_SANITIZER` | Sanitizer type (address/undefined/thread) | `null` |
| `cmake.valgrind_unit_tests` | `CMAKE_VALGRIND_UNIT_TESTS` | Enable Valgrind tests | `true` |
| `cpp.num_threads` | `CPP_NUM_THREADS` | C++ compilation threads | `8` |
| `rpm.compression` | `RPM_COMPRESSION` | RPM payload compression | `w10T4.zstdio` |

### Environment Variables

The pipeline also reads these standard Vespa/Buildkite variables:

| Variable | Description |
|----------|-------------|
| `SOURCE_DIR` | Path to the Vespa source checkout |
| `WORKDIR` | Build workspace root |
| `ARCH` | Target architecture (`x86_64` or `aarch64`) |
| `VESPA_BUILDOS_LABEL` | Build OS (`alma8` or `alma9`) |
| `BUILDKITE_PULL_REQUEST` | Set to PR number on pull requests |
| `VESPA_ENGINE_ARTIFACTS_BUCKET` | Artifact upload destination |

---

## Detailed Usage

### Running the Full Pipeline

```bash
# Set required environment variables
export VESPA_VERSION="8.450.12"
export SOURCE_DIR="/path/to/vespa"
export WORKDIR="/tmp/vespa-build"
export ARCH="x86_64"

# Execute all stages
python scripts/run_pipeline.py
```

### Running Individual Stages

```bash
# List all stages
python scripts/run_stage.py --list

# Run only version preparation
python scripts/run_stage.py version-prep

# Run with debug logging
python scripts/run_stage.py java-build --log-level DEBUG
```

### Dry-Run Mode

Every stage supports `--dry-run`, which logs all commands without executing them:

```bash
python scripts/run_pipeline.py --dry-run --log-level DEBUG
```

### Custom Configuration

```bash
# Use a custom config file
python scripts/run_pipeline.py --config config/custom.yaml

# Override via environment
VESPA_VERSION=9.0.0 CPP_NUM_THREADS=16 python scripts/run_pipeline.py --dry-run
```

---

## Pipeline Stages

| # | Stage | Description |
|---|-------|-------------|
| 1 | `version-prep` | Replace SNAPSHOT versions in all Maven POM files, create artifact directories |
| 2 | `java-build` | Bootstrap Maven wrapper, build parent POMs and plugins, compile all Java modules |
| 3 | `cmake-config` | Configure CMake with install prefix, sanitizer, and Valgrind options |
| 4 | `cpp-build` | Compile C++ components with parallel make |
| 5 | `rpm-build` | Generate source RPM, rebuild as binary RPMs with zstd compression, create YUM repo |
| 6 | `container-build` | Build Vespa preview and system-test Docker images |
| 7 | `publish` | Create tar archives, sign with Cosign (OIDC), upload via Buildkite agent |

### Stage Dependencies

```
version-prep → java-build → cmake-config → cpp-build → rpm-build → container-build → publish
```

---

## Development

### Running Tests

```bash
pip install pytest
pytest tests/ -v
```

### Code Style

The project uses standard Python conventions with type hints throughout. Lint with:

```bash
pip install ruff
ruff check src/ scripts/ tests/
```

---

## References

- [Vespa Engine](https://github.com/vespa-engine/vespa) — the source repository this pipeline builds
- [Vespa Build Guide](https://docs.vespa.ai/en/build-vespa.html) — official build documentation
- [Buildkite Pipeline DSL](https://buildkite.com/docs/pipelines) — CI system used by Vespa
- [Cosign](https://github.com/sigstore/cosign) — artifact signing tool used in Stage 7

---

## License

Apache 2.0 — see the [Vespa project license](https://github.com/vespa-engine/vespa/blob/master/LICENSE) for reference.
