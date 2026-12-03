"""Following a symlink under the default ``follow_symlinks`` warns (i2mint/config2py#54).

The default (``None``) still follows, but warns with ``SymlinkFollowedWarning`` when a
symlink is actually followed; ``True`` follows silently and ``False`` refuses.
"""

import os
import warnings

import pytest

from config2py import SymlinkFollowedWarning
from config2py.sync_store import _atomic_write
from config2py.util import atomic_write_bytes, secure_open
import config2py.util as util
import config2py.sync_store as sync_store

pytestmark = pytest.mark.skipif(
    not hasattr(os, "symlink") or os.name == "nt", reason="needs POSIX symlinks"
)


@pytest.fixture(autouse=True)
def _fresh_warning_registry():
    util._warned_followed_symlinks.clear()
    sync_store._warned_followed_symlinks.clear()


@pytest.fixture
def link(tmp_path):
    target = tmp_path / "target"
    target.write_text("x")
    link = tmp_path / "link"
    link.symlink_to(target)
    return link, target


def _write_secure(path, **kw):
    with secure_open(path, "w", **kw) as f:
        f.write("new")


WRITERS = {
    "secure_open": _write_secure,
    "atomic_write_bytes": lambda p, **kw: atomic_write_bytes(p, b"new", **kw),
    "sync_store._atomic_write": lambda p, **kw: _atomic_write(p, "new", **kw),
}


@pytest.mark.parametrize("writer", WRITERS.values(), ids=WRITERS.keys())
def test_default_follows_and_warns(link, writer):
    path, target = link
    with pytest.warns(SymlinkFollowedWarning, match="follow_symlinks=True"):
        writer(str(path))
    assert target.read_text() == "new"


@pytest.mark.parametrize("writer", WRITERS.values(), ids=WRITERS.keys())
def test_explicit_true_follows_silently(link, writer):
    path, target = link
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        writer(str(path), follow_symlinks=True)
    assert target.read_text() == "new"


@pytest.mark.parametrize("writer", WRITERS.values(), ids=WRITERS.keys())
def test_explicit_false_refuses(link, writer):
    path, target = link
    with pytest.raises(OSError):
        writer(str(path), follow_symlinks=False)
    assert target.read_text() == "x"


@pytest.mark.parametrize("writer", WRITERS.values(), ids=WRITERS.keys())
def test_plain_file_does_not_warn(tmp_path, writer):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        writer(str(tmp_path / "plain"))
