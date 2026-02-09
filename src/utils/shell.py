"""Shell command execution utilities.

Provides a thin wrapper around :mod:`subprocess` with consistent logging,
error handling, and optional dry-run support.
"""

import logging
import subprocess
import time
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def run_command(
    cmd: str,
    *,
    cwd: Optional[Path] = None,
    env: Optional[dict[str, str]] = None,
    dry_run: bool = False,
    check: bool = True,
    capture_output: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Execute a shell command with logging and timing.

    Args:
        cmd: The shell command string to execute.
        cwd: Working directory for the command. Defaults to the current directory.
        env: Additional environment variables merged with the current environment.
        dry_run: If True, log the command without executing it.
        check: If True, raise :class:`subprocess.CalledProcessError` on non-zero exit.
        capture_output: If True, capture stdout and stderr.

    Returns:
        The completed process result.

    Raises:
        subprocess.CalledProcessError: When the command fails and *check* is True.

    Examples:
        >>> result = run_command("echo hello", capture_output=True)
        >>> result.stdout.strip()
        'hello'
    """
    if dry_run:
        logger.info("[DRY RUN] %s", cmd)
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

    import os
    merged_env = {**os.environ}
    if env:
        merged_env.update(env)

    logger.info("Running: %s", cmd)
    start = time.monotonic()

    result = subprocess.run(
        cmd,
        shell=True,
        cwd=cwd,
        env=merged_env,
        check=check,
        capture_output=capture_output,
        text=True,
    )

    elapsed = time.monotonic() - start
    logger.info("Completed in %.1fs (exit code %d)", elapsed, result.returncode)
    return result
