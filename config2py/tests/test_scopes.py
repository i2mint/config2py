"""Routing an app's folders by deployment shape: user, system, project, env override."""

import os
import sys
from unittest.mock import patch

import pytest

from config2py.scopes import SYSTEM_FOLDERS, scoped_app_folder
from config2py.util import AppData, config2py_env_var, get_app_folder

KINDS = ("config", "data", "cache", "state", "runtime")


def test_user_scope_is_exactly_what_get_app_folder_says():
    for kind in KINDS:
        assert scoped_app_folder("demo", kind) == get_app_folder(
            "demo", folder_kind=kind
        )


def test_system_scope_follows_the_fhs_on_linux_and_keeps_state_apart_from_data():
    got = {
        k: scoped_app_folder("demo", k, scope="system", platform="linux") for k in KINDS
    }
    assert got == {
        "config": "/etc/demo",
        "data": "/var/lib/demo",
        "state": "/var/log/demo",
        "cache": "/var/cache/demo",
        "runtime": "/run/demo",
    }
    assert set(SYSTEM_FOLDERS["darwin"]) == set(KINDS)


def test_system_scope_on_macos_and_windows():
    assert scoped_app_folder("demo", "cache", scope="system", platform="darwin") == (
        "/Library/Caches/demo"
    )
    with patch.dict(os.environ, {"PROGRAMDATA": "D:\\PD"}):
        got = scoped_app_folder("demo", "data", scope="system", platform="win32")
    assert got.startswith("D:\\PD") and got.endswith("data") and "demo" in got


def test_project_scope_needs_a_root_and_puts_one_folder_in_it(tmp_path):
    with pytest.raises(ValueError, match="root"):
        scoped_app_folder("demo", scope="project")
    assert scoped_app_folder("demo", "state", scope="project", root=tmp_path) == str(
        tmp_path / ".demo" / "state"
    )


def test_env_override_beats_every_scope_but_only_when_absolute(tmp_path):
    with patch.dict(os.environ, {"DEMO_DIR": str(tmp_path)}):
        for scope in ("user", "system"):
            got = scoped_app_folder(
                "demo", "data", scope=scope, env_override="DEMO_DIR"
            )
            assert got == str(tmp_path / "data")
    with patch.dict(os.environ, {"DEMO_DIR": "relative/dir"}):
        got = scoped_app_folder(
            "demo", "data", scope="system", env_override="DEMO_DIR", platform="linux"
        )
        assert got == "/var/lib/demo"  # a relative path is ignored, as for XDG


def test_unknown_scope_or_kind_is_refused():
    with pytest.raises(ValueError, match="scope"):
        scoped_app_folder("demo", scope="cloud")
    with pytest.raises(ValueError, match="folder_kind"):
        scoped_app_folder("demo", "logs")


def test_native_needs_platformdirs_and_says_so(monkeypatch):
    monkeypatch.setitem(sys.modules, "platformdirs", None)  # as if not installed
    with pytest.raises(ImportError, match="platformdirs"):
        scoped_app_folder("demo", native=True)


def test_native_uses_platformdirs_when_there():
    platformdirs = pytest.importorskip("platformdirs")
    got = scoped_app_folder("demo", "config", native=True)
    assert got == str(
        platformdirs.PlatformDirs("demo", appauthor=False).user_config_dir
    )


def test_appdata_default_is_unchanged_and_scopes_route_its_folders(tmp_path):
    with patch.dict(os.environ, {config2py_env_var.data: str(tmp_path / "xdg")}):
        assert AppData("demo").app_folder() == tmp_path / "xdg" / "demo"
    project = AppData("demo", scope="project", root=tmp_path)
    assert project.app_folder(folder_kind="data") == tmp_path / ".demo" / "data"
    assert (
        project.get_artifact_dir("runs")
        == tmp_path / ".demo" / "data" / "artifacts" / "runs"
    )
    assert (tmp_path / ".demo" / "data").stat().st_mode & 0o077 == 0 or os.name == "nt"


def test_appdata_refuses_a_bad_scope_at_construction():
    with pytest.raises(ValueError, match="root"):
        AppData("demo", scope="project")
    with pytest.raises(ValueError, match="scope"):
        AppData("demo", scope="cloud")
