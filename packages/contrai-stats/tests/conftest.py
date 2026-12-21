"""Shared fixtures for the ``contrai-stats`` suite.

An autouse redirect of ``CONTRAI_HOME``: the default records root and the
default report directory both resolve under it, and a test suite must
never read or write the developer's real ``~/.contrai`` (CLAUDE.md §10).

Like ``contrai-data``'s, this directory deliberately has **no**
``__init__.py``: a second ``tests`` package carrying a ``conftest.py``
would register as ``tests.conftest`` twice and abort a whole-workspace
``uv run pytest``.
"""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def contrai_home(tmp_path, monkeypatch):
    """Point ``CONTRAI_HOME`` at a scratch directory for every test.

    Returns:
        The scratch home directory.
    """

    home = tmp_path / "contrai-home"
    home.mkdir()
    monkeypatch.setenv("CONTRAI_HOME", str(home))
    return home
