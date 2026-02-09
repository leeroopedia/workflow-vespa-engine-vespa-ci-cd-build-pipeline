"""Vespa Factory API client.

Provides typed methods for interacting with the Vespa Factory release
management system using Athenz mutual TLS authentication.

Reference:
    Vespa source ``.buildkite/factory-command.sh``.
"""

import json
import logging
import os
import subprocess
import time
from typing import Any, Optional

from src.utils.config import PipelineConfig

logger = logging.getLogger(__name__)


class FactoryClient:
    """Client for the Vespa Factory REST API.

    Authenticates via Athenz mTLS to obtain an OAuth2 bearer token,
    then uses that token for all Factory API calls.

    Args:
        config: Pipeline configuration instance.
    """

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config
        self._api_url = config.get(
            "factory.api_url", "https://api.factory.vespa.ai/factory/v1"
        )
        self._identity_path = config.get(
            "factory.identity_path", "/workspace/identity"
        )
        self._zts_url = config.get(
            "factory.zts_url",
            "https://zts.athenz.vespa-cloud.com:4443/zts/v1/oauth2/token",
        )
        self._token: Optional[str] = None

    def _get_token(self) -> str:
        """Obtain or reuse an Athenz OAuth2 bearer token."""
        if self._token:
            return self._token

        key = os.path.join(self._identity_path, "key")
        cert = os.path.join(self._identity_path, "cert")

        cmd = (
            f"curl -sL --key {key} --cert {cert} "
            f"-X POST -H 'Content-Type: application/x-www-form-urlencoded' "
            f"-d 'grant_type=client_credentials&scope=vespa.factory%3Adomain' "
            f'"{self._zts_url}"'
        )

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        self._token = data["access_token"]
        return self._token

    def _curl(self, method: str, endpoint: str, data: Optional[dict[str, Any]] = None) -> Any:
        """Make an authenticated request to the Factory API.

        Args:
            method: HTTP method (GET or POST).
            endpoint: Relative API path.
            data: Optional JSON body for POST requests.

        Returns:
            Parsed JSON response.
        """
        key = os.path.join(self._identity_path, "key")
        cert = os.path.join(self._identity_path, "cert")
        token = self._get_token()
        url = f"{self._api_url}/{endpoint}"

        parts = [f"curl -sL --key {key} --cert {cert}", f'-H "Authorization: Bearer {token}"']
        if data is not None:
            parts.append(f"-d '{json.dumps(data)}'")
        parts.append(f'"{url}"')

        cmd = " ".join(parts)
        logger.debug("Factory API request: %s %s", method, url)
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, check=True)

        if result.stdout.strip():
            return json.loads(result.stdout)
        return None

    def get_version(self, version: str) -> dict[str, Any]:
        """Retrieve version information from the Factory.

        Args:
            version: The Vespa version string.

        Returns:
            Version metadata dictionary.
        """
        return self._curl("GET", f"versions/{version}")

    def create_build(self, pipeline_id: int, platform: str = "opensource_centos7") -> dict[str, Any]:
        """Register a new build with the Factory.

        Args:
            pipeline_id: Buildkite pipeline identifier.
            platform: Factory platform name.

        Returns:
            Created build record.
        """
        build_number = int(os.environ.get("BUILDKITE_BUILD_NUMBER", "0"))
        return self._curl("POST", "builds", {
            "startSeconds": int(time.time()),
            "sdApiUrl": "https://api.buildkite.com/",
            "pipelineId": pipeline_id,
            "jobId": 0,
            "buildId": build_number,
            "platform": platform,
        })

    def create_release(self, system_name: str = "opensource") -> dict[str, Any]:
        """Create a new release record.

        Args:
            system_name: Target system name.

        Returns:
            Created release record.
        """
        return self._curl("POST", "releases", {
            "startSeconds": int(time.time()),
            "systemName": system_name,
        })

    def update_build_status(
        self, pipeline_id: int, status: str, description: str
    ) -> dict[str, Any]:
        """Update the status of an existing build.

        Args:
            pipeline_id: Buildkite pipeline identifier.
            status: New status string.
            description: Human-readable status description.

        Returns:
            Updated build record.
        """
        build_number = int(os.environ.get("BUILDKITE_BUILD_NUMBER", "0"))
        factory_build = (pipeline_id << 32) | (build_number & 0xFFFFFF)
        return self._curl("POST", f"builds/{factory_build}/status", {
            "updatedSeconds": int(time.time()),
            "sdApiUrl": "https://api.buildkite.com/",
            "pipelineId": pipeline_id,
            "jobId": 0,
            "buildId": factory_build,
            "status": status,
            "description": description,
        })
