"""get_app_data_folder's read-side fallback to the old config location (config2py#12).

Before 0.1.41 ``get_app_data_folder`` returned ``~/.config/<app>``; it now returns
``~/.local/share/<app>``. These tests run in a fake home with the XDG variables (and the
CONFIG2PY_* overrides, which win everywhere) pointed into it, so nothing real is touched.
"""

import os
import warnings

import pytest

import config2py.util as util
from config2py import get_app_data_folder, migrate_app_data_folder


@pytest.fixture
def home(tmp_path, monkeypatch):
    config, data = tmp_path / "config", tmp_path / "data"
    for var in ("CONFIG2PY_CONFIG_DIR", "CONFIG2PY_DATA_DIR"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("CONFIG2PY_CONFIG_DIR", str(config))
    monkeypatch.setenv("CONFIG2PY_DATA_DIR", str(data))
    monkeypatch.delenv(util.LEGACY_DATA_FALLBACK_ENV_VAR, raising=False)
    monkeypatch.setattr(util, "_warned_legacy_folders", set())
    monkeypatch.setattr(util, "_legacy_choice", {})
    return config, data


def _snapshot(root):
    """Every path under ``root`` with its size and mtime: proves nothing was written."""
    seen = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            path = os.path.join(dirpath, name)
            stat = os.stat(path)
            seen[path] = (stat.st_size, stat.st_mtime_ns)
    return seen


def _write(folder, name="notes.txt", text="old"):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text)


def test_the_data_folder_is_preferred_when_it_holds_data(home):
    config, data = home
    _write(config / "app")
    _write(data / "app", text="new")
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # no warning at all
        assert get_app_data_folder("app") == str(data / "app")


def test_with_no_old_data_it_is_the_plain_data_folder_and_silent(home):
    _, data = home
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert get_app_data_folder("app") == str(data / "app")


def test_old_data_is_found_once_with_one_warning_naming_the_helper(home):
    config, data = home
    _write(config / "app")
    with pytest.warns(
        FutureWarning, match=r"migrate_app_data_folder\('app'\)"
    ) as record:
        assert get_app_data_folder("app") == str(config / "app")
    assert len(record) == 1
    with warnings.catch_warnings():  # the second call is silent
        warnings.simplefilter("error")
        assert get_app_data_folder("app") == str(config / "app")
    assert not (data / "app").exists()  # and nothing was created in the data tree


def test_each_app_warns_once(home):
    config, _ = home
    _write(config / "one")
    _write(config / "two")
    with pytest.warns(FutureWarning) as record:
        get_app_data_folder("one")
        get_app_data_folder("two")
        get_app_data_folder("one")
    assert len(record) == 2


def test_the_switch_turns_the_fallback_off_silently(home, monkeypatch):
    config, data = home
    _write(config / "app")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert get_app_data_folder("app", legacy_fallback=False) == str(data / "app")
        for off in ("0", "false", "No", "OFF"):
            monkeypatch.setenv(util.LEGACY_DATA_FALLBACK_ENV_VAR, off)
            assert get_app_data_folder("app") == str(data / "app")
        # the argument wins over the environment, both ways
        assert get_app_data_folder("app", legacy_fallback=False) == str(data / "app")
    monkeypatch.setenv(util.LEGACY_DATA_FALLBACK_ENV_VAR, "0")
    with pytest.warns(FutureWarning):
        assert get_app_data_folder("app", legacy_fallback=True) == str(config / "app")


def test_nothing_is_written_to_the_old_tree(home):
    config, data = home
    _write(config / "app")
    (config / "app" / "sub").mkdir()
    (config / "app" / "sub" / "deep.txt").write_text("x")
    before = _snapshot(config)
    with pytest.warns(FutureWarning):
        get_app_data_folder("app", ensure_exists=True)
    assert _snapshot(config) == before
    assert not data.exists() or not (data / "app").exists()  # ensure_exists skipped too


def test_a_marker_only_old_folder_is_not_data(home):
    config, data = home
    _write(config / "app", name=".config2py", text="Created by config2py.")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert get_app_data_folder("app") == str(data / "app")


def test_a_marker_only_new_folder_still_falls_back(home):
    config, data = home
    _write(config / "app")
    _write(data / "app", name=".config2py", text="Created by config2py.")
    with pytest.warns(FutureWarning):
        assert get_app_data_folder("app") == str(config / "app")


