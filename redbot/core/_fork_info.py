"""Identify this Dronefly fork of Red, and where it runs ahead of upstream.

Dronefly ships a fork of Red (``synrg/Red-DiscordBot``, branch ``dronefly/3.5``) that is
upstream 3.5.x plus a small, documented patch list - see ``DRONEFLY-PATCHES.md`` in the
repository root. Without this module a forked bot is indistinguishable from an unpatched
one: the startup banner, ``[p]info`` and ``[p]debuginfo`` all report the bare upstream
version, and "3.5.26" is exactly what a bot with none of our fixes also reports.

Installed versions are resolved at runtime, so the list cannot drift from what a given
deployment actually has. A checkout that is not a git repo (an sdist or a plain copy on a
bot host) simply omits the "commits ahead" hint rather than failing.

This module is a Dronefly addition; upstream Red has no equivalent.
"""

from __future__ import annotations

import os
import subprocess
import sys
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from typing import List, Optional, Tuple

FORK_NAME = "Dronefly"
FORK_REPO = "https://github.com/synrg/Red-DiscordBot"
FORK_BRANCH = "dronefly/3.5"
FORK_URL = f"{FORK_REPO}/tree/{FORK_BRANCH}"

#: (component, what upstream Red 3.5.x pins or requires) for each place we are ahead.
#: Keep this in step with DRONEFLY-PATCHES.md; drop an entry when upstream adopts it.
DIVERGENCES: Tuple[Tuple[str, str], ...] = (
    ("aiohttp", "3.5.x caps it at <3.10, holding it at 3.9.5 and its advisories"),
    ("filelock", "3.5.x pins 3.16.1, which carries advisories"),
    ("Python", "3.5.x requires >=3.8.1,<3.12; this fork backports 3.6's >=3.11,<3.15"),
)


def installed_version(distribution: str) -> str:
    """Version of an installed distribution, or a readable stand-in if it is missing."""
    try:
        return version(distribution)
    except PackageNotFoundError:
        return "not installed"


def divergences() -> List[Tuple[str, str, str]]:
    """(component, version in this build, what upstream pins) for each divergence."""
    rows = []
    for component, upstream in DIVERGENCES:
        if component == "Python":
            found = "{}.{}.{}".format(*sys.version_info[:3])
        else:
            found = installed_version(component)
        rows.append((component, found, upstream))
    return rows


def parse_describe(text: str) -> Optional[Tuple[str, int]]:
    """Turn ``git describe --long`` output into (tag, commits since tag)."""
    parts = text.strip().rsplit("-", 2)
    if len(parts) != 3:
        return None
    tag, count, _commit = parts
    try:
        return tag, int(count)
    except ValueError:
        return None


def project_root() -> str:
    """The checkout root, i.e. two levels above ``redbot``."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@lru_cache(maxsize=1)
def described_base() -> Optional[Tuple[str, int]]:
    """(tag, commits ahead of it) for this checkout, or None when we cannot tell."""
    root = project_root()
    if not os.path.exists(os.path.join(root, ".git")):
        return None
    try:
        output = subprocess.run(
            ("git", "describe", "--tags", "--long", "--match", "[0-9]*"),
            cwd=root,
            check=True,
            capture_output=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return parse_describe(output.stdout.decode("utf-8", "replace"))


def version_label(upstream_version: str) -> str:
    """How this build should state its Red version: ``3.5.26 (Dronefly fork)``."""
    return f"{upstream_version} ({FORK_NAME} fork)"


def ahead_summary() -> str:
    """One line naming what this build carries beyond upstream (banner, debuginfo)."""
    return ", ".join(f"{component} {found}" for component, found, _ in divergences())


def ahead_lines() -> List[str]:
    """Detail lines for ``[p]info`` / ``[p]debuginfo``: what, and what upstream pins."""
    return [f"{component} {found} - {upstream}" for component, found, upstream in divergences()]


def fork_block_lines() -> List[str]:
    """A complete description of this build, one line per statement (no links)."""
    lines = []
    described = described_base()
    if described is not None:
        tag, ahead = described
        if ahead:
            lines.append(f"{ahead} commits ahead of the {tag} tag")
        else:
            lines.append(f"built from the {tag} tag")
    lines.extend(ahead_lines())
    return lines
