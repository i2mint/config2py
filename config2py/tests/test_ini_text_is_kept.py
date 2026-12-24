"""An ini file keeps the text that a write doesn't change: ``[DEFAULT]`` and ``%``."""

from configparser import ConfigParser
from pathlib import Path

import pytest

from config2py import codecs
from config2py.s_configparser import ConfigReader, ConfigStore
from config2py.sync_store import FileStore

INI_TEXT = """\
[DEFAULT]
home = /srv
retries = 3

[paths]
data = %(home)s/data
discount = 80%%

[server]
port = 80

"""


@pytest.fixture(params=[".ini", ".cfg"])
def ini_file(request, tmp_path):
    path = tmp_path / f"app{request.param}"
    path.write_text(INI_TEXT, encoding="utf-8")
    return path


def test_file_store_write_changes_only_what_was_set(ini_file):
    store = FileStore(ini_file)
    store["server"] = {"port": "8080"}
    expected = INI_TEXT.replace("port = 80", "port = 8080")
    assert ini_file.read_text(encoding="utf-8") == expected


def test_file_store_write_to_a_section_changes_only_that_section(ini_file):
    section = FileStore(ini_file, key_path="server")
    assert dict(section) == {"port": "80"}
    section["port"] = "8080"
    expected = INI_TEXT.replace("port = 80", "port = 8080")
    assert ini_file.read_text(encoding="utf-8") == expected

    parser = ConfigParser()  # and it still means the same to configparser
    parser.read(ini_file, encoding="utf-8")
    assert parser["paths"]["data"] == "/srv/data"
    assert parser["server"]["retries"] == "3"


def test_file_store_can_edit_the_defaults(ini_file):
    FileStore(ini_file, key_path="DEFAULT")["home"] = "/opt"
    assert ConfigReader(str(ini_file))["paths"]["data"] == "/opt/data"


def test_file_store_keeps_an_escaped_percent_sign(ini_file):
    FileStore(ini_file, key_path="server")["load"] = "50%% of max"
    assert ConfigReader(str(ini_file))["server"]["load"] == "50% of max"


def test_file_store_takes_any_percent_sign(ini_file):
    FileStore(ini_file, key_path="server")["load"] = "50% of max"
    assert FileStore(ini_file)["server"] == {"port": "80", "load": "50% of max"}


def test_a_repeated_default_block_is_one_section(tmp_path):
    text = "[DEFAULT]\na = 1\n[s]\nx = 1\n[DEFAULT]\nb = 2\n"
    path = tmp_path / "app.ini"
    path.write_text(text, encoding="utf-8")
    expected = {"DEFAULT": {"a": "1", "b": "2"}, "s": {"x": "1"}}
    assert dict(FileStore(path)) == expected
    assert codecs.decode_by_extension("app.ini", text.encode()) == expected


def test_a_file_without_defaults_lists_only_its_sections(tmp_path):
    path = tmp_path / "app.ini"
    path.write_text("[server]\nport = 80\n", encoding="utf-8")
    assert dict(FileStore(path)) == {"server": {"port": "80"}}


@pytest.mark.parametrize("ext", [".ini", ".cfg", ".conf"])
def test_ini_codec_round_trip_keeps_the_text(ext):
    decoded = codecs.decode_by_extension(f"app{ext}", INI_TEXT.encode())
    assert decoded["DEFAULT"] == {"home": "/srv", "retries": "3"}
    assert decoded["server"] == {"port": "80"}
    encoded = codecs.encode_by_extension(f"app{ext}", decoded)
    assert encoded.decode() == INI_TEXT


def test_ini_codec_encodes_any_percent_sign():
    encoded = codecs.encode_by_extension("app.ini", {"s": {"x": "50%"}})
    assert codecs.decode_by_extension("app.ini", encoded) == {"s": {"x": "50%"}}


# --------------------------------------------------------------------------------
# ConfigStore with a pathlib.Path


def test_config_store_saves_to_a_path_object(tmp_path):
    path = tmp_path / "app.ini"
    store = ConfigStore(path)
    assert not path.exists()
    store["server"] = {"port": "80"}
    assert ConfigReader(path).to_dict() == {"DEFAULT": {}, "server": {"port": "80"}}

    with ConfigStore(Path(path)) as store:
        store["server"]["port"] = "8080"
    assert ConfigReader(path)["server"]["port"] == "8080"
    del ConfigStore(path)["server"]
    assert ConfigReader(path).to_dict() == {"DEFAULT": {}}


def test_config_store_path_object_keeps_an_explicit_target_kind(tmp_path):
    path = tmp_path / "app.ini"
    path.write_text("[server]\nport = 80\n", encoding="utf-8")
    store = ConfigStore(path, target_kind="dict")
    store["other"] = {"a": "b"}
    assert path.read_text(encoding="utf-8") == "[server]\nport = 80\n"
    assert store.persist()["other"] == {"a": "b"}
