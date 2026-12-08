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
    assert got == "D:\\PD\\demo\\data"
    with patch.dict(os.environ, {"PROGRAMDATA": ""}):  # blank: never a relative path
        got = scoped_app_folder("demo", "data", scope="system", platform="win32")
    assert got == "C:\\ProgramData\\demo\\data"


def test_system_scope_prefers_systemd_variables_and_refuses_other_unixes():
    with patch.dict(os.environ, {"STATE_DIRECTORY": "/var/lib/x:/var/lib/y"}):
        assert scoped_app_folder("demo", "data", scope="system", platform="linux") == (
            "/var/lib/x"
        )
    with pytest.raises(NotImplementedError):
        scoped_app_folder("demo", scope="system", platform="freebsd14")


def test_project_root_is_made_absolute(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    got = scoped_app_folder("demo", scope="project", root="rel")
    assert os.path.isabs(got) and got.endswith(os.path.join("rel", ".demo", "data"))


def test_project_folder_is_gitignored_and_private(tmp_path):
    folder = AppData("demo", scope="project", root=tmp_path).app_folder(folder_kind="config")
    assert (tmp_path / ".demo" / ".gitignore").read_text() == "*\n"
    if os.name != "nt":
        assert (tmp_path / ".demo").stat().st_mode & 0o077 == 0
        assert folder.stat().st_mode & 0o077 == 0


def test_system_folder_is_not_retightened_and_refusal_explains(tmp_path):
    from config2py.scopes import ensure_folder

    existing = tmp_path / "svc"
    existing.mkdir(mode=0o750)
    existing.chmod(0o750)
    ensure_folder(existing, scope="system")
    assert existing.stat().st_mode & 0o777 == 0o750 or os.name == "nt"
    with patch("os.makedirs", side_effect=PermissionError("denied")):
        with pytest.raises(PermissionError, match="systemd"):
            ensure_folder(tmp_path / "nope", scope="system")


def test_appdata_without_new_attributes_keeps_the_default_layout(tmp_path):
    class Old(AppData):
        def __init__(self, app_name):  # as a subclass written before scopes
            self.app_name, self.package_name = app_name, app_name
            self.seed_data_dir = "_seed_data"

    with patch.dict(os.environ, {config2py_env_var.data: str(tmp_path)}):
        assert Old("demo").app_folder() == tmp_path / "demo"


def test_appdata_refuses_combinations_that_cannot_work(tmp_path):
    with pytest.raises(ValueError, match="native"):
        AppData("demo", scope="system", native=True)
    with pytest.raises(ValueError, match="root"):
        AppData("demo", root=tmp_path)
    with pytest.raises(ValueError, match="NAME"):
        AppData("demo", env_override="/srv/x")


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


def test_several_systemd_folders_go_each_to_its_app_never_the_first_to_all():
    """systemd lists one folder per directory the service asked for: with several, an app
    named in the list gets its own, not the first."""
    plat = "linux"
    with patch.dict(os.environ, {"STATE_DIRECTORY": "/var/lib/svc-a:/var/lib/svc-b"}):
        a = scoped_app_folder("svc-a", "data", scope="system", platform=plat)
        b = scoped_app_folder("svc-b", "data", scope="system", platform=plat)
    assert (a, b) == ("/var/lib/svc-a", "/var/lib/svc-b")


def test_appdata_keeps_the_project_folder_it_was_given_after_a_chdir(tmp_path, monkeypatch):
    """A relative root is the project folder at construction, not of a later chdir."""
    (tmp_path / "proj").mkdir()
    (tmp_path / "elsewhere").mkdir()
    monkeypatch.chdir(tmp_path / "proj")
    data = AppData("demo", scope="project", root=".")
    before = data.app_folder()
    monkeypatch.chdir(tmp_path / "elsewhere")
    assert data.app_folder() == before
    assert str(before).startswith(str(tmp_path / "proj"))