def test_ensure_exists_creates_the_data_folder_when_there_is_nothing_old(home):
    _, data = home
    path = get_app_data_folder("app", ensure_exists=True)
    assert path == str(data / "app") and os.path.isdir(path)
    assert os.path.exists(os.path.join(path, ".config2py"))  # the setup callback ran


def test_another_folder_kind_gets_no_fallback(home):
    config, _ = home
    _write(config / "app")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert get_app_data_folder("app", folder_kind="config") == str(config / "app")
        assert get_app_data_folder("app", folder_kind="cache").endswith("app")


def test_a_subpath_app_name_works(home):
    config, _ = home
    _write(config / "slang" / "data")
    with pytest.warns(FutureWarning):
        assert os.path.normpath(get_app_data_folder("slang/data")) == str(
            config / "slang" / "data"
        )


# -- the migration helper ----------------------------------------------------


def test_migrate_copies_and_never_moves_or_deletes(home):
    config, data = home
    _write(config / "app", text="old")
    (config / "app" / "sub").mkdir()
    (config / "app" / "sub" / "deep.txt").write_text("deep")
    _write(config / "app", name=".config2py", text="marker")
    before = _snapshot(config)
    assert migrate_app_data_folder("app") == [
        "notes.txt",
        "sub/deep.txt".replace("/", os.sep),
    ]
    assert (data / "app" / "notes.txt").read_text() == "old"
    assert (data / "app" / "sub" / "deep.txt").read_text() == "deep"
    assert not (data / "app" / ".config2py").exists()  # the marker is not data
    assert _snapshot(config) == before  # the old tree is untouched


def test_after_migrating_the_data_folder_is_preferred_silently(home):
    config, data = home
    _write(config / "app")
    migrate_app_data_folder("app")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert get_app_data_folder("app") == str(data / "app")


def test_migrate_keeps_files_already_in_the_data_folder_unless_told_to(home):
    config, data = home
    _write(config / "app", text="old")
    _write(data / "app", text="new")
    assert migrate_app_data_folder("app") == []
    assert (data / "app" / "notes.txt").read_text() == "new"
    assert migrate_app_data_folder("app", overwrite=True) == ["notes.txt"]
    assert (data / "app" / "notes.txt").read_text() == "old"


def test_migrate_dry_run_creates_nothing_and_a_second_run_is_a_no_op(home):
    config, data = home
    _write(config / "app")
    assert migrate_app_data_folder("app", dry_run=True) == ["notes.txt"]
    assert not data.exists()
    assert migrate_app_data_folder("app") == ["notes.txt"]
    assert migrate_app_data_folder("app") == []


def test_migrate_with_no_old_folder_does_nothing(home):
    _, data = home
    assert migrate_app_data_folder("ghost") == []
    assert not data.exists()


def test_migrate_where_both_kinds_are_one_folder_does_nothing(tmp_path, monkeypatch):
    same = tmp_path / "same"
    monkeypatch.setenv("CONFIG2PY_CONFIG_DIR", str(same))
    monkeypatch.setenv("CONFIG2PY_DATA_DIR", str(same))
    _write(same / "app")
    assert migrate_app_data_folder("app") == []


# -- what the review found (config2py#12) -------------------------------------


def test_the_configs_folder_config2py_keeps_is_configuration_not_legacy_data(home):
    """A new user's API key lives in ~/.config/<app>/configs; that must not make the
    fallback hand the config folder out as the data folder."""
    config, data = home
    _write(config / "app" / "configs", name="API_KEY", text="secret")
    _write(config / "app", name=".config2py", text="marker")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert get_app_data_folder("app", ensure_exists=True) == str(data / "app")
    assert migrate_app_data_folder("app") == []  # and the secrets are not copied
    assert not (data / "app" / "configs").exists()


def test_data_next_to_the_configs_folder_still_counts(home):
    config, _ = home
    _write(config / "app" / "configs", name="API_KEY", text="secret")
    _write(config / "app", name="notes.txt")
    with pytest.warns(FutureWarning):
        assert get_app_data_folder("app") == str(config / "app")


def test_the_path_an_app_was_given_does_not_change_under_it(home):
    config, data = home
    _write(config / "app")
    with pytest.warns(FutureWarning):
        first = get_app_data_folder("app")
    _write(data / "app", name="stray.txt", text="from another writer")
    assert get_app_data_folder("app") == first == str(config / "app")


