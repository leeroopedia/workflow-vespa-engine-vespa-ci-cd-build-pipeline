"""Pipeline stages for the Vespa CI/CD build.

Each module in this package represents one stage of the build pipeline:
  1. version_prep    - Update POM versions and create artifact directories
  2. java_build      - Bootstrap Maven environment and compile Java modules
  3. cmake_config    - Configure CMake for C++ builds
  4. cpp_build       - Compile C++ components
  5. rpm_build       - Create RPM packages and YUM repository
  6. container_build - Build Docker container images
  7. publish         - Sign and upload artifacts
"""

from src.stages.version_prep import VersionPrepStage
from src.stages.java_build import JavaBuildStage
from src.stages.cmake_config import CMakeConfigStage
from src.stages.cpp_build import CppBuildStage
from src.stages.rpm_build import RpmBuildStage
from src.stages.container_build import ContainerBuildStage
from src.stages.publish import PublishStage

__all__ = [
    "VersionPrepStage",
    "JavaBuildStage",
    "CMakeConfigStage",
    "CppBuildStage",
    "RpmBuildStage",
    "ContainerBuildStage",
    "PublishStage",
]
