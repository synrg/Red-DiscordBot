import sys

import pytest

from redbot.core import _fork_info


def test_version_label_names_the_fork():
    """A forked bot must not report a version identical to unpatched upstream."""
    assert _fork_info.version_label("3.5.26") == f"3.5.26 ({_fork_info.FORK_NAME} fork)"


def test_divergences_cover_the_documented_patches():
    components = [component for component, _ in _fork_info.DIVERGENCES]
    assert components == ["aiohttp", "filelock", "Python"]


def test_divergence_rows_resolve_installed_versions():
    rows = {component: found for component, found, _ in _fork_info.divergences()}
    assert rows["Python"] == "{}.{}.{}".format(*sys.version_info[:3])
    for component in ("aiohttp", "filelock"):
        assert rows[component] != "not installed"


def test_ahead_summary_is_one_line():
    summary = _fork_info.ahead_summary()
    assert "\n" not in summary
    assert all(component in summary for component, _ in _fork_info.DIVERGENCES)


def test_fork_block_describes_each_divergence():
    block = _fork_info.fork_block_lines()
    for component, found, _ in _fork_info.divergences():
        assert any(line.startswith(f"{component} {found}") for line in block)


@pytest.mark.parametrize(
    ("describe", "expected"),
    [
        ("3.5.26-0-gabc1234\n", ("3.5.26", 0)),
        ("3.5.26-3-g5cd92a1a", ("3.5.26", 3)),
        ("3.5.25-12-gabc1234\n", ("3.5.25", 12)),
        ("garbage", None),
        ("", None),
    ],
)
def test_parse_describe(describe, expected):
    assert _fork_info.parse_describe(describe) == expected


def test_described_base_is_none_without_a_git_checkout(tmp_path, monkeypatch):
    """An sdist or a plain copy on a bot host must not break the banner."""
    monkeypatch.setattr(_fork_info, "project_root", lambda: str(tmp_path))
    _fork_info.described_base.cache_clear()
    try:
        assert _fork_info.described_base() is None
    finally:
        _fork_info.described_base.cache_clear()