def test_the_warning_is_remembered_only_once_it_was_issued(home):
    config, _ = home
    _write(config / "app")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with pytest.raises(FutureWarning):
            get_app_data_folder("app")
    with pytest.warns(FutureWarning):  # not swallowed by the failed first attempt
        get_app_data_folder("app")


@pytest.mark.skipif(os.name == "nt", reason="POSIX modes and symlinks")
def test_migrate_skips_links_and_keeps_folder_modes(home):
    config, data = home
    _write(config / "app", text="old")
    sub = config / "app" / "private"
    sub.mkdir()
    (sub / "key.txt").write_text("k")
    os.chmod(sub, 0o700)
    outside = config / "outside.txt"
    outside.write_text("not this app's")
    os.symlink(outside, config / "app" / "link_file")
    os.symlink(config / "nowhere", config / "app" / "dangling")
    os.symlink(sub, config / "app" / "link_dir")
    assert migrate_app_data_folder("app") == [
        "notes.txt",
        os.path.join("private", "key.txt"),
    ]
    assert not (data / "app" / "link_file").exists()
    assert (data / "app" / "private").stat().st_mode & 0o777 == 0o700


# --- legacy_fallback as a rule: (new folder, old folder) -> folder to use, or None (#94) ---


def test_a_callable_returning_the_old_folder_uses_it_even_where_the_builtin_rule_would_not(
    home,
):
    config, data = home
    _write(config / "app")
    _write(data / "app", text="new")  # the built-in rule would keep the data folder
    before = _snapshot(config.parent)
    with pytest.warns(FutureWarning):
        got = get_app_data_folder("app", legacy_fallback=lambda new, old: old)
    assert got == str(config / "app")
    assert _snapshot(config.parent) == before  # nothing written to either tree


def test_a_callable_returning_none_uses_the_new_folder_even_with_legacy_data(home):
    config, data = home
    _write(config / "app")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert get_app_data_folder("app", legacy_fallback=lambda n, o: None) == str(
            data / "app"
        )


def test_a_callable_receives_the_new_and_the_old_folder(home):
    config, data = home
    seen = []
    get_app_data_folder("app", legacy_fallback=lambda n, o: seen.append((n, o)))
    assert seen == [(str(data / "app"), str(config / "app"))]


def test_a_callable_may_name_any_folder(home, tmp_path):
    other = tmp_path / "elsewhere"
    with pytest.warns(FutureWarning):
        assert get_app_data_folder("app", legacy_fallback=lambda n, o: str(other)) == str(
            other
        )


def test_an_exception_from_the_callable_propagates(home):
    def boom(new, old):
        raise RuntimeError("the rule failed")

    with pytest.raises(RuntimeError, match="the rule failed"):
        get_app_data_folder("app", legacy_fallback=boom)


def test_the_warning_for_a_callable_comes_once_per_folder_pair(home):
    config, _ = home
    _write(config / "app")
    with pytest.warns(FutureWarning):
        get_app_data_folder("app", legacy_fallback=lambda n, o: o)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert get_app_data_folder("app", legacy_fallback=lambda n, o: o) == str(
            config / "app"
        )


@pytest.mark.parametrize("word", ["0", "false", "no", "off"])
def test_the_env_off_switch_still_wins_over_the_default_and_a_callable_overrides_it(
    home, monkeypatch, word
):
    config, data = home
    _write(config / "app")
    monkeypatch.setenv(util.LEGACY_DATA_FALLBACK_ENV_VAR, word)
    assert get_app_data_folder("app") == str(data / "app")  # off by default
    with pytest.warns(FutureWarning):  # an explicit argument asks for it
        assert get_app_data_folder("app", legacy_fallback=lambda n, o: o) == str(
            config / "app"
        )


def test_the_callable_is_not_consulted_for_other_folder_kinds(home):
    called = []
    get_app_data_folder(
        "app", folder_kind="cache", legacy_fallback=lambda n, o: called.append(1)
    )
    assert called == []


def test_a_callers_rule_is_always_asked_even_after_the_built_in_rule_chose(home):
    """The built-in rule's choice is sticky in a process, but never overrides a caller's
    own rule, as the docstring says ("a callable replaces the built-in rule")."""
    config, data = home
    _write(config / "demoapp")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert get_app_data_folder("demoapp") == str(config / "demoapp")
    assert get_app_data_folder("demoapp", legacy_fallback=lambda n, o: None) == str(
        data / "demoapp"
    )
