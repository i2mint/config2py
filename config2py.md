> built 2026-12-24 02:30 UTC from df19d16 (master) · config2py 0.1.92. Details: build_info.json

# index.html.md

# config2py

Get configuration values and secrets into Python code through layered sources (environment variables, then a local config folder, then a one-time prompt whose answer is saved for next time), instead of hand-rolling `os.environ`, a `.env` file and an `input()` in every script or notebook. It also gives you per-app config, data and cache folders, and config files you edit as dicts.

```default
pip install config2py
```

Two dependencies, `dol` and `i2`. [Documentation](https://i2mint.github.io/config2py/)

## What it does

- Resolve an API key or setting from environment variables, then a saved local config, and in interactive sessions only, a one-time prompt that masks secret-looking keys and saves the answer.
- Compose any lookup chain over dicts, callables and [dol](https://github.com/i2mint/dol) stores with `get_config`.
- Find the right per-user folder for an app’s config, data, cache or state files, overridable by environment variables.
- Edit JSON, INI, YAML or TOML files as dicts that save on write (`FileStore`, `ConfigStore`), and encode or decode bytes by file extension.

A minimal, non-interactive example:

```python
from config2py import simple_config_getter

get = simple_config_getter("myapp", ask_user_if_key_not_found=False)
get.configs["MYAPP_MODEL"] = "small"  # saved as a file in ~/.config/myapp/configs/
assert get("MYAPP_MODEL") == "small"  # an env var named MYAPP_MODEL would win
```

# For AI agents

`config2py` ships tooling for coding agents. If you are one, start here.

**Skills** ([Agent Skills](https://agentskills.io) format), for any agent host. Install one with `gh skill`:

```bash
gh skill install i2mint/config2py config2py-quickstart --agent claude-code   # or copilot, cursor, codex, gemini
```

| Skill                  | Use it to                                                              |
|------------------------|------------------------------------------------------------------------|
| `config2py-quickstart` | use config2py to get configuration values and secrets into Python code |
| `config2py-dev`        | work on the config2py codebase itself                                  |

The same skills are inside the wheel, under `config2py/data/skills/`.

**Instruction files**: `.claude/CLAUDE.md` (Claude Code).

**The documentation, machine-readable**: [`llms.txt`](https://i2mint.github.io/config2py/llms.txt) indexes every page; [`config2py.md`](https://i2mint.github.io/config2py/config2py.md) is the whole documentation in one file; every page has a `.md` twin; [`objects.inv`](https://i2mint.github.io/config2py/objects.inv) maps symbols to URLs. The full list, with install lines, is on the site’s [For AI agents](https://i2mint.github.io/config2py/ai-agents.html) page.

If you are a human, the rest of this README is written for you, starting at [The cherry on top: config_getter]().

# The cherry on top: config_getter

```python
from config2py import config_getter
```

Let’s start with an extremely convenient, no questions asked, object. Later, we’ll look under the hood to show the many tools that support it, and can be shaped to fit many desired behaviors.

What `config2py.config_getter(key)` will do is:

* search for `key` in your environment variables, and if not found…
* … search for it in a default local directory (more on that later), and if not found…
* … ask the user to enter the value that key should have, and then put it in the local directory mentioned above.

![image](https://github.com/i2mint/config2py/assets/1906276/09f287a8-05f9-4590-8664-10feda9ad617)

*Note: The “… ask the user to enter the value…” will be activated only when in an interactive environment (python console, jupyter notebook, etc.), as decided by the `config2py.is_repl()` function*

```python
config_getter("HOME")  # if you are using Linux/MacOS
# config_getter('USERPROFILE')  # if you are using Windows
```

```none
'/Users/alice'
```

Now, normally all systems come with a `HOME` environment variable (or a `USERPROFILE` on windows), so the above should always work fine. But see what happens if you ask for a key that is not an environment variable:

```python
my_config_val = config_getter("_TEST_NON_EXISTING_KEY_")  # triggers a user input dialog
# ... I enter 'my config value' in the dialog, and then...
my_config_val
```

```none
'my config value'
```

When the key looks like a secret (its name mentions `key`, `token`, `password`, `secret`, `api` and the like), what you type is masked, as with a password prompt. Other values, such as file paths, are echoed so you can see them. You can force either behaviour with `ask_user_for_input(..., mask_input=True)` (or `False`).

But if I do that again (even on a different day, somewhere else (on my same computer), in a different session), it will get me the value I entered in the user input dialog.

```python
# This time, no input dialog:
my_config_val = config_getter("_TEST_NON_EXISTING_KEY_")
my_config_val
```

```none
'my config value'
```

And of course, we give you a means to delete that value, since `config_getter` has a `configs` mapping (think `dict`) to the local files where it has been stored. You can do all the usual stuff you do with a `dict` (except the effects will be on local files), like list the keys (with `list(.)`), get values for a key (with `.[key]`), ask for the number of keys (`len(.)`), and, well, delete stuff:

```python
if "_TEST_NON_EXISTING_KEY_" in config_getter.configs:
    del config_getter.configs["_TEST_NON_EXISTING_KEY_"]
```

This tool allows you to:

* not have to set up any special configs stuff (unless you want/need to)
* enables you to share your notebooks (CLIs etc.) with others without having to pollute the code with configs-setup gunk…
* … including when you put local file/folder paths (or worse, secrets) in your notebook or code, which others then have to edit (instead, here, just enter a probably-unique name for the needed resource, then enter your filepath in the user input dialog instead)

This is very convenient in situations where user input (via things like `__builtins__.input` or `getpass.getpass` etc) is available. But **you should not use this to manage configurations/resources anywhere where there’s no a user to see and respond to the builtin user input dialog**

Don’t fret though, this `config_getter` is just our no-BS entry point to much more. Let’s have a slight look under its hood to see what else we can do with it.

And of course, if you’re that type, you can already have a look at [the documentation](https://i2mint.github.io/config2py/)

## `simple_config_getter`: Controlling your config_getter a bit more

If you look up for the definition of the `config_getter` function you imported above, you’ll find this: `config_getter = simple_config_getter()`. That is, it was created by `simple_config_getter` with its default arguments. Let’s have a look at what these are.

In fact, `simple_config_getter` is a function to make configuration getters that resemble the one we’ve seen above:

![image](https://github.com/i2mint/config2py/assets/1906276/09f287a8-05f9-4590-8664-10feda9ad617)

But where you can control what the central store (by default a local configuration files store) is, and whether to first search in environment variables or not, and whether to ask the user for the value, if not found before, or not.

```python
from config2py import simple_config_getter, get_configs_local_store
from i2 import Sig

print(*str(Sig(simple_config_getter)).split(","), sep="\n")
```

```none
(configs_src: str = '.../.config/config2py/configs'
 *
 first_look_in_env_vars: bool = True
 ask_user_if_key_not_found: bool = None
 config_store_factory: collections.abc.Callable = <function get_configs_local_store at 0x10a457370>)
```

`first_look_in_env_vars` specifies whether to look into environment variables first, or not.

`ask_user_if_key_not_found` specifies whether to ask the user if a configuration key is not found. The default is `None`, which will result in checking if you’re running in an interactive environment or not. When you use `config2py` in production though, you should definitely specify `ask_user_if_key_not_found=False` to make that choice explicit.

The `configs_src` default is automatically set to be the `config2py/configs` folder of your system’s config directory (following XDG standards on Unix/Linux/macOS). You can override this with environment variables like `CONFIG2PY_CONFIG_DIR`, `CONFIG2PY_DATA_DIR`, etc., or the standard XDG variables.

Your central store will be `config_store_factory(configs_src)`, and since you can also specify `config_store_factory`, you have total control over the store.

The default `config_store_factory` is `get_configs_local_store` which will give you a locally persisted store where if `configs_src`:

* is a directory (a path containing a separator), it’s assumed to be a folder of text files.
* is a file, it’s assumed to be an ini or cfg file.
* is a string, it’s assumed to be an app name, from which to create a config folder for with the default method

# Setting the config key search path

If you check out the code for `simple_config_getter`, you’ll find that all it it is simply setting the `sources` argument for the `get_config` function. Something more or less like:

```python
configs = config_store_factory(configs_src)
source = [
    os.environ,  # search in environment variables first
    configs,  # then search in configs
    user_gettable(configs),  # if not found, ask the user and store in
]
config_getter = get_config(sources=source)
```

So you see that you can easily define your own sources for configs, and in what order they should be searched. If you don’t want that “ask the user for the value” thing, you can just remove the `user_gettable(configs)` part. When there is nobody to ask (stdin closed or at end of file, as under cron or CI, or captured by pytest), the prompt raises `config2py.errors.UserInputUnavailable`, a `ConfigNotFound`, so `get_config` falls back to its `default` (or raises `ConfigNotFound`). If you wanted instead to add a place to look before the environment variables – say, you want to look in to local variables of the scope the config getter is **defined** (not called), you can stick `locals()` in front of the `os.environ`.

Let’s work through a custom-made `config_getter`.

```python
import os
import tempfile
from config2py import get_config, user_gettable
from dol import TextFiles

# A folder of text files: TextFiles("~/.my_configs/") would do too, if that directory
# exists (and a plain dict() works as well). Here, a fresh temporary folder:
my_configs = TextFiles(tempfile.mkdtemp() + os.sep)
config_getter = get_config(
    sources=[locals(), os.environ, my_configs, user_gettable(my_configs)]
)
```

Now let’s see what happens when we do:

```python
config_getter("SOME_CONFIG_KEY")
```

Well, it will first look in `locals()`, which is a dictionary containing local variables where the `config_getter` was **defined** (careful – not called!!). This is desirable sometimes when you define your `config_getter` in a module that has other python variables you’d like to use.

Assuming it doesn’t find such a key in `locals()` it goes on to try to find it in `os.environ`, which is a dict containing system environment variables.

Assuming it doesn’t find it there either (that is, doesn’t find a file with that name in the `my_configs` directory), it will prompt the user to enter the value of that key. The function finally returns with the value that the user entered.

But there’s more!

Now look at what’s in `my_configs`! If you’ve used `TextFiles`, look in the folder to see that there’s a new file. Either way, if you do:

```python
my_configs["SOME_CONFIG_KEY"]
```

You’ll now see the value the user entered.

This means what? This means that the next time you try to get the config:

```python
config_getter("SOME_CONFIG_KEY")
```

It will return the value that the user entered last time, without prompting the user again.

## SyncStore: Auto-Syncing Key-Value Stores

### Overview

`SyncStore` provides MutableMapping interfaces that automatically persist changes to backing storage. Changes sync immediately by default, or can be deferred using a context manager for efficient batch operations.

### Basic Usage

```python
from config2py.sync_store import FileStore, JsonStore

# Auto-detected from .json extension. create_file_content makes the file if it's
# missing (without it, a missing file raises FileNotFoundError).
config = FileStore("config.json", create_file_content=dict)
config["api_key"] = "secret"  # Syncs immediately

# Batch operations (deferred sync)
with config:
    config["a"] = 1
    config["b"] = 2
    config["c"] = 3
    # Syncs once on exit
```

### Nested Sections

```python
# Work with specific section via key_path (create_key_path_content creates the
# section if it's missing; without it, a missing section raises KeyError)
db_config = FileStore("config.json", key_path="database", create_key_path_content=dict)
db_config["host"] = "localhost"  # Only affects database section

# Dotted notation for deep nesting
items = FileStore(
    "config.json", key_path="app.settings.items", create_key_path_content=dict
)
items["item1"] = "value"
```

### Supported Formats

Auto-detected by extension:

- `.json` - JSON (stdlib)
- `.ini`, `.cfg` - INI files (stdlib). Values are read as written: `[DEFAULT]`, when it has values, is a section like any other and `%(name)s` is not expanded. `ConfigReader` and `ConfigStore` apply both, so write a literal `%` as `%%` if they read the file too. Comments and the case of keys are not kept.
- `.yaml`, `.yml` - YAML (if PyYAML installed)
- `.toml` - TOML (if tomli/tomllib installed)

Register custom formats:

```python
from config2py.sync_store import FileStore, register_extension


def load_kv(text: str) -> dict:
    return dict(line.split("=", 1) for line in text.splitlines() if line)


def dump_kv(data: dict) -> str:
    return "\n".join(f"{k}={v}" for k, v in data.items())


register_extension(".kv", load_kv, dump_kv)
store = FileStore("data.kv", create_file_content=dict)
store["answer"] = "42"
```

### Custom Backing Storage

```python
from config2py.sync_store import SyncStore

database = {"key": "old value"}  # stands in for any backing storage


# Any backing storage via loader/dumper
def my_loader():
    return dict(database)  # e.g. fetch_from_database()


def my_dumper(data):
    database.clear()  # e.g. save_to_database(data)
    database.update(data)


store = SyncStore(my_loader, my_dumper)
store["key"] = "value"  # Calls my_dumper
assert database == {"key": "value"}
```

### Key Classes

- **`SyncStore`** - Base class with loader/dumper functions
- **`FileStore`** - File-based with extension detection and key_path
- **`JsonStore`** - Explicit JSON with sensible defaults

# A few notable tools you can import from config2py

* `get_config`: Get a config value from a list of sources. See more below.
* `user_gettable`: Create a `GettableContainer` that asks the user for a value, optionally saving it.
* `ask_user_for_input`: Ask the user for input, optionally masking, validating and transforming the input. By default it masks prompts that look like they ask for a secret.
* `get_app_folder`: Returns the full path of a directory suitable for storing application-specific data for a given app name and folder kind (config, data, cache, state, runtime).
* `get_app_config_folder`: Specialized version of `get_app_folder` for configuration files.
* `get_app_data_folder`: Specialized version of `get_app_folder` for application data. Before 0.1.41 it returned the app’s *config* folder, so when the data folder is empty and the config folder of the same name holds files, it returns that old folder instead, with one `FutureWarning` per app (set `CONFIG2PY_LEGACY_DATA_FALLBACK=0` or pass `legacy_fallback=False` to switch this off; pass a callable `legacy_fallback=lambda new, old: folder_or_None` to decide for yourself which folder to use).
* `migrate_app_data_folder`: `migrate_app_data_folder("my_app")` copies those files from the old config folder to the data folder. It copies only (nothing is moved or deleted), keeps files already in the data folder unless `overwrite=True`, and takes `dry_run=True`.
* `get_configs_local_store`: Get a local store (mapping interface of local files) of configs for a given app or package name
* `configs`: A default store instance for configs, defaulting to a local store under a default configuration local directory.

## Where do the folders go? `AppData` scopes, and when to use `platformdirs` directly

`AppData("myapp")` puts a per-user app’s folders where config2py always has (XDG on Linux and macOS, `%APPDATA%` and `%LOCALAPPDATA%` on Windows; **state** is its own kind, apart from **data**). Other deployment shapes route with one keyword:

```python
AppData("myapp")  # per-user (the default, unchanged)
AppData(
    "myapp", scope="system"
)  # a daemon: /etc/myapp, /var/lib/myapp, /var/log/myapp ...
AppData(
    "myapp", scope="project", root=repo_dir
)  # inside a repo: <repo>/.myapp/<kind> (one folder to gitignore)
AppData(
    "myapp", env_override="MYAPP_DIR"
)  # a variable (e.g. in a systemd unit) puts every kind under <MYAPP_DIR>/<kind>
AppData(
    "myapp", native=True
)  # per-user, where the platform says (needs the `native` extra, i.e. platformdirs)
```

The table of locations is in `config2py.scopes`; `scoped_app_folder` answers without creating anything. Choices recorded: the per-user default stays as is (macOS keeps XDG, so existing apps keep finding their files) and `platformdirs` is opt-in (`native=True`), not a new dependency.

**`AppData` or `platformdirs`?** If all you need is three paths, `platformdirs` alone is enough: `PlatformDirs("myapp").user_config_dir` and friends, one small dependency, and nothing here to learn. Reach for `AppData` when you also want the rest of it: seeding editable resources and config from your package’s data on first access, artifact folders by kind, the `CONFIG2PY_*_DIR` overrides, folders created with private modes, and the scopes above.

## Hardening defaults are changing

Stores that write files (`get_configs_local_store`, `ConfigStore`, `SecureTextFiles`, `secure_open`, `atomic_write_bytes`) follow a symlink at a value file’s path by default. That is changing in a future minor release, in two steps:

* **Now:** following a symlink under the default (`follow_symlinks=None`) still works but issues a `SymlinkFollowedWarning` (once per link). Pass `follow_symlinks=True` to keep following silently, or `False` to refuse today.
* **Next minor release:** the default becomes `follow_symlinks=False`, and `on_unsafe_folder` (which already warns for a folder owned by another user or writable by its group) becomes `"raise"`. Pass `follow_symlinks=True` / `on_unsafe_folder="warn"` to keep today’s behavior.

## get_config

Get a config value from a list of sources.

This function acts as a mini-framework to construct config accessors including defining multiple sources of where to find these configs.

A source can be a function or a `GettableContainer`. (A `GettableContainer` is anything that can be indexed with brackets: `obj[k]`, like `dict`, `list`, `str`, etc..).

Let’s take two sources: a `dict` and a `Callable`.

```none
>>> from config2py import get_config
>>> def func(k):
...     if k == 'foo':
...         return 'quux'
...     elif k == 'green':
...         return 'eggs'
...     else:
...         raise KeyError(k)
>>> dict_ = {'foo': 'bar', 'baz': 'qux'}
>>> sources = [func, dict_]
```

See that `get_config` go through the sources in the order they were listed, and returns the first value it finds (or manages to compute) for the key:

`get_config` finds `'foo'` in the very first source (`func`):

```none
>>> get_config('foo', sources)
'quux'
```

But `baz` makes `func` raise a `KeyError` (it doesn’t have it), so it goes to the next source: `dict_`. There, it finds `'baz'` and returns its value:

```none
>>> get_config('baz', sources)
'qux'
```

On the other hand, no one manages to find a config value for `'no_a_key'`, so `get_config` raises an error:

```none
>>> get_config('no_a_key', sources)
Traceback (most recent call last):
...
config2py.errors.ConfigNotFound: Could not find config for key: no_a_key
```

But if you provide a default value, it will return that instead:

```none
>>> get_config('no_a_key', sources, default='default')
'default'
```

This “search the next source if the previous one fails” behavior only applies to errors that mean “not found”: the `config_not_found_exceptions` argument, which defaults to `config2py.base.DFLT_CONFIG_NOT_FOUND_EXCEPTIONS` (`KeyError`, `LookupError`, `FileNotFoundError`, `ConfigNotFound`). Any other error raised by a callable source (a network blip, a bug, rejected credentials) propagates, instead of being hidden by a silent move to the next, possibly less trusted, source. Before config2py 0.1.80 the default was `(Exception,)`, that is, *any* error; pass `config_not_found_exceptions=config2py.base.LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS` to keep that behaviour.

Further, your sources may return a value, but not one that you consider valid: For example, a sentinel like `None`. In this case you may want the search to continue. This is what the `val_is_valid` argument is for. It is a function that takes a value and returns a boolean. If it returns `False`, the search will continue. If it returns `True`, the search will stop and the value will be returned.

Finally, we have `egress : Callable[[KT, TT], VT]`. This is a function that takes a key and a value, and returns a value. It is called after the value has been found, and its return value is the one that is returned by `get_config`. This is useful if you want to do some post-processing on the value, or before you return the value, or if you want to do some caching.

```none
>>> config_store = dict()
>>> def store_before_returning(k, v):
...    config_store[k] = v
...    return v
>>> get_config('foo', sources, egress=store_before_returning)
'quux'
>>> config_store
{'foo': 'quux'}
```

Note that a source can be a callable or a `GettableContainer` (most of the time, a `Mapping` (e.g. `dict`)). Here, you should be compelled to use the resources of `dol` (https://pypi.org/project/dol/) which will allow you to make `Mapping`s for all sorts of data sources.

For more info, see: https://github.com/i2mint/config2py/issues/4

# user_gettable

So, what’s that `user_gettable`?

It’s a way for you to specify that the system should ask the user for a key, and optionally save it somewhere, plus many other parameters (like what to ask the user, etc.)

```python
from config2py.base import user_gettable

s = user_gettable()
s["SOME_KEY"]
# will trigger a prompt for the user to enter the value of SOME_KEY
# ... and when they do (say they entered 'SOME_VAL') it will return that value

# And if you specify a save_to store (usually a persistent MutableMapping made with the dol package)
# then it will save the value to that store for future use
d = dict(some="store")
s = user_gettable(save_to=d)
s["SOME_KEY"]
```

The asking function is pluggable (`user_asker`), which also makes `user_gettable` easy to use in tests and scripts:

```python
from config2py import user_gettable

d = dict(some="store")
s = user_gettable(save_to=d, user_asker=lambda prompt: "SOME_VAL")
assert s["SOME_KEY"] == "SOME_VAL"
assert d == {"some": "store", "SOME_KEY": "SOME_VAL"}
```

# For humans who still hand-edit their dotfiles

Welcome, fellow keyboard enthusiast. Here is what the sections above don’t already cover.

**Set up and run the tests** the way CI does. Doctests are a big part of the suite, and CI passes its own doctest flags, so use these:

```bash
git clone https://github.com/i2mint/config2py && cd config2py
uv venv .venv && . .venv/bin/activate && uv pip install -e . pytest ruff
python -m pytest config2py --doctest-modules -o doctest_optionflags='ELLIPSIS IGNORE_EXCEPTION_DETAIL' -q
ruff check .
```

The Python examples in this README, and in the bundled skill, are run by `config2py/tests/test_docs_examples.py` in a sandboxed home directory. If you add an example that prompts, put `<!-- no-test -->` on the line before its fence.

**Design, in three sentences.** `get_config` is a tiny framework: a source is anything you can index (`dict`, a [dol](https://github.com/i2mint/dol) store) or call, and the first source that yields a valid value wins. Everything else (`simple_config_getter`, `user_gettable`, the app folders) is a preset built on that one idea, so you can take any layer apart and recompose it. All platform-specific folder logic sits in one table, `config2py.util.app_folder_standards`, which takes the OS as an argument so both Windows and POSIX behaviour are tested on any machine.

**Contributing.** Issues and pull requests are welcome on [GitHub](https://github.com/i2mint/config2py/issues). About thirty packages depend on config2py, and a merge to `master` publishes a release to PyPI, so changes to defaults need a run of the dependents’ tests. Never edit the version number, because CI bumps it. The architecture notes and conventions a coding agent follows, in [`.claude/CLAUDE.md`]() and the [`config2py-dev`]() skill, are just as useful to humans.

**Questions** go to [GitHub issues](https://github.com/i2mint/config2py/issues).


# api.html.md

# API reference

| [`config2py`](_autosummary/config2py.html.md#module-config2py)   | Tools to read and write configurations from various sources and formats   |
|-------------------------------------------------------------------------------|---------------------------------------------------------------------------|


# _autosummary/config2py.html.md

# config2py

Tools to read and write configurations from various sources and formats

### Functions

| [`extract_exports`](_autosummary/config2py.html.md#config2py.extract_exports)(exports, \*[, on_missing])        | Get a dict of `{name: value}` pairs from the `name="value" pairs of unix export lines (that is, lines of the ``export NAME="VALUE"` format   |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------|
| [`get_configs_local_store`](_autosummary/config2py.html.md#config2py.get_configs_local_store)([config_src, ...])        | Get the local store of configs.                                                                                                              |
| [`simple_config_getter`](_autosummary/config2py.html.md#config2py.simple_config_getter)([configs_src, ...])          | Make a simple config getter from a "central" config source specification.                                                                    |
| `config_getter`([key, sources, default, ...])                                                      | Get a config value from a list of sources                                                                                                    |
| [`get_config`](_autosummary/config2py.html.md#config2py.get_config)([key, sources, default, egress, ...])  | Get a config value from a list of sources                                                                                                    |
| [`user_gettable`](_autosummary/config2py.html.md#config2py.user_gettable)([save_to, prompt_template, ...])    | Create a `GettableContainer` that asks the user for a value, optionally saving it.                                                           |
| [`sources_chainmap`](_autosummary/config2py.html.md#config2py.sources_chainmap)(sources[, val_is_valid, ...])    | Create a `ChainMap` from a list of sources.                                                                                                  |
| [`ask_user_for_input`](_autosummary/config2py.html.md#config2py.ask_user_for_input)(prompt[, default, ...])        | Ask the user for input, optionally masking, validating and transforming the input.                                                           |
| [`get_app_config_folder`](_autosummary/config2py.html.md#config2py.get_app_config_folder)([app_name, ...])            | Retrieve or create the app directory specific to the given app name and folder kind.                                                         |
| [`get_app_data_folder`](_autosummary/config2py.html.md#config2py.get_app_data_folder)([app_name, ...])              | The app's **data** folder (`~/.local/share/<app>` under XDG), with a read-side fallback to where it used to live.                            |
| [`get_app_folder`](_autosummary/config2py.html.md#config2py.get_app_folder)([app_name, setup_callback, ...])   | Retrieve or create the app directory specific to the given app name and folder kind.                                                         |
| [`get_configs_folder_for_app`](_autosummary/config2py.html.md#config2py.get_configs_folder_for_app)([app_name, ...])       | Retrieve or create the configs directory specific to the given app name.                                                                     |
| [`migrate_app_data_folder`](_autosummary/config2py.html.md#config2py.migrate_app_data_folder)([app_name, dry_run, ...]) | Copy an app's files from its old config-kind folder to its data folder.                                                                      |
| [`is_repl`](_autosummary/config2py.html.md#config2py.is_repl)()                                         | Determines if the Python interpreter is running in REPL.                                                                                     |
| [`parse_assignments_from_py_source`](_autosummary/config2py.html.md#config2py.parse_assignments_from_py_source)(source_code, \*) | Parse assignments from python source code.                                                                                                   |
| [`process_path`](_autosummary/config2py.html.md#config2py.process_path)(\*path[, ensure_dir_exists, ...])    | Process a path string, ensuring it exists, and optionally expanding user.                                                                    |
| [`ensure_seeded`](_autosummary/config2py.html.md#config2py.ensure_seeded)(target, package_name, ...[, ...])   | Copy a bundled seed file to *target* if it does not already exist.                                                                           |
| [`has_secret`](_autosummary/config2py.html.md#config2py.has_secret)(text, \*[, rules, word_start, ...])    | Whether `text` looks like it holds a credential.                                                                                             |
| [`register_extension`](_autosummary/config2py.html.md#config2py.register_extension)(ext, loader, dumper)           | Register loader/dumper for a file extension.                                                                                                 |

### Classes

| [`ConfigStore`](_autosummary/config2py.html.md#config2py.ConfigStore)([defaults, dict_type, ...])          | Persister (read, write, delete) for ini configs.                      |
|---------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------|
| [`ConfigReader`](_autosummary/config2py.html.md#config2py.ConfigReader)([defaults, dict_type, ...])         | A KvReader to read config files                                       |
| [`Configs`](_autosummary/config2py.html.md#config2py.Configs)                                          |                                                                       |
| [`AppData`](_autosummary/config2py.html.md#config2py.AppData)(app_name, \*[, package_name, ...])       | Per-user data directory facade for a Python application.              |
| [`SecretRule`](_autosummary/config2py.html.md#config2py.SecretRule)(rule, pattern[, literals, ...])       | A secret's shape: `rule` names it, `pattern` is its expression.       |
| [`SyncStore`](_autosummary/config2py.html.md#config2py.SyncStore)(loader, dumper)                        | A MutableMapping that automatically syncs changes to backing storage. |
| [`FileStore`](_autosummary/config2py.html.md#config2py.FileStore)(filepath, \*[, key_path, loader, ...]) | A SyncStore backed by a file with automatic format detection.         |
| [`JsonStore`](_autosummary/config2py.html.md#config2py.JsonStore)(filepath, \*[, key_path, indent, ...]) | A FileStore specialized for JSON files.                               |

### Exceptions

| [`Config2PyError`](_autosummary/config2py.html.md#config2py.Config2PyError)              | Base class for config2py errors.                                                                                                                                                                                                                                                           |
|------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`Config2PyWarning`](_autosummary/config2py.html.md#config2py.Config2PyWarning)            | Warnings issued by config2py (e.g. permissions it could not tighten).                                                                                                                                                                                                                      |
| [`ConfigNotFound`](_autosummary/config2py.html.md#config2py.ConfigNotFound)              | Raised when a config file is not found.                                                                                                                                                                                                                                                    |
| [`InsecureConfigFolderWarning`](_autosummary/config2py.html.md#config2py.InsecureConfigFolderWarning) | A folder used to store config values (which may be secrets) is owned by another user or writable by others, who could plant a symlink or file there to redirect or read those values (see [https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)). |
| [`MissingConfigFileWarning`](_autosummary/config2py.html.md#config2py.MissingConfigFileWarning)    | A path given as a config source is not an existing, readable file (it is missing, a folder, or unreadable), so it was read as empty (see [https://github.com/i2mint/config2py/issues/27](https://github.com/i2mint/config2py/issues/27) and /43).                                          |
| [`SymlinkFollowedWarning`](_autosummary/config2py.html.md#config2py.SymlinkFollowedWarning)      | A write went through a symlink because `follow_symlinks` was left at its default.                                                                                                                                                                                                          |

### *class* config2py.AppData(app_name, `*`, package_name=None, seed_data_dir='_seed_data', scope='user', root=None, env_override=None, native=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Per-user data directory facade for a Python application.

Binds an application name (and optional Python package name) once and
provides convenient access to:

* **resources** — editable reference data seeded from the package on
  first access (`~/.local/share/<app>/resources/`).
* **config** — user preference files, also seeded on first access
  (`~/.config/<app>/`).
* **artifact directories** — runtime-generated data organised by kind
  (`~/.local/share/<app>/artifacts/<kind>/`).

Seed files are read via `importlib.resources` from
`<package_name>._seed_data.{resources,config}/`.

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The application name used for the directory under the
    XDG root (e.g. `"my_app"` → `~/.local/share/my_app`).
  * **package_name** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – The top-level Python package that contains the
    `_seed_data` directory.  Defaults to *app_name*.
  * **seed_data_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the seed-data sub-package inside the
    Python package (default `"_seed_data"`).
  * **scope** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Where the folders go, by deployment shape (see
    [`config2py.scopes`](_autosummary/config2py.scopes.html.md#module-config2py.scopes)): `"user"` (the default, unchanged), `"system"`
    (a daemon: `/etc`, `/var/lib`, `/var/log`…), or `"project"`
    (inside `root`, as `.<app>/<kind>`).
  * **root** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`PathLike`](https://docs.python.org/3/library/os.html#os.PathLike), [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – The project folder, for `scope="project"`.
  * **env_override** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – The name of an environment variable holding an absolute path
    that, when set, puts every kind under it (`<path>/<kind>`), whatever
    the scope (a systemd unit can set it).
  * **native** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Put the per-user folders where the platform’s own conventions say
    (needs the optional `platformdirs`), instead of config2py’s XDG layout.

### Example

```pycon
>>> app = AppData("myapp", package_name="myapp")
>>> app.app_folder()
PosixPath('/Users/.../.local/share/myapp')
```

#### app_folder(`*`, folder_kind='data')

Return the app directory for *folder_kind*, creating it if needed.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### get_artifact_dir(kind)

Return (and create) an artifact sub-directory for *kind*.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### get_config(name)

Return a config file path, seeding from package data if missing.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### get_resource(name)

Return a user resource path, seeding from package data if missing.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### *exception* config2py.Config2PyError

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

Base class for config2py errors.

### *exception* config2py.Config2PyWarning

Bases: [`UserWarning`](https://docs.python.org/3/builtins/exceptions.html#UserWarning)

Warnings issued by config2py (e.g. permissions it could not tighten).

### *exception* config2py.ConfigNotFound

Bases: [`Config2PyError`](_autosummary/config2py.errors.html.md#config2py.errors.Config2PyError)

Raised when a config file is not found.

### *class* config2py.ConfigReader(defaults=None, dict_type=<class 'dict'>, allow_no_value=False, \*, delimiters=('=', ': '), comment_prefixes=('#', ';'), inline_comment_prefixes=None, strict=True, empty_lines_in_values=True, default_section='DEFAULT', interpolation=<object object>, converters=<object object>)

Bases: [`ConfigStore`](_autosummary/config2py.s_configparser.html.md#config2py.s_configparser.ConfigStore)

A KvReader to read config files

```pycon
>>> from config2py.s_configparser import ConfigReader
>>>
>>> # from a (pretend) file
>>> from io import BytesIO, StringIO
>>> file_content_bytes = b'''
... [Paths]
... home_dir: /Users
... my_dir: %(home_dir)s/lumberjack
... my_pictures: %(my_dir)s/Pictures
...
... [Escape]
... gain: 80%%  # use a %% to escape the % sign (% is the only character that needs to be escaped)'''
>>> c = ConfigReader(file_content_bytes)  # get configs from the bytes
>>> list(c)
['DEFAULT', 'Paths', 'Escape']
>>> ######## From a (pretend) file (pointer) ########
>>> # Usually, you write your configs in a file and give ConfigReader the filepath, or open file pointer...
>>> pretend_file_pointer = StringIO(file_content_bytes.decode())
>>> c = ConfigReader(pretend_file_pointer)
>>> list(c)
['DEFAULT', 'Paths', 'Escape']
>>> c['Paths']  # gives you a configparser.Section object
<Section: Paths>
>>> # A configparser.Section is a mapping. Let's see the keys
>>> list(c['Paths'])
['home_dir', 'my_dir', 'my_pictures']
```

# >>> # here’s a quick way to see both keys and values. Note how the home_dir interpolation was performed!
# >>> dict(c[‘Paths’])
# {‘home_dir’: ‘/Users’, ‘my_dir’: ‘/Users/lumberjack’, ‘my_pictures’: ‘/Users/lumberjack/Pictures’}

```pycon
>>>
>>> ######## Get configs from a dict ########
>>> config_dict = {'section1': {'key1': 'value1'},
...                'section2': {'keyA': 'valueA', 'keyB': 'valueB'},
...                'section3': {'foo': 'x', 'bar': 'y','baz': 'z'}}
>>> c = ConfigReader(config_dict)
>>>
>>> assert list(c) == ['DEFAULT', 'section1', 'section2', 'section3']
>>> assert list(c['section3']) == ['foo', 'bar', 'baz']
>>>
>>> ######## Get configs from a string ########
>>> from config2py.s_configparser import _test_config_str
>>> c = ConfigReader(_test_config_str, allow_no_value=True)
>>> list(c)
['DEFAULT', 'Simple Values', 'All Values Are Strings', 'Multiline Values', 'No Values', 'You can use comments', 'Sections Can Be Indented']
>>> list(c['Simple Values'])
['key', 'spaces in keys', 'spaces in values', 'spaces around the delimiter', 'you can also use']
```

######## A filepath that doesn’t exist ########

A filepath (a single-line `str`, an `os.PathLike`, or several of them in a list
or tuple) that is not an existing file reads as empty, as `configparser` does.
So does one that is a folder or can’t be read (permission denied).
`on_missing` says what else happens: `"warn"` (the default) issues a
`MissingConfigFileWarning`, `"raise"` raises `FileNotFoundError` (or
`IsADirectoryError` / `PermissionError`), and `"ignore"` does nothing
(see [https://github.com/i2mint/config2py/issues/27](https://github.com/i2mint/config2py/issues/27) and /43).

```pycon
>>> c = ConfigReader('no/such/file.ini', on_missing='ignore')
>>> list(c)
['DEFAULT']
>>> ConfigReader('no/such/file.ini', on_missing='raise')
Traceback (most recent call last):
  ...
FileNotFoundError: [Errno 2] No such config file: 'no/such/file.ini'
```

#### persist()

Disabled: `ConfigReader` is read-only.

* **Return type:**
  [`NoReturn`](https://docs.python.org/3/library/typing.html#typing.NoReturn)

### *class* config2py.ConfigStore(defaults=None, dict_type=<class 'dict'>, allow_no_value=False, \*, delimiters=('=', ': '), comment_prefixes=('#', ';'), inline_comment_prefixes=None, strict=True, empty_lines_in_values=True, default_section='DEFAULT', interpolation=<object object>, converters=<object object>)

Bases: `Store`

Persister (read, write, delete) for ini configs.

You can read ini formated configurations with ConfigStore (though if you want to
just read, you should use ConfigReader instead – since ConfigReader disables
write and delete operations.

See ConfigReader for more examples of how to use ConfigStore.
We’ll mainly focus on write and delete operations here.

```pycon
>>> import os
>>> from config2py.s_configparser import ConfigStore, ConfigReader
>>> import tempfile
>>> temp_dir_path = tempfile.TemporaryDirectory().name
>>> if not os.path.exists(temp_dir_path):
...     os.makedirs(temp_dir_path)
>>> ini_filepath = os.path.join(temp_dir_path, 'config_store_test.ini')
>>> if os.path.isfile(ini_filepath):
...     os.remove(ini_filepath)
>>>
>>> os.path.isfile(ini_filepath)  # File doesn't exist
False
>>>
>>> s = ConfigStore(ini_filepath)
>>> list(s)  # There's always a default (by default empty)
['DEFAULT']
>>>
>>> os.path.isfile(ini_filepath)  # But the file still doesn't exist (the DEFAULT is virtual)
False
>>>
>>> # Now let's make a config
>>> s['nothing'] = {'special': 'about', 'number': 42}
>>> list(s)
['DEFAULT', 'nothing']
>>>
>>> os.path.isfile(ini_filepath)  # But NOW the file exists (ConfigStore will automatically write to file)
True
>>> s['add'] = {'more': 'sections'}
>>> list(s)
['DEFAULT', 'nothing', 'add']
```

```pycon
>>> # and yes, that config can now be read
>>> config_reader = ConfigReader(ini_filepath)
>>> list(config_reader)
['DEFAULT', 'nothing', 'add']
>>>
>>> config_reader['nothing']
<Section: nothing>
>>>
>>> dict(config_reader['nothing'])  # note that 42 is now a string (that's the ini format for you!)
{'special': 'about', 'number': '42'}
>>> dict(config_reader['DEFAULT'])  # and DEFAULT is empty
{}
```

You can delete sections

```pycon
>>> del s['add']
```

But you’ll need to refresh your reader to see the effect.

```pycon
>>> list(config_reader)
['DEFAULT', 'nothing', 'add']
>>> config_reader = ConfigReader(ini_filepath)
>>> list(config_reader)
['DEFAULT', 'nothing']
```

You can use `update` to write several sections at the same time.
Note that existing sections will be completely overwritten.

```pycon
>>> s.update({'nothing': {'like': 'you'}, 'new_section': {'a': 'b', 'c': 'd'}})
>>> ConfigReader(ini_filepath).to_dict()
{'DEFAULT': {}, 'nothing': {'like': 'you'}, 'new_section': {'a': 'b', 'c': 'd'}}
```

**Warning: On the other hand, updating a section will not persist the updates**

Updates are automatically persisted at the top level, as shown in the example above.
This means you can change a section entirely, but partial updates of a section
will not be persisted.

You’ll see the updated section in the store.

```pycon
>>> s['nothing'].update({'something': 'else'})
>>> dict(s['nothing'])
{'like': 'you', 'something': 'else'}
```

But it’s not automatically persisted

```pycon
>>> dict(ConfigReader(ini_filepath)['nothing'])
{'like': 'you'}
```

… unless you ask for it explicitly

```pycon
>>> s.persist()
>>> dict(ConfigReader(ini_filepath)['nothing'])
{'like': 'you', 'something': 'else'}
```

# TODO: Could make section updates auto-persistent by wrapping configparser.SectionProxy

For your convenience, the ConfigStore is also a context manager, that will,
you guessed, persist stuff when (and only when) you exit it.

```pycon
>>> ConfigReader(ini_filepath).to_dict()
{'DEFAULT': {}, 'nothing': {'like': 'you', 'something': 'else'}, 'new_section': {'a': 'b', 'c': 'd'}}
>>> with ConfigStore(ini_filepath) as s:
...     del s['new_section']  # that's usually immediately persisted. This time, it'll wait to be
...     del s['nothing']['something']  # delete the something field of nothing section
...     s['nothing'].update({'like': 'that', 'ever': 'happened'})  # update 'like' config and add an 'ever' one
>>> ConfigReader(ini_filepath).to_dict()
{'DEFAULT': {}, 'nothing': {'like': 'that', 'ever': 'happened'}}
```

#### *class* BasicInterpolation

Bases: `Interpolation`

Interpolation as implemented in the classic ConfigParser.

The option values can contain format strings which refer to other values in
the same section, or values in the special default section.

For example:

> something: %(dir)s/whatever

would resolve the “%(dir)s” to the value of dir.  All reference
expansions are done late, on demand. If a user needs to use a bare % in
a configuration file, she can escape it by writing %%. Other % usage
is considered a user error and raises `InterpolationSyntaxError`.

#### *class* ExtendedInterpolation

Bases: `Interpolation`

Advanced variant of interpolation, supports the syntax used by
`zc.buildout`. Enables interpolation between sections.

#### get(k, default=None)

Needed because the Store.get didn’t catch the NoSectionError

* **Return type:**
  [`object`](https://docs.python.org/3/builtins/functions.html#object)

#### persist()

Persists the data (if not in a context manager).
Persists means to call

#### to_dict()

Return the whole config as a `{section: {key: value}}` dict.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]

### config2py.Configs

alias of [`SecureTextFiles`](_autosummary/config2py.tools.html.md#config2py.tools.SecureTextFiles)

### *class* config2py.FileStore(filepath, `*`, key_path=None, loader=None, dumper=None, mode='r', dump_kwargs=None, create_file_content=None, create_key_path_content=None, follow_symlinks=None)

Bases: [`SyncStore`](_autosummary/config2py.sync_store.html.md#config2py.sync_store.SyncStore)

A SyncStore backed by a file with automatic format detection.

Supports nested key paths for working with specific sections.

The values of an ini file (`.ini`, `.cfg`) are read as written: `[DEFAULT]`,
when it has values, is a section like any other, and `%(name)s` is not expanded, so that a write keeps
them (but not the comments, the layout, or the case of the keys). Use
`ConfigReader` or `ConfigStore` to read them with the defaults and expansions of
`configparser`, and write a literal `%` as `%%` if anything reads the file
that way. (Up to 0.1.91, they were read with the defaults and expansions, and
a write lost the originals.)

* **Parameters:**
  * **filepath** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]) – Path to file (supports ~ expansion)
  * **key_path** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Optional nested path to operate on
  * **loader** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]) – Optional custom loader (auto-detected from extension if not provided)
  * **dumper** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]) – Optional custom dumper (auto-detected from extension if not provided)
  * **mode** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – File read mode (‘r’ for text, ‘rb’ for binary)
  * **dump_kwargs** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]) – Additional kwargs for dumper
  * **create_file_content** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]) – Optional factory callable that returns initial dict content
    for missing files. If None, FileNotFoundError is raised for missing files.
  * **create_key_path_content** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – Optional factory callable that returns initial content
    for missing key_path. If None, KeyError is raised for missing key paths.
  * **follow_symlinks** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – If False, writing refuses (`OSError`) to go through a symlink
    at `filepath` (or a file with several hard links), instead of writing
    to its target (see i2mint/config2py#45). Default `None`: follows, like
    `open`, but warns when it does (`True` follows silently); the default will
    become False in a future minor release.

### Example

```pycon
>>> import tempfile
>>> import os
>>>
>>> # Basic usage with existing file
>>> with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
...     _ = f.write('{"section": {"key": "value"}}')
...     temp_file = f.name
>>>
>>> section = FileStore(temp_file, key_path='section')
>>> section['key']
'value'
>>> section['new'] = 'data'
>>> os.unlink(temp_file)
>>>
>>> # Auto-create missing file and key_path
>>> with tempfile.TemporaryDirectory() as tmpdir:
...     new_file = os.path.join(tmpdir, 'config.json')
...     store = FileStore(
...         new_file,
...         key_path='servers',
...         create_file_content=lambda: {},
...         create_key_path_content=lambda: {}
...     )
...     store['myserver'] = {'command': 'python'}
...     'myserver' in store
True
```

### *exception* config2py.InsecureConfigFolderWarning

Bases: [`Config2PyWarning`](_autosummary/config2py.errors.html.md#config2py.errors.Config2PyWarning)

A folder used to store config values (which may be secrets) is owned by another
user or writable by others, who could plant a symlink or file there to redirect or
read those values (see [https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)).

### *class* config2py.JsonStore(filepath, `*`, key_path=None, indent=2, ensure_ascii=False, follow_symlinks=None, \*\*dump_kwargs)

Bases: [`FileStore`](_autosummary/config2py.sync_store.html.md#config2py.sync_store.FileStore)

A FileStore specialized for JSON files.

Pre-configured with json.loads/dumps and sensible defaults.

* **Parameters:**
  * **filepath** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]) – Path to JSON file
  * **key_path** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Optional nested path to operate on
  * **indent** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – JSON indentation (default: 2)
  * **follow_symlinks** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – See `FileStore`.
  * **ensure_ascii** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to escape non-ASCII (default: False)
  * **follow_symlinks** – See `FileStore`.
  * **\*\*dump_kwargs** – Additional kwargs for json.dumps

### *exception* config2py.MissingConfigFileWarning

Bases: [`Config2PyWarning`](_autosummary/config2py.errors.html.md#config2py.errors.Config2PyWarning)

A path given as a config source is not an existing, readable file (it is
missing, a folder, or unreadable), so it was read as empty
(see [https://github.com/i2mint/config2py/issues/27](https://github.com/i2mint/config2py/issues/27) and /43).

### *class* config2py.SecretRule(rule, pattern, literals=(), word_start=True, wrappable=True, ignore_case=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A secret’s shape: `rule` names it, `pattern` is its expression.

Data only; the matching engine is the user’s (liaise scans message views with it,
[`has_secret()`](_autosummary/config2py.html.md#config2py.has_secret) a plain string). `literals`: strings one of which every match
contains (in case-folded text, with `ignore_case`), a cheap pre-filter; empty:
always scan. `word_start`: a match must start a word. `wrappable`: a hint for
engines that also look for the rule in text with line breaks and markup removed (a
token split by them): such a pattern must not fail after an unbounded repetition.
[`has_secret()`](_autosummary/config2py.html.md#config2py.has_secret) scans the text as given and ignores it.

#### may_match(text)

Whether `text` holds one of `literals`, or the rule has none.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### search(text)

Whether the rule matches `text`.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### *exception* config2py.SymlinkFollowedWarning

Bases: [`Config2PyWarning`](_autosummary/config2py.errors.html.md#config2py.errors.Config2PyWarning), [`FutureWarning`](https://docs.python.org/3/builtins/exceptions.html#FutureWarning)

A write went through a symlink because `follow_symlinks` was left at its
default. The default will change to refuse symlinks (`follow_symlinks=False`) in a
future minor release: pass `follow_symlinks=True` to keep following them
(see [https://github.com/i2mint/config2py/issues/54](https://github.com/i2mint/config2py/issues/54)).

### *class* config2py.SyncStore(loader, dumper)

Bases: [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)

A MutableMapping that automatically syncs changes to backing storage.

Supports deferred sync via context manager for efficient batch operations.

* **Parameters:**
  * **loader** ([`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]) – Function that returns the current data as a dict
  * **dumper** ([`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Function that persists the data dict to storage

### Example

```pycon
>>> def my_loader():
...     return {'x': 1}
>>>
>>> data_holder = []
>>> def my_dumper(data):
...     data_holder.clear()
...     data_holder.append(data.copy())
>>>
>>> store = SyncStore(my_loader, my_dumper)
>>> store['y'] = 2  # Auto-syncs
>>> data_holder[0]
{'x': 1, 'y': 2}
>>>
>>> # Batch with context manager
>>> with store:
...     store['a'] = 1
...     store['b'] = 2
...     # Not synced yet
>>> data_holder[0]  # Now synced
{'x': 1, 'y': 2, 'a': 1, 'b': 2}
```

#### flush()

Sync data to backing storage if changes exist.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.ask_user_for_input(prompt, default='', \*, mask_input=<function looks_like_secret>, masking_toggle_str=None, egress=<function identity>)

Ask the user for input, optionally masking, validating and transforming the input.

* **Parameters:**
  * **prompt** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Prompt to display to the user
  * **default** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Default value to return if the user enters nothing
  * **mask_input** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)]) – Whether to mask the user’s input: a bool, or a
    `prompt -> bool` predicate. The default, `looks_like_secret`, masks
    prompts that mention something secret-looking (`API_KEY`, `TOKEN`,
    `PASSWORD`, …) and echoes the others. When masking is decided by a
    predicate and stdin is piped (not a terminal), the response is read from
    stdin, as it was before this default existed. An explicit `True` always
    uses `getpass.getpass`, which reads the terminal even when stdin is piped.
  * **masking_toggle_str** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – String to toggle input masking. If `None`, no toggle
    is available. If not `None` (a common choice is the empty string)
    the user can enter this string to toggle input masking (so it can’t be an
    answer: a toggle string that is empty or equal to a non-empty `default`
    raises `ValueError`, since the default could not then be accepted).
  * **egress** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – Function to apply to the user’s response before returning it.
    This can be used to validate the response, for example.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  The user’s response (or the default value if the user entered nothing)

### config2py.ensure_seeded(target, package_name, seed_subpackage, filename, `*`, seed_data_dir='_seed_data')

Copy a bundled seed file to *target* if it does not already exist.

Reads the seed from `importlib.resources.files(
"{package_name}.{seed_data_dir}.{seed_subpackage}") / filename`
and writes its bytes to *target*.  If *target* already exists, this is
a no-op (user edits are preserved).

* **Parameters:**
  * **target** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]) – Destination path for the seeded file.
  * **package_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Top-level Python package that ships the seed data.
  * **seed_subpackage** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Subdirectory inside `_seed_data` (e.g. `"resources"`
    or `"config"`).
  * **filename** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the seed file.
  * **seed_data_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the seed-data directory inside *package_name*
    (default `"_seed_data"`).
* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)
* **Returns:**
  The resolved *target* as a `Path`.

### Example

```pycon
>>> from config2py import ensure_seeded
>>> # ensure_seeded("/tmp/myfile.txt", "mypkg", "resources", "myfile.txt")
```

### config2py.extract_exports(exports, `*`, on_missing='warn')

Get a dict of `{name: value}` pairs from the `name="value" pairs of unix
export lines (that is, lines of the ``export NAME="VALUE"` format

* **Parameters:**
  * **exports** – Filepath (`str` or `os.PathLike`) or string contents thereof
  * **on_missing** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – What to do when `exports` looks like a filepath (a single,
    non-blank line with no `export` in it) that is not an existing file:
    `"warn"` (the default) issues a `MissingConfigFileWarning` and returns
    `{}`, `"raise"` raises `FileNotFoundError`, `"ignore"` returns `{}`
    (see [https://github.com/i2mint/config2py/issues/27](https://github.com/i2mint/config2py/issues/27)).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
* **Returns:**
  A dict of extracted `{name: value}` pairs

```pycon
>>> extract_exports('export KEY="secret"\nexport TOKEN="arbitrary"')
{'KEY': 'secret', 'TOKEN': 'arbitrary'}
>>> extract_exports('export KEY="secret"')  # a single line of content works too
{'KEY': 'secret'}
```

A mistyped path is not silently read as empty content:

```pycon
>>> extract_exports('no/such/path/.env', on_missing='raise')
Traceback (most recent call last):
  ...
FileNotFoundError: [Errno 2] No such config file: 'no/such/path/.env'
```

## Use case:

You have access to environment variables through `os.environ`, but
if you want to extract exports from only a specific file (env vars are often
placed in different linked files), or the exports are defined in a string you hold,
then this simple parser can be useful.

### config2py.get_app_config_folder(app_name='config2py', \*, setup_callback=<function \_default_folder_setup>, ensure_exists=False, folder_kind='config')

Retrieve or create the app directory specific to the given app name and folder kind.

The folder kind determines where the app’s files are stored. Here are concise
explanations for each folder kind:

- **config**: User preferences and settings files (e.g., API keys, theme
  preferences, editor settings). Files users might edit manually or that
  define how the app behaves.
- **data**: Essential user-created content and application state (e.g.,
  databases, saved games, user documents, session files). Data that should
  be backed up and persists across updates.
- **cache**: Temporary, regeneratable files (e.g., downloaded images,
  compiled assets, web cache). Can be safely deleted to free space without
  losing user work.
- **state**: Application state and logs that persist between sessions but
  aren’t critical user data (e.g., command history, undo history, recently
  opened files, log files). Unlike cache, shouldn’t be auto-deleted.
- **runtime**: Temporary runtime files that only exist while the app runs
  (e.g., PID files, Unix sockets, lock files, named pipes). Typically
  cleared on logout/reboot.
- **TL;DR**: config = settings, data = user files, cache = disposable,
  state = logs/history, runtime = process files.

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the app for which the directory is needed.
  * **setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to initialize the directory.
    Default is \_default_folder_setup.
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to ensure the directory exists.
  * **folder_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'config'`, `'data'`, `'cache'`, `'state'`, `'runtime'`]) – Type of folder (‘config’, ‘data’, ‘cache’, ‘state’, or ‘runtime’).
    Default is ‘config’ for backward compatibility.
* **Returns:**
  Path to the app directory.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

By default, the app will be “config2py” and folder_kind will be “config”.
The exact text of the path is platform-specific (`~/.config/config2py` under
the XDG standards, `%APPDATA%\config2py` on Windows), so we assert the
properties that hold everywhere: it is an absolute path named after the app,
sitting directly inside the ‘config’ root directory.

```pycon
>>> folder = get_app_folder()
>>> os.path.isabs(folder)
True
>>> os.path.basename(folder)
'config2py'
>>> os.path.dirname(folder) == get_app_rootdir('config')
True
```

You can specify a different app name and folder kind:

```pycon
>>> get_app_folder('my_app', folder_kind='data')
'/Users/.../.local/share/my_app'
>>> get_app_folder('my_app', folder_kind='cache')
'/Users/.../.cache/my_app'
```

You can also specify a path relative to the app root directory:

```pycon
>>> get_app_folder('another/app/subfolder', folder_kind='data')
'/Users/.../.local/share/another/app/subfolder'
```

If ensure_exists is True, the directory will be created and initialized
with the setup_callback:

```pycon
>>> path = get_app_folder('my_app', ensure_exists=True)
>>> os.path.exists(path)
True
```

### config2py.get_app_data_folder(app_name='config2py', \*, setup_callback=<function \_default_folder_setup>, ensure_exists=False, folder_kind='data', legacy_fallback=None)

The app’s **data** folder (`~/.local/share/<app>` under XDG), with a read-side
fallback to where it used to live.

Before config2py 0.1.41 this function returned the app’s *config* folder
(`~/.config/<app>`), so an app that stored data through it left that data there.
Now that it returns the data folder, such data would silently vanish. So: when the
data folder is missing or empty and the config folder of the same name holds
something, **that old folder is returned instead**, with one warning per app and
process that names [`migrate_app_data_folder()`](_autosummary/config2py.html.md#config2py.migrate_app_data_folder). Nothing is created, moved or
deleted by the fallback. What config2py keeps in a config folder itself (its
`.config2py` marker and the `configs` folder) is not data and does not trigger it.
Within one process the choice is sticky: an app that was given the old folder keeps
it, even if the data folder gets files meanwhile; a later process, once the data
folder holds anything, prefers it (so migrate before that, or the app will look in
the data folder and not find what it wrote to the old one).

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The app’s name (may be a relative subpath, as for [`get_app_folder()`](_autosummary/config2py.html.md#config2py.get_app_folder)).
  * **setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Initialises the folder when `ensure_exists` creates it (never
    called on the legacy folder).
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Create (and initialise) the data folder if it is missing. Not done
    when the legacy folder is returned.
  * **folder_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'config'`, `'data'`, `'cache'`, `'state'`, `'runtime'`]) – Another kind (`"config"`, `"cache"`…) is resolved as
    [`get_app_folder()`](_autosummary/config2py.html.md#config2py.get_app_folder) does, with no fallback.
  * **legacy_fallback** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`bool`](https://docs.python.org/3/builtins/functions.html#bool), [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – `False` turns the fallback off (always the data folder);
    `True` uses the built-in rule described above; `None` (the default)
    obeys the `LEGACY_DATA_FALLBACK_ENV_VAR` environment variable, and the
    fallback is on unless that says otherwise. A callable
    `(new_folder, old_folder) -> folder or None` replaces the built-in rule:
    it returns the folder to use, or `None` to use the new one. An exception
    it raises propagates. Like `True` and `False`, an explicit callable
    overrides the environment variable. The fallback (and so the callable)
    applies to `folder_kind="data"` only.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

```pycon
>>> os.path.basename(get_app_data_folder("my_app", legacy_fallback=False))
'my_app'
```

### config2py.get_app_folder(app_name='config2py', \*, setup_callback=<function \_default_folder_setup>, ensure_exists=False, folder_kind='config')

Retrieve or create the app directory specific to the given app name and folder kind.

The folder kind determines where the app’s files are stored. Here are concise
explanations for each folder kind:

- **config**: User preferences and settings files (e.g., API keys, theme
  preferences, editor settings). Files users might edit manually or that
  define how the app behaves.
- **data**: Essential user-created content and application state (e.g.,
  databases, saved games, user documents, session files). Data that should
  be backed up and persists across updates.
- **cache**: Temporary, regeneratable files (e.g., downloaded images,
  compiled assets, web cache). Can be safely deleted to free space without
  losing user work.
- **state**: Application state and logs that persist between sessions but
  aren’t critical user data (e.g., command history, undo history, recently
  opened files, log files). Unlike cache, shouldn’t be auto-deleted.
- **runtime**: Temporary runtime files that only exist while the app runs
  (e.g., PID files, Unix sockets, lock files, named pipes). Typically
  cleared on logout/reboot.
- **TL;DR**: config = settings, data = user files, cache = disposable,
  state = logs/history, runtime = process files.

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the app for which the directory is needed.
  * **setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to initialize the directory.
    Default is \_default_folder_setup.
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to ensure the directory exists.
  * **folder_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'config'`, `'data'`, `'cache'`, `'state'`, `'runtime'`]) – Type of folder (‘config’, ‘data’, ‘cache’, ‘state’, or ‘runtime’).
    Default is ‘config’ for backward compatibility.
* **Returns:**
  Path to the app directory.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

By default, the app will be “config2py” and folder_kind will be “config”.
The exact text of the path is platform-specific (`~/.config/config2py` under
the XDG standards, `%APPDATA%\config2py` on Windows), so we assert the
properties that hold everywhere: it is an absolute path named after the app,
sitting directly inside the ‘config’ root directory.

```pycon
>>> folder = get_app_folder()
>>> os.path.isabs(folder)
True
>>> os.path.basename(folder)
'config2py'
>>> os.path.dirname(folder) == get_app_rootdir('config')
True
```

You can specify a different app name and folder kind:

```pycon
>>> get_app_folder('my_app', folder_kind='data')
'/Users/.../.local/share/my_app'
>>> get_app_folder('my_app', folder_kind='cache')
'/Users/.../.cache/my_app'
```

You can also specify a path relative to the app root directory:

```pycon
>>> get_app_folder('another/app/subfolder', folder_kind='data')
'/Users/.../.local/share/another/app/subfolder'
```

If ensure_exists is True, the directory will be created and initialized
with the setup_callback:

```pycon
>>> path = get_app_folder('my_app', ensure_exists=True)
>>> os.path.exists(path)
True
```

### config2py.get_config(key=None, sources=None, \*, default=Sentinel('no_default'), egress=None, val_is_valid=<function always_true>, config_not_found_exceptions=(<class 'KeyError'>, <class 'LookupError'>, <class 'FileNotFoundError'>, <class 'config2py.errors.ConfigNotFound'>))

Get a config value from a list of sources

A source can be a function or a `GettableContainer`.
(A `GettableContainer` is anything that can be indexed with brackets: `obj[k]`,
like `dict`, `list`, `str`, etc..).

Let’s take two sources: a `dict` and a `Callable`.

```pycon
>>> def func(k):
...     if k == 'foo':
...         return 'quux'
...     elif k == 'green':
...         return 'eggs'
...     else:
...         raise KeyError(k)
>>> dict_ = {'foo': 'bar', 'baz': 'qux'}
>>> sources = [func, dict_]
```

See that `get_config` go through the sources in the order they were listed,
and returns the first value it finds (or manages to compute) for the key:

`get_config` finds `'foo'` in the very first source (`func`):

```pycon
>>> get_config('foo', sources)
'quux'
```

But `baz` makes `func` raise an error, so it goes to the next source: `dict_`.
There, it finds `'baz'` and returns its value:

```pycon
>>> get_config('baz', sources)
'qux'
```

On the other hand, no one manages to find a config value for `'no_a_key'`, so
`get_config` raises an error:

```pycon
>>> get_config('no_a_key', sources)
Traceback (most recent call last):
...
config2py.errors.ConfigNotFound: Could not find config for key: no_a_key
```

But if you provide a default value, it will return that instead:

```pycon
>>> get_config('no_a_key', sources, default='default')
'default'
```

You can also provide a function that will be called on the value before it is
returned. This is useful if you want to do some post-processing on the value,
or if you want to make sure that the value is of a certain type:

This “search the next source if the previous one fails” behavior only applies to
errors that mean “not found”: the `config_not_found_exceptions` argument, which
defaults to `DFLT_CONFIG_NOT_FOUND_EXCEPTIONS` (`KeyError`, `LookupError`,
`FileNotFoundError`, `ConfigNotFound`). Any other error raised by a callable
source (a network blip, a bug, a missing import, rejected credentials) propagates,
rather than being hidden by a silent move to the next, possibly less trusted,
source:

```pycon
>>> def flaky(k):
...     raise RuntimeError("network blip")
>>> get_config('foo', [flaky, dict_])
Traceback (most recent call last):
...
RuntimeError: network blip
```

Pass `config_not_found_exceptions=LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS` (that is,
`(Exception,)`, the default before config2py 0.1.80) to fall through on any
error (see [https://github.com/i2mint/config2py/issues/25](https://github.com/i2mint/config2py/issues/25)):

```pycon
>>> get_config('foo', [flaky, dict_],
...            config_not_found_exceptions=LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS)
'bar'
```

Further, your sources may return a value, but not one that you consider valid:
For example, a sentinel like `None`. In this case you may want the search to
continue. This is what the `val_is_valid` argument is for. It is a function
that takes a value and returns a boolean. If it returns `False`, the search
will continue. If it returns `True`, the search will stop and the value will
be returned. The check applies to every source, functions and containers alike (if
it raises a `KeyError`, that counts as `False`; any other error propagates):

```pycon
>>> get_config('foo', [{'foo': ''}, {'foo': 'bar'}], val_is_valid=bool)
'bar'
```

Each function in `sources` is called at most once per lookup, so a source that
asks the user, or fetches over the network, does so once.

Finally, we have `egress : Callable[[KT, TT], VT]`.
This is a function that takes a key and a value, and
returns a value. It is called after the value has been found, and its return
value is the one that is returned by `get_config`. This is useful if you want
to do some post-processing on the value, or before you return the value, or if you
want to do some caching.

```pycon
>>> config_store = dict()
>>> def store_before_returning(k, v):
...    config_store[k] = v
...    return v
>>> get_config('foo', sources, egress=store_before_returning)
'quux'
>>> config_store
{'foo': 'quux'}
```

Note that a source can be a callable or a `GettableContainer` (most of the
time, a `Mapping` (e.g. `dict`)).
Here, you should be compelled to use the resources of `dol`
([https://pypi.org/project/dol/](https://pypi.org/project/dol/)) which will allow you to make `Mapping` objects
for all sorts of data sources.

For more info, see: [https://github.com/i2mint/config2py/issues/4](https://github.com/i2mint/config2py/issues/4)

### config2py.get_configs_folder_for_app(app_name='config2py', \*, configs_name='configs', app_dir_setup_callback=<function \_default_folder_setup>, config_dir_setup_callback=<function \_default_folder_setup>, ensure_exists=True)

Retrieve or create the configs directory specific to the given app name.

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the app for which the configs directory is needed.
  * **configs_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the configs directory.
  * **app_dir_setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to
    initialize the app directory. Default is \_default_folder_setup.
  * **config_dir_setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to
    initialize the configs directory. Default is \_default_folder_setup.
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to create (and set up) the directory. With
    `False`, only the path is computed: nothing is created or chmod-ed.

### config2py.get_configs_local_store(config_src='/home/runner/.config/config2py/configs', `*`, configs_name='configs', follow_symlinks=None, on_unsafe_folder='warn', kind='auto')

Get the local store of configs.

* **Parameters:**
  * **config_src** – A specification of the local config store. By default:
    If it’s a directory, it’s assumed to be a folder of text files.
    If it’s a file, it’s assumed to be an ini or cfg file.
    If it’s a string, it’s assumed to be an app name, from which to create a folder
    (a `pathlib.Path` is always a path).
  * **follow_symlinks** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Whether the store may write through a symlink at a value
    (or ini) file’s path. `False` refuses to; `True` follows silently; the default
    (`None`) follows but warns when one is, and will become `False` in a future
    minor release
    (see [https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)).
  * **on_unsafe_folder** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `"warn"` (default), `"raise"` or `"ignore"` when
    a folder store’s root (or, for an ini file, its folder; a sticky one like
    `/tmp` is fine) is owned by another user or writable by its group or by
    others (see `SecureTextFiles`).
  * **kind** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – How to read `config_src`: `"auto"` (default), `"path"` or
    `"app"`. In `"auto"` mode, a `pathlib.Path`, an absolute path, or a
    string containing `os.sep` or `os.altsep` is a path, and any other string
    is an app name, even if a directory of that name exists in the current working
    directory (so as not to change where existing callers read and write; only an
    existing `.ini`/`.cfg` file of that name is used as a file).
    `kind="path"` makes a bare name such as `"configs"` mean that directory
    (or file); `kind="app"` makes any string an app name.
    See [https://github.com/i2mint/config2py/issues/28](https://github.com/i2mint/config2py/issues/28).

The default, `DFLT_CONFIG_FOLDER`, is config2py’s own configs folder. It is
created here, on first use, rather than at import
(see [https://github.com/i2mint/config2py/issues/26](https://github.com/i2mint/config2py/issues/26)).

### config2py.has_secret(text, \*, rules=(SecretRule(rule='github-token', pattern='gh[pousr]_[A-Za-z0-9]{20, }', literals=('ghp_', 'gho_', 'ghu_', 'ghs_', 'ghr_'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='github-fine-grained-token', pattern='github_pat_\\\\w{20, }', literals=('github_pat_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='sk-api-key', pattern='sk-[\\\\w-]{20, }', literals=('sk-', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='aws-access-key', pattern='AKIA[0-9A-Z]{16}\\\\b', literals=('AKIA', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='hugging-face-token', pattern='hf_[A-Za-z0-9]{30, }', literals=('hf_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='slack-token', pattern='xox[baprs]-[A-Za-z0-9-]{10, }', literals=('xoxb-', 'xoxa-', 'xoxp-', 'xoxr-', 'xoxs-'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='private-key', pattern='-----BEGIN (?:(?:[A-Z0-9]{1, 16} ){0, 4}PRIVATE KEY|PGP PRIVATE KEY BLOCK)-----', literals=('-----BEGIN ', ), word_start=False, wrappable=False, ignore_case=False), SecretRule(rule='gitlab-token', pattern='glpat-[\\\\w-]{20}', literals=('glpat-', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='google-api-key', pattern='AIza[\\\\w-]{35}', literals=('AIza', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='npm-token', pattern='(?i:npm_[a-z0-9]{36})', literals=('npm_', ), word_start=True, wrappable=True, ignore_case=True), SecretRule(rule='pypi-token', pattern='pypi-AgEIcHlwaS5vcmc[\\\\w-]{50, 1000}', literals=('pypi-AgEIcHlwaS5vcmc', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='sendgrid-api-key', pattern='SG\\\\.[A-Za-z0-9=_.-]{66}', literals=('SG.', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='age-secret-key', pattern='AGE-SECRET-KEY-1[QPZRY9X8GF2TVDW0S3JN54KHCE6MUA7L]{58}', literals=('AGE-SECRET-KEY-1', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='telegram-bot-token', pattern='[0-9]{5, 16}: A[\\\\w-]{34}(?![\\\\w-])', literals=(':A', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='stripe-key', pattern='(?:sk|rk)_(?:test|live|prod)_[A-Za-z0-9]{10, 99}', literals=('k_test_', 'k_live_', 'k_prod_'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='shopify-token', pattern='shpat_[a-fA-F0-9]{32}', literals=('shpat_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='digitalocean-token', pattern='dop_v1_[a-f0-9]{64}', literals=('dop_v1_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='slack-webhook', pattern='(?:https?://)?hooks\\\\.slack\\\\.com/(?:services|workflows|triggers)/[A-Za-z0-9+/]{43, 56}', literals=('hooks.slack.com/', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='slack-app-token', pattern='(?i:xapp-\\\\d-[A-Z0-9]{1, 64}-\\\\d{1, 16}-[a-z0-9]{1, 128})', literals=('xapp-', ), word_start=True, wrappable=True, ignore_case=True), SecretRule(rule='doppler-token', pattern='dp\\\\.pt\\\\.[A-Za-z0-9]{43}', literals=('dp.pt.', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='linear-api-key', pattern='lin_api_[A-Za-z0-9]{40}', literals=('lin_api_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='hugging-face-org-token', pattern='api_org_[A-Za-z]{34}', literals=('api_org_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='aws-access-key-id', pattern='(?:A3T[A-Z0-9]|ASIA|ABIA|ACCA)[A-Z2-7]{16}\\\\b', literals=('A3T', 'ASIA', 'ABIA', 'ACCA'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='postman-api-key', pattern='PMAK-[A-Fa-f0-9]{24}-[A-Fa-f0-9]{34}', literals=('PMAK-', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='grafana-service-account-token', pattern='(?i:glsa_[a-z0-9]{32}_[a-f0-9]{8})', literals=('glsa_', ), word_start=True, wrappable=True, ignore_case=True), SecretRule(rule='perplexity-api-key', pattern='pplx-[A-Za-z0-9]{48}', literals=('pplx-', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='sentry-user-token', pattern='sntryu_[a-f0-9]{64}', literals=('sntryu_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='pulumi-token', pattern='pul-[a-f0-9]{40}', literals=('pul-', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='vault-token', pattern='hvs\\\\.[\\\\w-]{90, 120}', literals=('hvs.', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='1password-service-account-token', pattern='ops_eyJ[A-Za-z0-9+/]{250, }={0, 3}', literals=('ops_eyJ', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='jwt', pattern='ey[A-Za-z0-9]{17, 4096}\\\\.ey[A-Za-z0-9/\\\\\\\\_-]{17, 4096}\\\\.(?: [A-Za-z0-9/\\\\\\\\_-]{10, 4096}={0, 2})?', literals=('.ey', ), word_start=True, wrappable=False, ignore_case=False), SecretRule(rule='azure-sas', pattern='[?&]sig=[A-Za-z0-9%+/=]{40, }', literals=('sig=', ), word_start=False, wrappable=True, ignore_case=False), SecretRule(rule='azure-storage-account-key', pattern='AccountKey=[A-Za-z0-9+/=]{80, 100}', literals=('AccountKey=', ), word_start=False, wrappable=True, ignore_case=False), SecretRule(rule='azure-shared-access-key', pattern='SharedAccessKey=[A-Za-z0-9+/=]{40, 50}', literals=('SharedAccessKey=', ), word_start=False, wrappable=True, ignore_case=False), SecretRule(rule='azure-connection-sas', pattern='SharedAccessSignature=[^;\\\\s]{20, }', literals=('SharedAccessSignature=', ), word_start=False, wrappable=True, ignore_case=False)), patterns=(re.compile('(?i)(?<![a-z0-9-])(?:proxy-)?(?:authorization|cookie|set-cookie)\\\\s\*:', re.IGNORECASE), re.compile('(?i)\\\\b(?: bearer|basic)\\\\s+(? = [a-z0-9._~+/=-]{0, 512}(?-i: [A-Z0-9]))[a-z0-9._~+/ = -]{8, }', re.IGNORECASE), re.compile('(?i)(?<![a-z0-9])(?: [a-z0-9]{1, 32}[_.-]|[a-z][a-z0-9]{0, 31}(?=(?-i:[A-Z]))){0, 4}(?: pass(?:wor)?d|pass|pwd|secret|api[_-]?key|access[_-]?key|private[_-]?key|credentials?)(?:[_.-]?(?:id|key|token))?[\\\\, re.IGNORECASE), re.compile('(?i)(?<![a-z0-9])(?: [a-z0-9]{1, 32}[_.-]|[a-z][a-z0-9]{0, 31}(?=(?-i:[A-Z]))){0, 4}(?: token|session|sid|auth)(?:[_.-]?(?:id|key|token))?[\\\\"\\']?\\\\s\*[ = :]\\\\s\*[\\\\"\\']?(?=[^\\\\s\\\\"\\', ;]{0, 512}\\\\d)[^\\\\s\\\\"\\', re.IGNORECASE), re.compile('(?i)\\\\b[a-z][a-z0-9+.-]{0, 15}: //[^/\\\\s:@]{1, 64}: [^/\\\\s@]{1, 128}@', re.IGNORECASE), re.compile('-----BEGIN [A-Z ]\*PRIVATE KEY-----'), re.compile('\\\\beyJ[a-zA-Z0-9_-]{8, }\\\\.[a-zA-Z0-9_-]{8, }'), re.compile('\\\\b(?: (?:sk|pk|rk)[-_](?:live[-_]|test[-_])?[a-zA-Z0-9]{8, }|sk-[a-zA-Z0-9_-]{20, }|gh[pousr]_[a-zA-Z0-9]{20, }|github_pat_[a-zA-Z0-9_]{20, }|whsec_[a-zA-Z0-9]{16, }|glpat-[a-zA-Z0-9_-]{16, }|AIza[a-zA-Z0-), re.compile('(?<![a-zA-Z0-9_-])(?=(?:[a-zA-Z_-]\*\\\\d){4})(?![a-zA-Z0-9_]\*-[a-zA-Z0-9_]\*-[a-zA-Z0-9_]\*-)[a-zA-Z0-9_-]{32, }')))

Whether `text` looks like it holds a credential.

True when a contextual pattern (`SECRET_TEXT_PATTERNS`: headers, key=value,
URL credentials, JWTs, long opaque strings) or a distinctive-prefix rule
(`SECRET_RULES`) matches. Both are keyword-only seams.

```pycon
>>> [has_secret(t) for t in ("cursor (size=first, cursor=after)", "10000 results",
...                          "needs Cookie: sid=abc", "api_key=a1b2c3d4e5",
...                          "page via ?pageToken=", "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0",
...                          "use glpat-" + "a" * 20)]
[False, False, True, True, False, True, True]
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.is_repl()

Determines if the Python interpreter is running in REPL.

To test: If you put it in a module.py, do a print of it in the module, and do
`python module.py` it should print False.
If you do `python -i module.py`, or call it from a python console or jupyter
notebook, it should return `True`.

* **Returns:**
  True if running in a REPL, False otherwise.
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

`is_repl` returns `True` if any function in `is_repl.repl_conditions`
(a set of no-argument callables) returns `True`. By default that set checks
whether `get_ipython` is in globals, or whether `__main__` has no
`__file__` attribute. Mutate `is_repl.repl_conditions` in place (e.g.
`is_repl.repl_conditions.add(fn)`) to change the checks – rebinding the
attribute to a new set has no effect, since `is_repl` reads the original set.

### config2py.migrate_app_data_folder(app_name='config2py', `*`, dry_run=False, overwrite=False)

Copy an app’s files from its old config-kind folder to its data folder.

The one-line migration for the fallback in [`get_app_data_folder()`](_autosummary/config2py.html.md#config2py.get_app_data_folder):

```default
config2py.migrate_app_data_folder("my_app")
```

It **copies** and nothing else: the old folder is left exactly as it was (no move,
no delete), a file already in the data folder is kept unless `overwrite=True`, and
the `.config2py` markers and the `configs` folder config2py manages are not
copied. Symbolic links are skipped (neither followed nor copied). Folders created
in the data folder get the permission bits of their sources. Once the data folder
holds the files, the fallback no longer applies. Safe to run twice (a run that
stopped part way is finished by the next one).

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The app’s name.
  * **dry_run** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Report what would be copied, copy nothing, create nothing.
  * **overwrite** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Replace files that already exist in the data folder.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  The relative paths copied (or that would be, for `dry_run`), sorted.

### config2py.parse_assignments_from_py_source(source_code, \*, name_filt=None, value_filt=<function \_value_node_is_instance_of>)

Parse assignments from python source code.

```pycon
>>> source_code = '''a = 1
... b = 'hello'
... c = [1, 2, 3]
... def func():
...     d = 4
... '''
>>> dict(parse_assignments_from_py_source(source_code))
{'a': 1, 'b': 'hello', 'c': [1, 2, 3], 'd': 4}
```

### config2py.process_path(\*path, ensure_dir_exists=False, assert_exists=False, ensure_endswith_slash=False, ensure_does_not_end_with_slash=False, expanduser=True, expandvars=True, abspath=True, rootdir='')

Process a path string, ensuring it exists, and optionally expanding user.

* **Parameters:**
  * **path** ([`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – The path to process. Can be multiple components of a path.
  * **ensure_dir_exists** ([`int`](https://docs.python.org/3/builtins/functions.html#int) | [`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to ensure the path exists.
  * **assert_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to assert that the path exists.
  * **ensure_endswith_slash** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to ensure the path ends with a slash.
  * **ensure_does_not_end_with_slash** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to ensure the path does not end with a slash.
  * **expanduser** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to expand the user in the path.
  * **expandvars** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to expand environment variables in the path.
  * **abspath** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to convert the path to an absolute path.
  * **rootdir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The root directory to prepend to the path.
* **Returns:**
  The processed path.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

The result uses the running OS’s native separator, so these examples assert
OS-independently (the literal forward-slash form is what you get on POSIX):

```pycon
>>> import os
>>> process_path('a', 'b', 'c').endswith(os.path.join('a', 'b', 'c'))
True
>>> p = process_path(
...     'a', 'b', 'c', rootdir='root_dir',
...     ensure_endswith_slash=True, abspath=False, expanduser=False, expandvars=False,
... )
>>> p == os.path.join('root_dir', 'a', 'b', 'c') + os.sep
True
```

### config2py.register_extension(ext, loader, dumper)

Register loader/dumper for a file extension.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.simple_config_getter(configs_src='/home/runner/.config/config2py/configs', \*, first_look_in_env_vars=True, ask_user_if_key_not_found=None, config_store_factory=<function get_configs_local_store>)

Make a simple config getter from a “central” config source specification.

The purpose of this function is to implement a common pattern of getting configs:
One that, by default (but optionally), looks in environment variables first,
then in a central config store, created via a simple `configs_src` specification
and then, if the key is not found in this “central” store, optionally (but not by
default) asks the user for the value and stores it in the central config store.

* **Parameters:**
  * **configs_src** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A specification of the central config store. By default:
    If it’s a directory (with at least a slash), it’s assumed to be a folder of text files.
    If it’s a file, it’s assumed to be an ini or cfg file.
    If it’s a string, it’s assumed to be an app name, from which to create a folder
  * **first_look_in_env_vars** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to look in environment variables first
  * **ask_user_if_key_not_found** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to ask the user if the key is not found
    (and subsequently store the key in the central config store)
  * **config_store_factory** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – A function that takes a config source specification
    and returns the central config store

### config2py.sources_chainmap(sources, val_is_valid=<function always_true>, config_not_found_exceptions=(<class 'KeyError'>, <class 'LookupError'>, <class 'FileNotFoundError'>, <class 'config2py.errors.ConfigNotFound'>))

Create a `ChainMap` from a list of sources.

The values that `val_is_valid` rejects are not in it:

```pycon
>>> chain = sources_chainmap([{'a': ''}, {'a': 1, 'b': ''}], val_is_valid=bool)
>>> chain['a'], 'b' in chain
(1, False)
```

* **Return type:**
  [`ChainMap`](https://docs.python.org/3/library/collections.html#collections.ChainMap)

### config2py.user_gettable(save_to=None, \*, prompt_template='Enter a value for {}: ', egress=None, user_asker=<function ask_user_for_input>, val_is_valid=<function is_not_empty>, config_not_found_exceptions=(<class 'KeyError'>, <class 'LookupError'>, <class 'FileNotFoundError'>, <class 'config2py.errors.ConfigNotFound'>, <class 'EOFError'>))

Create a `GettableContainer` that asks the user for a value, optionally saving it.

* **Parameters:**
  * **save_to** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping), [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`KT`, `VT`], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Where to save the user’s response: a `MutableMapping` (or
    anything with a `__setitem__`), or a `(key, value)` saver function.
    If `None`, the user’s response is not saved. An empty response, or one
    that `val_is_valid` rejects, is never saved.
  * **prompt_template** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A template string to prompt the user with. It should
    contain a placeholder for the key, e.g. `"Enter a value for {}: "`.
  * **egress** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – A function to apply to the user’s response before returning it.
    This can be used to validate the response, for example.
  * **user_asker** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – A function that asks the user for input. It should take a
    prompt string and return the user’s response.
  * **val_is_valid** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`VT`], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)]) – A function that takes a value (the output of `egress`, if
    given) and returns a boolean. If it returns `False`, the key is treated
    as not found (a `KeyError` here, the next source or the `default` in
    `get_config`). The user is not asked again until the next lookup.
    Note that a `val_is_valid` given to `get_config` does not decide what
    is saved here: give it to both.
  * **config_not_found_exceptions** ([`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`type`](https://docs.python.org/3/builtins/functions.html#type)[[`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)], [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]) – The exceptions that mean “the user gave no
    value”: the key is then treated as not found, and `get_config` moves
    on (or returns its `default`). Defaults to
    `DFLT_USER_PROMPT_NOT_FOUND_EXCEPTIONS`: the lookup errors plus
    `EOFError`. Any other error (from `egress` validation, say)
    propagates, with its own text.

When nobody can answer the prompt, the key is “not found” too: an `EOFError`
or `OSError` raised by `user_asker` (stdin at end of file, unreadable, or
captured by pytest), or a `RuntimeError` while `sys.stdin` is `None`
(stdin closed), is re-raised as `UserInputUnavailable`, a `ConfigNotFound`.

* **Returns:**
  A `GettableContainer` that asks the user for a value, optionally saving it.

### Example

```pycon
>>> s = user_gettable()
>>> v = s['SOME_KEY']
'SOME_VAL'
```

This will trigger a prompt for the user to enter the value of `SOME_KEY`.
When they do (say they entered ‘SOME_VAL’) it will return that value.

And if you specify a save_to store (usually a persistent MutableMapping made
with the `dol` package) then it will save the value to that store for
future use.

```pycon
>>> d = dict(some='store')
>>> s = user_gettable(save_to=d)
>>> s['SOME_KEY']
'SOME_VAL'
>>> d
{'some': 'store', 'SOME_KEY': 'SOME_VAL'}
```

When saving isn’t a simple write (say you need to encrypt, or write to two
places), `save_to` can be a `(key, value)` function instead:

```pycon
>>> saved = []
>>> s = user_gettable(
...     save_to=lambda k, v: saved.append((k, v)),
...     user_asker=lambda prompt: 'SOME_VAL',
... )
>>> s['SOME_KEY']
'SOME_VAL'
>>> saved
[('SOME_KEY', 'SOME_VAL')]
```

### Modules

| [`s_configparser`](_autosummary/config2py.s_configparser.html.md#module-config2py.s_configparser)   | Data Object Layer for configparser standard lib.                 |
|---------------------------------------------------------------------------------------------------|------------------------------------------------------------------|
| [`errors`](_autosummary/config2py.errors.html.md#module-config2py.errors)                   | Error classes for config2py.                                     |
| [`tools`](_autosummary/config2py.tools.html.md#module-config2py.tools)                     | Various tools                                                    |
| [`base`](_autosummary/config2py.base.html.md#module-config2py.base)                       | Base for getting configs from various sources and formats        |
| [`util`](_autosummary/config2py.util.html.md#module-config2py.util)                       | Utility functions for config2py.                                 |
| [`secret_text`](_autosummary/config2py.secret_text.html.md#module-config2py.secret_text)         | Value-level detection of credentials in free text.               |
| [`sync_store`](_autosummary/config2py.sync_store.html.md#module-config2py.sync_store)           | Synchronized key-value stores with automatic persistence.        |
| [`codecs`](_autosummary/config2py.codecs.html.md#module-config2py.codecs)                   | Extension-based codec registries for configuration file parsing. |
| [`scopes`](_autosummary/config2py.scopes.html.md#module-config2py.scopes)                   | Where an app's folders go, by deployment shape.                  |


# _autosummary/config2py.s_configparser.html.md

# config2py.s_configparser

Data Object Layer for configparser standard lib.

### Functions

| [`persist_after_operation`](_autosummary/config2py.s_configparser.html.md#config2py.s_configparser.persist_after_operation)(method_func)      | Wrap a mutating method so it calls `self.persist()` after running.                                            |
|--------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------|
| [`postprocess_ini_section_items`](_autosummary/config2py.s_configparser.html.md#config2py.s_configparser.postprocess_ini_section_items)(items)      | Transform newline-separated string values into actual list of strings (assuming that intent)                  |
| [`preprocess_ini_section_items`](_autosummary/config2py.s_configparser.html.md#config2py.s_configparser.preprocess_ini_section_items)(items)       | Transform list values into newline-separated strings, in view of writing the value to a ini formatted section |
| [`super_and_persist`](_autosummary/config2py.s_configparser.html.md#config2py.s_configparser.super_and_persist)(super_cls, method_name) | To be able to do this:                                                                                        |

### Classes

| [`ConfigReader`](_autosummary/config2py.s_configparser.html.md#config2py.s_configparser.ConfigReader)([defaults, dict_type, ...])   | A KvReader to read config files                  |
|---------------------------------------------------------------------------------------------|--------------------------------------------------|
| [`ConfigStore`](_autosummary/config2py.s_configparser.html.md#config2py.s_configparser.ConfigStore)([defaults, dict_type, ...])    | Persister (read, write, delete) for ini configs. |

### *class* config2py.s_configparser.ConfigReader(defaults=None, dict_type=<class 'dict'>, allow_no_value=False, \*, delimiters=('=', ': '), comment_prefixes=('#', ';'), inline_comment_prefixes=None, strict=True, empty_lines_in_values=True, default_section='DEFAULT', interpolation=<object object>, converters=<object object>)

Bases: [`ConfigStore`](_autosummary/config2py.s_configparser.html.md#config2py.s_configparser.ConfigStore)

A KvReader to read config files

```pycon
>>> from config2py.s_configparser import ConfigReader
>>>
>>> # from a (pretend) file
>>> from io import BytesIO, StringIO
>>> file_content_bytes = b'''
... [Paths]
... home_dir: /Users
... my_dir: %(home_dir)s/lumberjack
... my_pictures: %(my_dir)s/Pictures
...
... [Escape]
... gain: 80%%  # use a %% to escape the % sign (% is the only character that needs to be escaped)'''
>>> c = ConfigReader(file_content_bytes)  # get configs from the bytes
>>> list(c)
['DEFAULT', 'Paths', 'Escape']
>>> ######## From a (pretend) file (pointer) ########
>>> # Usually, you write your configs in a file and give ConfigReader the filepath, or open file pointer...
>>> pretend_file_pointer = StringIO(file_content_bytes.decode())
>>> c = ConfigReader(pretend_file_pointer)
>>> list(c)
['DEFAULT', 'Paths', 'Escape']
>>> c['Paths']  # gives you a configparser.Section object
<Section: Paths>
>>> # A configparser.Section is a mapping. Let's see the keys
>>> list(c['Paths'])
['home_dir', 'my_dir', 'my_pictures']
```

# >>> # here’s a quick way to see both keys and values. Note how the home_dir interpolation was performed!
# >>> dict(c[‘Paths’])
# {‘home_dir’: ‘/Users’, ‘my_dir’: ‘/Users/lumberjack’, ‘my_pictures’: ‘/Users/lumberjack/Pictures’}

```pycon
>>>
>>> ######## Get configs from a dict ########
>>> config_dict = {'section1': {'key1': 'value1'},
...                'section2': {'keyA': 'valueA', 'keyB': 'valueB'},
...                'section3': {'foo': 'x', 'bar': 'y','baz': 'z'}}
>>> c = ConfigReader(config_dict)
>>>
>>> assert list(c) == ['DEFAULT', 'section1', 'section2', 'section3']
>>> assert list(c['section3']) == ['foo', 'bar', 'baz']
>>>
>>> ######## Get configs from a string ########
>>> from config2py.s_configparser import _test_config_str
>>> c = ConfigReader(_test_config_str, allow_no_value=True)
>>> list(c)
['DEFAULT', 'Simple Values', 'All Values Are Strings', 'Multiline Values', 'No Values', 'You can use comments', 'Sections Can Be Indented']
>>> list(c['Simple Values'])
['key', 'spaces in keys', 'spaces in values', 'spaces around the delimiter', 'you can also use']
```

######## A filepath that doesn’t exist ########

A filepath (a single-line `str`, an `os.PathLike`, or several of them in a list
or tuple) that is not an existing file reads as empty, as `configparser` does.
So does one that is a folder or can’t be read (permission denied).
`on_missing` says what else happens: `"warn"` (the default) issues a
`MissingConfigFileWarning`, `"raise"` raises `FileNotFoundError` (or
`IsADirectoryError` / `PermissionError`), and `"ignore"` does nothing
(see [https://github.com/i2mint/config2py/issues/27](https://github.com/i2mint/config2py/issues/27) and /43).

```pycon
>>> c = ConfigReader('no/such/file.ini', on_missing='ignore')
>>> list(c)
['DEFAULT']
>>> ConfigReader('no/such/file.ini', on_missing='raise')
Traceback (most recent call last):
  ...
FileNotFoundError: [Errno 2] No such config file: 'no/such/file.ini'
```

#### persist()

Disabled: `ConfigReader` is read-only.

* **Return type:**
  [`NoReturn`](https://docs.python.org/3/library/typing.html#typing.NoReturn)

### *class* config2py.s_configparser.ConfigStore(defaults=None, dict_type=<class 'dict'>, allow_no_value=False, \*, delimiters=('=', ': '), comment_prefixes=('#', ';'), inline_comment_prefixes=None, strict=True, empty_lines_in_values=True, default_section='DEFAULT', interpolation=<object object>, converters=<object object>)

Bases: `Store`

Persister (read, write, delete) for ini configs.

You can read ini formated configurations with ConfigStore (though if you want to
just read, you should use ConfigReader instead – since ConfigReader disables
write and delete operations.

See ConfigReader for more examples of how to use ConfigStore.
We’ll mainly focus on write and delete operations here.

```pycon
>>> import os
>>> from config2py.s_configparser import ConfigStore, ConfigReader
>>> import tempfile
>>> temp_dir_path = tempfile.TemporaryDirectory().name
>>> if not os.path.exists(temp_dir_path):
...     os.makedirs(temp_dir_path)
>>> ini_filepath = os.path.join(temp_dir_path, 'config_store_test.ini')
>>> if os.path.isfile(ini_filepath):
...     os.remove(ini_filepath)
>>>
>>> os.path.isfile(ini_filepath)  # File doesn't exist
False
>>>
>>> s = ConfigStore(ini_filepath)
>>> list(s)  # There's always a default (by default empty)
['DEFAULT']
>>>
>>> os.path.isfile(ini_filepath)  # But the file still doesn't exist (the DEFAULT is virtual)
False
>>>
>>> # Now let's make a config
>>> s['nothing'] = {'special': 'about', 'number': 42}
>>> list(s)
['DEFAULT', 'nothing']
>>>
>>> os.path.isfile(ini_filepath)  # But NOW the file exists (ConfigStore will automatically write to file)
True
>>> s['add'] = {'more': 'sections'}
>>> list(s)
['DEFAULT', 'nothing', 'add']
```

```pycon
>>> # and yes, that config can now be read
>>> config_reader = ConfigReader(ini_filepath)
>>> list(config_reader)
['DEFAULT', 'nothing', 'add']
>>>
>>> config_reader['nothing']
<Section: nothing>
>>>
>>> dict(config_reader['nothing'])  # note that 42 is now a string (that's the ini format for you!)
{'special': 'about', 'number': '42'}
>>> dict(config_reader['DEFAULT'])  # and DEFAULT is empty
{}
```

You can delete sections

```pycon
>>> del s['add']
```

But you’ll need to refresh your reader to see the effect.

```pycon
>>> list(config_reader)
['DEFAULT', 'nothing', 'add']
>>> config_reader = ConfigReader(ini_filepath)
>>> list(config_reader)
['DEFAULT', 'nothing']
```

You can use `update` to write several sections at the same time.
Note that existing sections will be completely overwritten.

```pycon
>>> s.update({'nothing': {'like': 'you'}, 'new_section': {'a': 'b', 'c': 'd'}})
>>> ConfigReader(ini_filepath).to_dict()
{'DEFAULT': {}, 'nothing': {'like': 'you'}, 'new_section': {'a': 'b', 'c': 'd'}}
```

**Warning: On the other hand, updating a section will not persist the updates**

Updates are automatically persisted at the top level, as shown in the example above.
This means you can change a section entirely, but partial updates of a section
will not be persisted.

You’ll see the updated section in the store.

```pycon
>>> s['nothing'].update({'something': 'else'})
>>> dict(s['nothing'])
{'like': 'you', 'something': 'else'}
```

But it’s not automatically persisted

```pycon
>>> dict(ConfigReader(ini_filepath)['nothing'])
{'like': 'you'}
```

… unless you ask for it explicitly

```pycon
>>> s.persist()
>>> dict(ConfigReader(ini_filepath)['nothing'])
{'like': 'you', 'something': 'else'}
```

# TODO: Could make section updates auto-persistent by wrapping configparser.SectionProxy

For your convenience, the ConfigStore is also a context manager, that will,
you guessed, persist stuff when (and only when) you exit it.

```pycon
>>> ConfigReader(ini_filepath).to_dict()
{'DEFAULT': {}, 'nothing': {'like': 'you', 'something': 'else'}, 'new_section': {'a': 'b', 'c': 'd'}}
>>> with ConfigStore(ini_filepath) as s:
...     del s['new_section']  # that's usually immediately persisted. This time, it'll wait to be
...     del s['nothing']['something']  # delete the something field of nothing section
...     s['nothing'].update({'like': 'that', 'ever': 'happened'})  # update 'like' config and add an 'ever' one
>>> ConfigReader(ini_filepath).to_dict()
{'DEFAULT': {}, 'nothing': {'like': 'that', 'ever': 'happened'}}
```

#### *class* BasicInterpolation

Bases: `Interpolation`

Interpolation as implemented in the classic ConfigParser.

The option values can contain format strings which refer to other values in
the same section, or values in the special default section.

For example:

> something: %(dir)s/whatever

would resolve the “%(dir)s” to the value of dir.  All reference
expansions are done late, on demand. If a user needs to use a bare % in
a configuration file, she can escape it by writing %%. Other % usage
is considered a user error and raises `InterpolationSyntaxError`.

#### *class* ExtendedInterpolation

Bases: `Interpolation`

Advanced variant of interpolation, supports the syntax used by
`zc.buildout`. Enables interpolation between sections.

#### get(k, default=None)

Needed because the Store.get didn’t catch the NoSectionError

* **Return type:**
  [`object`](https://docs.python.org/3/builtins/functions.html#object)

#### persist()

Persists the data (if not in a context manager).
Persists means to call

#### to_dict()

Return the whole config as a `{section: {key: value}}` dict.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]

### config2py.s_configparser.persist_after_operation(method_func)

Wrap a mutating method so it calls `self.persist()` after running.

Used to make `ConfigStore` methods like `__setitem__` and
`__delitem__` persist their change to the store’s target immediately –
which writes to disk only when `target_kind` is `'filepath'`; for
`'string'`, `'bytes'` and `'dict'` targets, `persist()` just returns
the serialized data without touching disk.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)

### config2py.s_configparser.postprocess_ini_section_items(items)

Transform newline-separated string values into actual list of strings (assuming that intent)

```pycon
>>> section_from_ini = {
...     'name': 'aspyre',
...     'keywords': '\n\tdocumentation\n\tpackaging\n\tpublishing'
... }
>>> section_for_python = dict(postprocess_ini_section_items(section_from_ini))
>>> section_for_python
{'name': 'aspyre', 'keywords': ['documentation', 'packaging', 'publishing']}
```

* **Return type:**
  [`Generator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Generator)

### config2py.s_configparser.preprocess_ini_section_items(items)

Transform list values into newline-separated strings, in view of writing the value to a ini formatted section

```pycon
>>> section = {
...     'name': 'aspyre',
...     'keywords': ['documentation', 'packaging', 'publishing']
... }
>>> for_ini = dict(preprocess_ini_section_items(section))
>>> print('keywords =' + for_ini['keywords'])
keywords =
    documentation
    packaging
    publishing
```

* **Return type:**
  [`Generator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Generator)

### config2py.s_configparser.super_and_persist(super_cls, method_name)

To be able to do this:

```text
__setitem__ = super_and_persist(ConfigParser, '__setitem__')
__delitem__ = super_and_persist(ConfigParser, '__delitem__')
```

in your class definition block.

I thought I needed to wrap more method this way, but as it turns out, I might not,
so I prefer open code.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)


# _autosummary/config2py.errors.html.md

# config2py.errors

Error classes for config2py.

### Functions

| [`report_missing_config_file`](_autosummary/config2py.errors.html.md#config2py.errors.report_missing_config_file)(path, \*[, ...])   | Act on a config source `path` that is not an existing, readable file.                                                                    |
|------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------|
| [`unusable_config_file_problem`](_autosummary/config2py.errors.html.md#config2py.errors.unusable_config_file_problem)(path)            | Why `path` can't be read as a config file, as `(error_class, errno, reason)`, or `None` if it is an existing, readable, non-folder path. |
| [`validate_on_missing`](_autosummary/config2py.errors.html.md#config2py.errors.validate_on_missing)(on_missing, \*[, name])   | Check that `on_missing` is one of `ON_MISSING_OPTIONS` and return it.                                                                    |

### Exceptions

| [`Config2PyError`](_autosummary/config2py.errors.html.md#config2py.errors.Config2PyError)              | Base class for config2py errors.                                                                                                                                                                                                                                                           |
|------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`Config2PyWarning`](_autosummary/config2py.errors.html.md#config2py.errors.Config2PyWarning)            | Warnings issued by config2py (e.g. permissions it could not tighten).                                                                                                                                                                                                                      |
| [`ConfigNotFound`](_autosummary/config2py.errors.html.md#config2py.errors.ConfigNotFound)              | Raised when a config file is not found.                                                                                                                                                                                                                                                    |
| [`InsecureConfigFolderWarning`](_autosummary/config2py.errors.html.md#config2py.errors.InsecureConfigFolderWarning) | A folder used to store config values (which may be secrets) is owned by another user or writable by others, who could plant a symlink or file there to redirect or read those values (see [https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)). |
| [`MissingConfigFileWarning`](_autosummary/config2py.errors.html.md#config2py.errors.MissingConfigFileWarning)    | A path given as a config source is not an existing, readable file (it is missing, a folder, or unreadable), so it was read as empty (see [https://github.com/i2mint/config2py/issues/27](https://github.com/i2mint/config2py/issues/27) and /43).                                          |
| [`SymlinkFollowedWarning`](_autosummary/config2py.errors.html.md#config2py.errors.SymlinkFollowedWarning)      | A write went through a symlink because `follow_symlinks` was left at its default.                                                                                                                                                                                                          |
| [`UserInputUnavailable`](_autosummary/config2py.errors.html.md#config2py.errors.UserInputUnavailable)        | Raised when a value would be asked of the user but nobody can answer: stdin is closed, at end of file, or unreadable (cron, CI, a subprocess, pytest's output capture).                                                                                                                    |

### *exception* config2py.errors.Config2PyError

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

Base class for config2py errors.

### *exception* config2py.errors.Config2PyWarning

Bases: [`UserWarning`](https://docs.python.org/3/builtins/exceptions.html#UserWarning)

Warnings issued by config2py (e.g. permissions it could not tighten).

### *exception* config2py.errors.ConfigNotFound

Bases: [`Config2PyError`](_autosummary/config2py.errors.html.md#config2py.errors.Config2PyError)

Raised when a config file is not found.

### *exception* config2py.errors.InsecureConfigFolderWarning

Bases: [`Config2PyWarning`](_autosummary/config2py.errors.html.md#config2py.errors.Config2PyWarning)

A folder used to store config values (which may be secrets) is owned by another
user or writable by others, who could plant a symlink or file there to redirect or
read those values (see [https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)).

### *exception* config2py.errors.MissingConfigFileWarning

Bases: [`Config2PyWarning`](_autosummary/config2py.errors.html.md#config2py.errors.Config2PyWarning)

A path given as a config source is not an existing, readable file (it is
missing, a folder, or unreadable), so it was read as empty
(see [https://github.com/i2mint/config2py/issues/27](https://github.com/i2mint/config2py/issues/27) and /43).

### *exception* config2py.errors.SymlinkFollowedWarning

Bases: [`Config2PyWarning`](_autosummary/config2py.errors.html.md#config2py.errors.Config2PyWarning), [`FutureWarning`](https://docs.python.org/3/builtins/exceptions.html#FutureWarning)

A write went through a symlink because `follow_symlinks` was left at its
default. The default will change to refuse symlinks (`follow_symlinks=False`) in a
future minor release: pass `follow_symlinks=True` to keep following them
(see [https://github.com/i2mint/config2py/issues/54](https://github.com/i2mint/config2py/issues/54)).

### *exception* config2py.errors.UserInputUnavailable

Bases: [`ConfigNotFound`](_autosummary/config2py.errors.html.md#config2py.errors.ConfigNotFound)

Raised when a value would be asked of the user but nobody can answer: stdin is
closed, at end of file, or unreadable (cron, CI, a subprocess, pytest’s output
capture). A `ConfigNotFound`, so `get_config` moves on to its next source or
returns its `default` (see [https://github.com/i2mint/config2py/issues/83](https://github.com/i2mint/config2py/issues/83)).

### config2py.errors.report_missing_config_file(path, `*`, on_missing='warn', stacklevel=2, resolved_path=None)

Act on a config source `path` that is not an existing, readable file.

The problem is told apart: missing, a directory, or unreadable (permission
denied). A path that exists, is readable and isn’t a folder (a device or a pipe) is
reported as not a regular file.

* **Parameters:**
  * **on_missing** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `"warn"` issues a `MissingConfigFileWarning`,
    `"raise"` raises `FileNotFoundError` (`IsADirectoryError` for a folder,
    `PermissionError` for an unreadable file), `"ignore"` does nothing.
  * **stacklevel** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Passed to `warnings.warn`, so the warning points at the
    caller’s code (`2` is the caller of this function).
  * **resolved_path** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`PathLike`](https://docs.python.org/3/library/os.html#os.PathLike) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – What `path` resolves to (`~` expanded, …), when that is
    what was actually looked at. `path` is what the messages show.
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.errors.unusable_config_file_problem(path)

Why `path` can’t be read as a config file, as `(error_class, errno, reason)`,
or `None` if it is an existing, readable, non-folder path.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`type`](https://docs.python.org/3/builtins/functions.html#type)[[`OSError`](https://docs.python.org/3/builtins/exceptions.html#OSError)], [`int`](https://docs.python.org/3/builtins/functions.html#int), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.errors.validate_on_missing(on_missing, `*`, name='on_missing')

Check that `on_missing` is one of `ON_MISSING_OPTIONS` and return it.

`name` is the argument the error message names (`on_unsafe_folder` uses the
same three options).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/config2py.tools.html.md

# config2py.tools

Various tools

### Functions

| [`extract_exports`](_autosummary/config2py.tools.html.md#config2py.tools.extract_exports)(exports, \*[, on_missing])   | Get a dict of `{name: value}` pairs from the `name="value" pairs of unix export lines (that is, lines of the ``export NAME="VALUE"` format        |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|
| [`get_configs_local_store`](_autosummary/config2py.tools.html.md#config2py.tools.get_configs_local_store)([config_src, ...])   | Get the local store of configs.                                                                                                                   |
| [`simple_config_getter`](_autosummary/config2py.tools.html.md#config2py.tools.simple_config_getter)([configs_src, ...])     | Make a simple config getter from a "central" config source specification.                                                                         |
| [`source_config_params`](_autosummary/config2py.tools.html.md#config2py.tools.source_config_params)(\*config_params)        | A decorator factory that sources config params, based on their names, to a config getter that will be provided when calling the wrapped function. |

### Classes

| [`Configs`](_autosummary/config2py.tools.html.md#config2py.tools.Configs)                                         |                                                                          |
|--------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------|
| [`SecureTextFiles`](_autosummary/config2py.tools.html.md#config2py.tools.SecureTextFiles)(\*args[, follow_symlinks, ...]) | A `dol.TextFiles` (one text file per key) whose value files are `0o600`. |

### config2py.tools.Configs

alias of [`SecureTextFiles`](_autosummary/config2py.tools.html.md#config2py.tools.SecureTextFiles)

### *class* config2py.tools.SecureTextFiles(\*args, follow_symlinks=None, on_unsafe_folder='warn', \*\*kwargs)

Bases: `TextFiles`

A `dol.TextFiles` (one text file per key) whose value files are `0o600`.

Config values are often secrets (API keys); plain `TextFiles` writes them with
the umask default (commonly world-readable `0o644`). Still an `isinstance`
of `TextFiles`, so it is a drop-in replacement
(see [https://github.com/i2mint/config2py/issues/33](https://github.com/i2mint/config2py/issues/33)).

Like `TextFiles`, values are UTF-8 on disk whatever the locale, and a failed
write raises `KeyError`. Unlike it, the value is encoded before the file is
opened, so an unencodable value doesn’t leave an emptied file behind
(see [https://github.com/i2mint/config2py/issues/35](https://github.com/i2mint/config2py/issues/35)).

Like `TextFiles` (and `open`), a value file that is a symlink is followed, and
its target is the file written (and tightened to `0o600`). That is deliberate:
it keeps value files symlinked from elsewhere (a dotfiles repo, say) working, and
in config2py’s own configs folder (`0o700`) only its owner can plant a link
(see [https://github.com/i2mint/config2py/issues/37](https://github.com/i2mint/config2py/issues/37)). If others can write to a
folder you pass in, they can plant a link that redirects your secrets: the store
warns about such a folder (`on_unsafe_folder`), and `follow_symlinks=False`
refuses to write through a link (see
[https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)).

`__setitem__` relies on three `dol` internals: `_id_of_key`,
`store.validate_key` and `_data_of_obj`. `dol` is unpinned, so
`test_secure_text_files_dol_contract` checks they still exist.

### config2py.tools.extract_exports(exports, `*`, on_missing='warn')

Get a dict of `{name: value}` pairs from the `name="value" pairs of unix
export lines (that is, lines of the ``export NAME="VALUE"` format

* **Parameters:**
  * **exports** – Filepath (`str` or `os.PathLike`) or string contents thereof
  * **on_missing** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – What to do when `exports` looks like a filepath (a single,
    non-blank line with no `export` in it) that is not an existing file:
    `"warn"` (the default) issues a `MissingConfigFileWarning` and returns
    `{}`, `"raise"` raises `FileNotFoundError`, `"ignore"` returns `{}`
    (see [https://github.com/i2mint/config2py/issues/27](https://github.com/i2mint/config2py/issues/27)).
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
* **Returns:**
  A dict of extracted `{name: value}` pairs

```pycon
>>> extract_exports('export KEY="secret"\nexport TOKEN="arbitrary"')
{'KEY': 'secret', 'TOKEN': 'arbitrary'}
>>> extract_exports('export KEY="secret"')  # a single line of content works too
{'KEY': 'secret'}
```

A mistyped path is not silently read as empty content:

```pycon
>>> extract_exports('no/such/path/.env', on_missing='raise')
Traceback (most recent call last):
  ...
FileNotFoundError: [Errno 2] No such config file: 'no/such/path/.env'
```

## Use case:

You have access to environment variables through `os.environ`, but
if you want to extract exports from only a specific file (env vars are often
placed in different linked files), or the exports are defined in a string you hold,
then this simple parser can be useful.

### config2py.tools.get_configs_local_store(config_src='/home/runner/.config/config2py/configs', `*`, configs_name='configs', follow_symlinks=None, on_unsafe_folder='warn', kind='auto')

Get the local store of configs.

* **Parameters:**
  * **config_src** – A specification of the local config store. By default:
    If it’s a directory, it’s assumed to be a folder of text files.
    If it’s a file, it’s assumed to be an ini or cfg file.
    If it’s a string, it’s assumed to be an app name, from which to create a folder
    (a `pathlib.Path` is always a path).
  * **follow_symlinks** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – Whether the store may write through a symlink at a value
    (or ini) file’s path. `False` refuses to; `True` follows silently; the default
    (`None`) follows but warns when one is, and will become `False` in a future
    minor release
    (see [https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)).
  * **on_unsafe_folder** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `"warn"` (default), `"raise"` or `"ignore"` when
    a folder store’s root (or, for an ini file, its folder; a sticky one like
    `/tmp` is fine) is owned by another user or writable by its group or by
    others (see `SecureTextFiles`).
  * **kind** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – How to read `config_src`: `"auto"` (default), `"path"` or
    `"app"`. In `"auto"` mode, a `pathlib.Path`, an absolute path, or a
    string containing `os.sep` or `os.altsep` is a path, and any other string
    is an app name, even if a directory of that name exists in the current working
    directory (so as not to change where existing callers read and write; only an
    existing `.ini`/`.cfg` file of that name is used as a file).
    `kind="path"` makes a bare name such as `"configs"` mean that directory
    (or file); `kind="app"` makes any string an app name.
    See [https://github.com/i2mint/config2py/issues/28](https://github.com/i2mint/config2py/issues/28).

The default, `DFLT_CONFIG_FOLDER`, is config2py’s own configs folder. It is
created here, on first use, rather than at import
(see [https://github.com/i2mint/config2py/issues/26](https://github.com/i2mint/config2py/issues/26)).

### config2py.tools.simple_config_getter(configs_src='/home/runner/.config/config2py/configs', \*, first_look_in_env_vars=True, ask_user_if_key_not_found=None, config_store_factory=<function get_configs_local_store>)

Make a simple config getter from a “central” config source specification.

The purpose of this function is to implement a common pattern of getting configs:
One that, by default (but optionally), looks in environment variables first,
then in a central config store, created via a simple `configs_src` specification
and then, if the key is not found in this “central” store, optionally (but not by
default) asks the user for the value and stores it in the central config store.

* **Parameters:**
  * **configs_src** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A specification of the central config store. By default:
    If it’s a directory (with at least a slash), it’s assumed to be a folder of text files.
    If it’s a file, it’s assumed to be an ini or cfg file.
    If it’s a string, it’s assumed to be an app name, from which to create a folder
  * **first_look_in_env_vars** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to look in environment variables first
  * **ask_user_if_key_not_found** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to ask the user if the key is not found
    (and subsequently store the key in the central config store)
  * **config_store_factory** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – A function that takes a config source specification
    and returns the central config store

### config2py.tools.source_config_params(\*config_params)

A decorator factory that sources config params, based on their names, to a config
getter that will be provided when calling the wrapped function.

* **Parameters:**
  **config_params** – The names of the config params to source
* **Returns:**
  A decorator that sources the config params to the config getter

```pycon
>>> @source_config_params('a', 'b')
... def foo(a, b, c):
...     return a, b, c
>>> config = {'a': 1, 'b': 2, 'c': 3}
>>> foo(a='a', b='b', c=3, _config_getter=config.get)
(1, 2, 3)
```

A common use case is when you need to partialize a function with configs but the
config source is not defined yet.

```pycon
>>> from functools import partial
>>> bar = partial(foo, a='a')
```

`a` is set, but you’ll be able to call `bar` with different config sources,

```pycon
>>> bar(b='b', c=3, _config_getter=config.get)
(1, 2, 3)
>>> other_config = {'a': 11, 'b': 22, 'c': 33}
>>> bar(b='b', c=3, _config_getter=other_config.get)
(11, 22, 3)
```

What if the function as kwargs? No problem, the decorator will handle it. Just
make sure to use the same names for the kwargs as the config params.

```pycon
>>> @source_config_params('a', 'b', 'd')
... def foo(a, b, c, **kwargs):
...     return a, b, c, kwargs
>>> config = {'a': 1, 'b': 2, 'c': 3, 'd': 4}
>>> foo(a='a', b='b', c=3, d='d', _config_getter=config.get)
(1, 2, 3, {'d': 4})
```

As you can see, `d` is sourced as well.


# _autosummary/config2py.base.html.md

# config2py.base

Base for getting configs from various sources and formats

### Module Attributes

| [`DFLT_CONFIG_NOT_FOUND_EXCEPTIONS`](_autosummary/config2py.base.html.md#config2py.base.DFLT_CONFIG_NOT_FOUND_EXCEPTIONS)      | the default `config_not_found_exceptions`.                                                                                                       |
|----------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------|
| [`DFLT_USER_PROMPT_NOT_FOUND_EXCEPTIONS`](_autosummary/config2py.base.html.md#config2py.base.DFLT_USER_PROMPT_NOT_FOUND_EXCEPTIONS) | the lookup errors, plus `EOFError`, which `input()` raises when there is no one to ask (stdin closed or at end of file: cron, CI, a subprocess). |
| [`LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS`](_autosummary/config2py.base.html.md#config2py.base.LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS)    | *any* exception from a callable source means "not found".                                                                                        |

### Functions

| [`ask_user_for_key`](_autosummary/config2py.base.html.md#config2py.base.ask_user_for_key)([key, prompt_template, ...])     | Ask the user for the value of `key`, optionally saving it.                         |
|----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------|
| [`get_config`](_autosummary/config2py.base.html.md#config2py.base.get_config)([key, sources, default, egress, ...])  | Get a config value from a list of sources                                          |
| [`gettable_containers`](_autosummary/config2py.base.html.md#config2py.base.gettable_containers)(sources[, val_is_valid, ...]) | Convert an iterable of sources into `GettableContainers`.                          |
| [`is_not_empty`](_autosummary/config2py.base.html.md#config2py.base.is_not_empty)(val)                                 | True unless `val` is `None` or the empty string.                                   |
| [`is_not_none_nor_empty`](_autosummary/config2py.base.html.md#config2py.base.is_not_none_nor_empty)(x)                          | True unless `x` is `None` or the empty string.                                     |
| [`sources_chainmap`](_autosummary/config2py.base.html.md#config2py.base.sources_chainmap)(sources[, val_is_valid, ...])    | Create a `ChainMap` from a list of sources.                                        |
| [`user_gettable`](_autosummary/config2py.base.html.md#config2py.base.user_gettable)([save_to, prompt_template, ...])    | Create a `GettableContainer` that asks the user for a value, optionally saving it. |

### Classes

| [`FuncBasedGettableContainer`](_autosummary/config2py.base.html.md#config2py.base.FuncBasedGettableContainer)(getter[, ...])   | A class that wraps a `Callable[[KT], VT]` function so it has a (partial) Mapping[KT, TT] interface.   |
|----------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------|
| [`GettableContainer`](_autosummary/config2py.base.html.md#config2py.base.GettableContainer)(\*args, \*\*kwargs)       | `Containers` that are "gettable"".                                                                    |

### config2py.base.DFLT_CONFIG_NOT_FOUND_EXCEPTIONS *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[type](https://docs.python.org/3/builtins/functions.html#type)[[Exception](https://docs.python.org/3/builtins/exceptions.html#Exception)], ...]* *= (<class 'KeyError'>, <class 'LookupError'>, <class 'FileNotFoundError'>, <class 'config2py.errors.ConfigNotFound'>)*

the default
`config_not_found_exceptions`. Any other error raised by a callable source (a
network blip, a bug, a missing import, rejected credentials) propagates instead of
silently falling through to the next, possibly less trusted, source (issue #25).

* **Type:**
  The exceptions that mean “this source has no value for the key”

### config2py.base.DFLT_USER_PROMPT_NOT_FOUND_EXCEPTIONS *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[type](https://docs.python.org/3/builtins/functions.html#type)[[Exception](https://docs.python.org/3/builtins/exceptions.html#Exception)], ...]* *= (<class 'KeyError'>, <class 'LookupError'>, <class 'FileNotFoundError'>, <class 'config2py.errors.ConfigNotFound'>, <class 'EOFError'>)*

the lookup
errors, plus `EOFError`, which `input()` raises when there is no one to ask
(stdin closed or at end of file: cron, CI, a subprocess). So a prompt that cannot
be answered falls through to `get_config`’s `default` instead of crashing.

* **Type:**
  What the user-prompt source (`user_gettable`) treats as “not found”

### *class* config2py.base.FuncBasedGettableContainer(getter, val_is_valid=<function always_true>, config_not_found_exceptions=(<class 'KeyError'>, <class 'LookupError'>, <class 'FileNotFoundError'>, <class 'config2py.errors.ConfigNotFound'>))

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A class that wraps a `Callable[[KT], VT]` function so it has a (partial)
Mapping[KT, TT] interface. It is “partial” in the sense that it only implements
`__getitem__`, raise a `KeyError` when a key can’t be computed.
This is the standard for `Mapping` types, which enables us to use the
`FuncBasedGettable` in a `collections.ChainMap` to catch the error and move on
to the next source.

```pycon
>>> def getter(k):
...     if k == 'foo':
...         return 'quux'
...     elif k == 'green':
...         return 'eggs'
...     else:
...         raise LookupError(f"I don't handle that: {k}")
>>> gc = FuncBasedGettableContainer(getter)
>>> gc['foo']
'quux'
>>> gc['green']
'eggs'
```

Observe below that though the `getter` function raises a `LookupError`, the
`FuncBasedGettableContainer` raises a `KeyError`, to conform to the
`Mapping` protocol.

```pycon
>>> gc['no_a_key']
Traceback (most recent call last):
...
KeyError: 'no_a_key'
```

The `KeyError` message is just the key: neither the upstream exception text nor
the rejected value is interpolated into it, since getters commonly wrap credential
checks and these errors commonly end up in logs. The upstream exception is still
available, through the standard exception chain:

```pycon
>>> try:
...     gc['no_a_key']
... except KeyError as e:
...     print(type(e.__cause__).__name__, e.__cause__, sep=': ')
LookupError: I don't handle that: no_a_key
```

Note that by default, `FuncBasedGettableContainer` only turns the “not found”
exceptions of `DFLT_CONFIG_NOT_FOUND_EXCEPTIONS` into a `KeyError`; any other
error the getter raises propagates. Pass `config_not_found_exceptions` to choose
a different set (`LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS`, i.e. `(Exception,)`,
catches everything).

Note as well that you can specify a `val_is_valid` function that will be used to
check the value returned by the `getter` function. If the value is not valid, a
`KeyError` will also be raised.
This is useful, for example, when you have a function that returns a sentinel like
`None` instead of raising an exception, but you want to treat that as a
`KeyError`.

```pycon
>>> def getter(k):
...     if k == 'foo':
...         return 'quux'
...     elif k == 'green':
...         return 'eggs'
...     else:
...         return None
>>> gc = FuncBasedGettableContainer(getter, val_is_valid=lambda x: x is not None)
>>> gc['foo']
'quux'
>>> gc['no_a_key']
Traceback (most recent call last):
...
KeyError: 'no_a_key'
```

#### val_is_valid()

Function that just returns True.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### *class* config2py.base.GettableContainer(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

`Containers` that are “gettable””.

By “gettable”, we mean that we can fetch an element from `obj` with brackets:
`obj[k]`. That is, `obj` has a `__getitem__` method.
A `Container` means that `obj` has a `__contains__` method, i.e. the
expression `k in obj` is valid.

```pycon
>>> isinstance(3, GettableContainer)  # 3 is not Gettable (can't do 3[...])
False
```

But `dict`, `list`, and `str` are GettableContainer:

```pycon
>>> isinstance([1, 2, 3], GettableContainer)
True
>>> isinstance({'foo': 'bar'}, GettableContainer)
True
>>> isinstance('foo', GettableContainer)
True
```

Note that so are their types:

```pycon
>>> all(isinstance(c, GettableContainer) for c in (list, dict, str))
True
```

But `set` is not a `GettableContainer`.

```pycon
>>> myset = {1, 2, 3}
>>> isinstance(myset, GettableContainer)
False
```

This is because a `set` is a `Container`, but it is not gettable:

```pycon
>>> 4 in myset  # set is a container
False
>>> myset[4]  # ... but not gettable
Traceback (most recent call last):
...
TypeError: 'set' object is not subscriptable
```

### config2py.base.LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[type](https://docs.python.org/3/builtins/functions.html#type)[[Exception](https://docs.python.org/3/builtins/exceptions.html#Exception)], ...]* *= (<class 'Exception'>,)*

*any* exception from a callable source means
“not found”. Pass it as `config_not_found_exceptions` to keep falling through on
every error.

* **Type:**
  The default before config2py 0.1.80

### config2py.base.ask_user_for_key(key=None, \*, prompt_template='Enter a value for {}: ', save_to=None, save_condition=<function is_not_empty>, user_asker=<function ask_user_for_input>, egress=None)

Ask the user for the value of `key`, optionally saving it.

* **Parameters:**
  * **key** – The key to ask the user for. If `None`, a “curried” version of
    `ask_user_for_key` is returned, so you can specify the key later.
  * **prompt_template** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A template string to prompt the user with. It should
    contain a placeholder for the key, e.g. `"Enter a value for {}: "`.
  * **save_to** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping), [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`KT`, `VT`], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Where to save the user’s response: a `MutableMapping` (or
    anything with a `__setitem__`), or a `(key, value)` saver function.
    If `None`, the response is not saved. See `_resolve_saver`.
  * **save_condition** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`object`](https://docs.python.org/3/builtins/functions.html#object)], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)]) – A function of the value, deciding whether to save it.
  * **user_asker** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – A function that takes a prompt string and returns the user’s
    response.
  * **egress** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – A `(key, value)` function to apply to the user’s response before
    returning (and saving) it.

The value can be saved to any `MutableMapping`:

```pycon
>>> store = {}
>>> ask_user_for_key('some_key', save_to=store, user_asker=lambda prompt: 'val')
'val'
>>> store
{'some_key': 'val'}
```

… or to a `(key, value)` function, when saving isn’t a simple write:

```pycon
>>> saved = []
>>> ask_user_for_key(
...     'some_key',
...     save_to=lambda k, v: saved.append((k, v)),
...     user_asker=lambda prompt: 'val',
... )
'val'
>>> saved
[('some_key', 'val')]
```

### config2py.base.get_config(key=None, sources=None, \*, default=Sentinel('no_default'), egress=None, val_is_valid=<function always_true>, config_not_found_exceptions=(<class 'KeyError'>, <class 'LookupError'>, <class 'FileNotFoundError'>, <class 'config2py.errors.ConfigNotFound'>))

Get a config value from a list of sources

A source can be a function or a `GettableContainer`.
(A `GettableContainer` is anything that can be indexed with brackets: `obj[k]`,
like `dict`, `list`, `str`, etc..).

Let’s take two sources: a `dict` and a `Callable`.

```pycon
>>> def func(k):
...     if k == 'foo':
...         return 'quux'
...     elif k == 'green':
...         return 'eggs'
...     else:
...         raise KeyError(k)
>>> dict_ = {'foo': 'bar', 'baz': 'qux'}
>>> sources = [func, dict_]
```

See that `get_config` go through the sources in the order they were listed,
and returns the first value it finds (or manages to compute) for the key:

`get_config` finds `'foo'` in the very first source (`func`):

```pycon
>>> get_config('foo', sources)
'quux'
```

But `baz` makes `func` raise an error, so it goes to the next source: `dict_`.
There, it finds `'baz'` and returns its value:

```pycon
>>> get_config('baz', sources)
'qux'
```

On the other hand, no one manages to find a config value for `'no_a_key'`, so
`get_config` raises an error:

```pycon
>>> get_config('no_a_key', sources)
Traceback (most recent call last):
...
config2py.errors.ConfigNotFound: Could not find config for key: no_a_key
```

But if you provide a default value, it will return that instead:

```pycon
>>> get_config('no_a_key', sources, default='default')
'default'
```

You can also provide a function that will be called on the value before it is
returned. This is useful if you want to do some post-processing on the value,
or if you want to make sure that the value is of a certain type:

This “search the next source if the previous one fails” behavior only applies to
errors that mean “not found”: the `config_not_found_exceptions` argument, which
defaults to `DFLT_CONFIG_NOT_FOUND_EXCEPTIONS` (`KeyError`, `LookupError`,
`FileNotFoundError`, `ConfigNotFound`). Any other error raised by a callable
source (a network blip, a bug, a missing import, rejected credentials) propagates,
rather than being hidden by a silent move to the next, possibly less trusted,
source:

```pycon
>>> def flaky(k):
...     raise RuntimeError("network blip")
>>> get_config('foo', [flaky, dict_])
Traceback (most recent call last):
...
RuntimeError: network blip
```

Pass `config_not_found_exceptions=LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS` (that is,
`(Exception,)`, the default before config2py 0.1.80) to fall through on any
error (see [https://github.com/i2mint/config2py/issues/25](https://github.com/i2mint/config2py/issues/25)):

```pycon
>>> get_config('foo', [flaky, dict_],
...            config_not_found_exceptions=LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS)
'bar'
```

Further, your sources may return a value, but not one that you consider valid:
For example, a sentinel like `None`. In this case you may want the search to
continue. This is what the `val_is_valid` argument is for. It is a function
that takes a value and returns a boolean. If it returns `False`, the search
will continue. If it returns `True`, the search will stop and the value will
be returned. The check applies to every source, functions and containers alike (if
it raises a `KeyError`, that counts as `False`; any other error propagates):

```pycon
>>> get_config('foo', [{'foo': ''}, {'foo': 'bar'}], val_is_valid=bool)
'bar'
```

Each function in `sources` is called at most once per lookup, so a source that
asks the user, or fetches over the network, does so once.

Finally, we have `egress : Callable[[KT, TT], VT]`.
This is a function that takes a key and a value, and
returns a value. It is called after the value has been found, and its return
value is the one that is returned by `get_config`. This is useful if you want
to do some post-processing on the value, or before you return the value, or if you
want to do some caching.

```pycon
>>> config_store = dict()
>>> def store_before_returning(k, v):
...    config_store[k] = v
...    return v
>>> get_config('foo', sources, egress=store_before_returning)
'quux'
>>> config_store
{'foo': 'quux'}
```

Note that a source can be a callable or a `GettableContainer` (most of the
time, a `Mapping` (e.g. `dict`)).
Here, you should be compelled to use the resources of `dol`
([https://pypi.org/project/dol/](https://pypi.org/project/dol/)) which will allow you to make `Mapping` objects
for all sorts of data sources.

For more info, see: [https://github.com/i2mint/config2py/issues/4](https://github.com/i2mint/config2py/issues/4)

### config2py.base.gettable_containers(sources, val_is_valid=<function always_true>, config_not_found_exceptions=(<class 'KeyError'>, <class 'LookupError'>, <class 'FileNotFoundError'>, <class 'config2py.errors.ConfigNotFound'>))

Convert an iterable of sources into `GettableContainers`.

A value that `val_is_valid` rejects is treated as missing, whether it comes from a
function or from a container (`None` means no check).

* **Return type:**
  [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`GettableContainer`](_autosummary/config2py.base.html.md#config2py.base.GettableContainer)]

### config2py.base.is_not_empty(val)

True unless `val` is `None` or the empty string.

```pycon
>>> is_not_empty(None)
False
>>> is_not_empty('')
False
>>> is_not_empty('a')
True
>>> is_not_empty(0)
True
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.base.is_not_none_nor_empty(x)

True unless `x` is `None` or the empty string.

```pycon
>>> is_not_none_nor_empty(None)
False
>>> is_not_none_nor_empty('')
False
>>> is_not_none_nor_empty('a')
True
>>> is_not_none_nor_empty(0)
True
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.base.sources_chainmap(sources, val_is_valid=<function always_true>, config_not_found_exceptions=(<class 'KeyError'>, <class 'LookupError'>, <class 'FileNotFoundError'>, <class 'config2py.errors.ConfigNotFound'>))

Create a `ChainMap` from a list of sources.

The values that `val_is_valid` rejects are not in it:

```pycon
>>> chain = sources_chainmap([{'a': ''}, {'a': 1, 'b': ''}], val_is_valid=bool)
>>> chain['a'], 'b' in chain
(1, False)
```

* **Return type:**
  [`ChainMap`](https://docs.python.org/3/library/collections.html#collections.ChainMap)

### config2py.base.user_gettable(save_to=None, \*, prompt_template='Enter a value for {}: ', egress=None, user_asker=<function ask_user_for_input>, val_is_valid=<function is_not_empty>, config_not_found_exceptions=(<class 'KeyError'>, <class 'LookupError'>, <class 'FileNotFoundError'>, <class 'config2py.errors.ConfigNotFound'>, <class 'EOFError'>))

Create a `GettableContainer` that asks the user for a value, optionally saving it.

* **Parameters:**
  * **save_to** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping), [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`KT`, `VT`], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Where to save the user’s response: a `MutableMapping` (or
    anything with a `__setitem__`), or a `(key, value)` saver function.
    If `None`, the user’s response is not saved. An empty response, or one
    that `val_is_valid` rejects, is never saved.
  * **prompt_template** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A template string to prompt the user with. It should
    contain a placeholder for the key, e.g. `"Enter a value for {}: "`.
  * **egress** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – A function to apply to the user’s response before returning it.
    This can be used to validate the response, for example.
  * **user_asker** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – A function that asks the user for input. It should take a
    prompt string and return the user’s response.
  * **val_is_valid** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`VT`], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)]) – A function that takes a value (the output of `egress`, if
    given) and returns a boolean. If it returns `False`, the key is treated
    as not found (a `KeyError` here, the next source or the `default` in
    `get_config`). The user is not asked again until the next lookup.
    Note that a `val_is_valid` given to `get_config` does not decide what
    is saved here: give it to both.
  * **config_not_found_exceptions** ([`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`type`](https://docs.python.org/3/builtins/functions.html#type)[[`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)], [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)]) – The exceptions that mean “the user gave no
    value”: the key is then treated as not found, and `get_config` moves
    on (or returns its `default`). Defaults to
    `DFLT_USER_PROMPT_NOT_FOUND_EXCEPTIONS`: the lookup errors plus
    `EOFError`. Any other error (from `egress` validation, say)
    propagates, with its own text.

When nobody can answer the prompt, the key is “not found” too: an `EOFError`
or `OSError` raised by `user_asker` (stdin at end of file, unreadable, or
captured by pytest), or a `RuntimeError` while `sys.stdin` is `None`
(stdin closed), is re-raised as `UserInputUnavailable`, a `ConfigNotFound`.

* **Returns:**
  A `GettableContainer` that asks the user for a value, optionally saving it.

### Example

```pycon
>>> s = user_gettable()
>>> v = s['SOME_KEY']
'SOME_VAL'
```

This will trigger a prompt for the user to enter the value of `SOME_KEY`.
When they do (say they entered ‘SOME_VAL’) it will return that value.

And if you specify a save_to store (usually a persistent MutableMapping made
with the `dol` package) then it will save the value to that store for
future use.

```pycon
>>> d = dict(some='store')
>>> s = user_gettable(save_to=d)
>>> s['SOME_KEY']
'SOME_VAL'
>>> d
{'some': 'store', 'SOME_KEY': 'SOME_VAL'}
```

When saving isn’t a simple write (say you need to encrypt, or write to two
places), `save_to` can be a `(key, value)` function instead:

```pycon
>>> saved = []
>>> s = user_gettable(
...     save_to=lambda k, v: saved.append((k, v)),
...     user_asker=lambda prompt: 'SOME_VAL',
... )
>>> s['SOME_KEY']
'SOME_VAL'
>>> saved
[('SOME_KEY', 'SOME_VAL')]
```


# _autosummary/config2py.util.html.md

# config2py.util

Utility functions for config2py.

### Module Attributes

| [`FolderSpec`](_autosummary/config2py.util.html.md#config2py.util.FolderSpec)(env_var, default_path, subpath)   | Declarative description of where a given folder kind lives on a platform.                                                                                                                                          |
|-----------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`LEGACY_DATA_FALLBACK_ENV_VAR`](_autosummary/config2py.util.html.md#config2py.util.LEGACY_DATA_FALLBACK_ENV_VAR)                 | Environment variable that turns the legacy-data fallback of [`get_app_data_folder()`](_autosummary/config2py.util.html.md#config2py.util.get_app_data_folder) off (`0`, `false`, `no` or `off`); the `legacy_fallback` argument overrides it. |
| [`LegacyFallback`](_autosummary/config2py.util.html.md#config2py.util.LegacyFallback)                               | a switch, or a rule `(new folder, old folder) -> the folder to use, or None for "use the new one"`.                                                                                                                |

### Functions

| [`DFLT_MASKING_INPUT`](_autosummary/config2py.util.html.md#config2py.util.DFLT_MASKING_INPUT)(text)                           | True if `text` (typically a prompt naming a config key) looks secret.                                                                                                                   |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`always_true`](_autosummary/config2py.util.html.md#config2py.util.always_true)(x)                                     | Function that just returns True.                                                                                                                                                        |
| [`app_folder_standards`](_autosummary/config2py.util.html.md#config2py.util.app_folder_standards)([os_name])                    | Return the `{folder_kind: FolderSpec}` table for the given `os.name`.                                                                                                                   |
| [`ask_user_for_input`](_autosummary/config2py.util.html.md#config2py.util.ask_user_for_input)(prompt[, default, ...])         | Ask the user for input, optionally masking, validating and transforming the input.                                                                                                      |
| [`atomic_write_bytes`](_autosummary/config2py.util.html.md#config2py.util.atomic_write_bytes)(path, data, \*[, ...])          | Write `data` to `path` (`0o600`) so a crash never leaves it empty or partial.                                                                                                           |
| [`check_folder_is_private`](_autosummary/config2py.util.html.md#config2py.util.check_folder_is_private)(dirpath, \*[, ...])        | Check `dirpath` with `unsafe_folder_reason`, and act on a problem.                                                                                                                      |
| [`create_directories`](_autosummary/config2py.util.html.md#config2py.util.create_directories)(dirpath[, max_dirs_to_make])    | Create directories up to a specified limit.                                                                                                                                             |
| [`ensure_default_configs_folder`](_autosummary/config2py.util.html.md#config2py.util.ensure_default_configs_folder)()                    | Create config2py's own configs folder if needed, and return its path.                                                                                                                   |
| [`ensure_seeded`](_autosummary/config2py.util.html.md#config2py.util.ensure_seeded)(target, package_name, ...[, ...])    | Copy a bundled seed file to *target* if it does not already exist.                                                                                                                      |
| [`extract_variable_declarations`](_autosummary/config2py.util.html.md#config2py.util.extract_variable_declarations)(string[, expand])    | Reads the contents of a config file, extracting Unix-style environment variable declarations of the form `export {NAME}={value}`, returning a dictionary of `{NAME: value, ...}` pairs. |
| [`get_app_data_folder`](_autosummary/config2py.util.html.md#config2py.util.get_app_data_folder)([app_name, ...])               | The app's **data** folder (`~/.local/share/<app>` under XDG), with a read-side fallback to where it used to live.                                                                       |
| [`get_app_folder`](_autosummary/config2py.util.html.md#config2py.util.get_app_folder)([app_name, setup_callback, ...])    | Retrieve or create the app directory specific to the given app name and folder kind.                                                                                                    |
| [`get_app_rootdir`](_autosummary/config2py.util.html.md#config2py.util.get_app_rootdir)([folder_kind, ensure_exists])      | Returns the root directory for a specific folder kind.                                                                                                                                  |
| [`get_configs_directory_for_app`](_autosummary/config2py.util.html.md#config2py.util.get_configs_directory_for_app)([app_name, ...])     | Retrieve or create the configs directory specific to the given app name.                                                                                                                |
| [`get_configs_folder_for_app`](_autosummary/config2py.util.html.md#config2py.util.get_configs_folder_for_app)([app_name, ...])        | Retrieve or create the configs directory specific to the given app name.                                                                                                                |
| [`identity`](_autosummary/config2py.util.html.md#config2py.util.identity)(x)                                        | Function that just returns its argument.                                                                                                                                                |
| [`is_default_configs_folder`](_autosummary/config2py.util.html.md#config2py.util.is_default_configs_folder)(path)                    | Whether `path` (however spelled) is config2py's own configs folder.                                                                                                                     |
| [`is_not_empty`](_autosummary/config2py.util.html.md#config2py.util.is_not_empty)(x)                                    | Function that returns True if x is not empty.                                                                                                                                           |
| [`is_repl`](_autosummary/config2py.util.html.md#config2py.util.is_repl)()                                          | Determines if the Python interpreter is running in REPL.                                                                                                                                |
| [`looks_like_path`](_autosummary/config2py.util.html.md#config2py.util.looks_like_path)(src)                               | Whether `src` is spelled as a filesystem path rather than as an app name.                                                                                                               |
| [`looks_like_secret`](_autosummary/config2py.util.html.md#config2py.util.looks_like_secret)(text)                            | True if `text` (typically a prompt naming a config key) looks secret.                                                                                                                   |
| [`migrate_app_data_folder`](_autosummary/config2py.util.html.md#config2py.util.migrate_app_data_folder)([app_name, dry_run, ...])  | Copy an app's files from its old config-kind folder to its data folder.                                                                                                                 |
| [`owner_only_opener`](_autosummary/config2py.util.html.md#config2py.util.owner_only_opener)(path, flags, \*[, ...])          | An `opener` for `open` that creates (or re-tightens) `path` as `0o600`.                                                                                                                 |
| [`parse_assignments_from_py_source`](_autosummary/config2py.util.html.md#config2py.util.parse_assignments_from_py_source)(source_code, \*)  | Parse assignments from python source code.                                                                                                                                              |
| [`resolve_follow_symlinks`](_autosummary/config2py.util.html.md#config2py.util.resolve_follow_symlinks)(follow_symlinks, path, \*) | The boolean to act on for a `follow_symlinks` argument that defaults to `None`.                                                                                                         |
| [`secure_makedirs`](_autosummary/config2py.util.html.md#config2py.util.secure_makedirs)(dirpath, \*[, exist_ok])           | `os.makedirs(dirpath, mode=0o700)`, re-tightening the mode if it already exists.                                                                                                        |
| [`secure_open`](_autosummary/config2py.util.html.md#config2py.util.secure_open)(path[, mode, follow_symlinks, ...])    | `open(path, mode, **open_kwargs)` with owner-only (`0o600`) permissions.                                                                                                                |
| [`setup_configs_folder`](_autosummary/config2py.util.html.md#config2py.util.setup_configs_folder)(configs_dir, \*[, ...])       | Create `configs_dir` (via `setup_callback`) and return it.                                                                                                                              |
| [`system_default_for_app_data_folder`](_autosummary/config2py.util.html.md#config2py.util.system_default_for_app_data_folder)([...])          | Get the system default folder for `folder_kind`.                                                                                                                                        |
| [`tighten_mode`](_autosummary/config2py.util.html.md#config2py.util.tighten_mode)(path, mode, \*[, strict])             | Set `path`'s permission bits to `mode`, only if they differ.                                                                                                                            |
| [`unsafe_folder_reason`](_autosummary/config2py.util.html.md#config2py.util.unsafe_folder_reason)(dirpath, \*[, ...])           | Why a folder isn't safe to keep secrets in, or `None` if it looks fine.                                                                                                                 |

### Classes

| [`AppData`](_autosummary/config2py.util.html.md#config2py.util.AppData)(app_name, \*[, package_name, ...])   | Per-user data directory facade for a Python application.                     |
|-----------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`EnvironmentVariables`](_autosummary/config2py.util.html.md#config2py.util.EnvironmentVariables)()                       | Class to wrap environment variables, hiding values from `repr`/`print` only. |
| [`FolderSpec`](_autosummary/config2py.util.html.md#config2py.util.FolderSpec)(env_var, default_path, subpath)   | Declarative description of where a given folder kind lives on a platform.    |

### *class* config2py.util.AppData(app_name, `*`, package_name=None, seed_data_dir='_seed_data', scope='user', root=None, env_override=None, native=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Per-user data directory facade for a Python application.

Binds an application name (and optional Python package name) once and
provides convenient access to:

* **resources** — editable reference data seeded from the package on
  first access (`~/.local/share/<app>/resources/`).
* **config** — user preference files, also seeded on first access
  (`~/.config/<app>/`).
* **artifact directories** — runtime-generated data organised by kind
  (`~/.local/share/<app>/artifacts/<kind>/`).

Seed files are read via `importlib.resources` from
`<package_name>._seed_data.{resources,config}/`.

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The application name used for the directory under the
    XDG root (e.g. `"my_app"` → `~/.local/share/my_app`).
  * **package_name** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – The top-level Python package that contains the
    `_seed_data` directory.  Defaults to *app_name*.
  * **seed_data_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the seed-data sub-package inside the
    Python package (default `"_seed_data"`).
  * **scope** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Where the folders go, by deployment shape (see
    [`config2py.scopes`](_autosummary/config2py.scopes.html.md#module-config2py.scopes)): `"user"` (the default, unchanged), `"system"`
    (a daemon: `/etc`, `/var/lib`, `/var/log`…), or `"project"`
    (inside `root`, as `.<app>/<kind>`).
  * **root** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`PathLike`](https://docs.python.org/3/library/os.html#os.PathLike), [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – The project folder, for `scope="project"`.
  * **env_override** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – The name of an environment variable holding an absolute path
    that, when set, puts every kind under it (`<path>/<kind>`), whatever
    the scope (a systemd unit can set it).
  * **native** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Put the per-user folders where the platform’s own conventions say
    (needs the optional `platformdirs`), instead of config2py’s XDG layout.

### Example

```pycon
>>> app = AppData("myapp", package_name="myapp")
>>> app.app_folder()
PosixPath('/Users/.../.local/share/myapp')
```

#### app_folder(`*`, folder_kind='data')

Return the app directory for *folder_kind*, creating it if needed.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### get_artifact_dir(kind)

Return (and create) an artifact sub-directory for *kind*.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### get_config(name)

Return a config file path, seeding from package data if missing.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### get_resource(name)

Return a user resource path, seeding from package data if missing.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### config2py.util.DFLT_MASKING_INPUT(text)

True if `text` (typically a prompt naming a config key) looks secret.

It errs on the side of masking: a false positive only means the user doesn’t see
what they type, while a false negative echoes a secret to the terminal. It is a
plain substring match on the whole prompt, so `KEYS_DIR` or `AUTHOR` also
match, as would a custom prompt template mentioning “key”. Pass an explicit
`mask_input` (or your own predicate) when that matters.

```pycon
>>> looks_like_secret("Enter a value for OPENAI_API_KEY: ")
True
>>> looks_like_secret("Enter a value for github_token: ")
True
>>> looks_like_secret("Enter a value for DATA_DIR: ")
False
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### *class* config2py.util.EnvironmentVariables

Bases: [`ChainMap`](https://docs.python.org/3/library/collections.html#collections.ChainMap)

Class to wrap environment variables, hiding values from `repr`/`print` only.

`__repr__` is overridden to avoid printing secrets to a REPL or log, but values
are still reachable through normal `Mapping` operations – `dict(envvar)`,
`envvar.items()`/`.values()`, `pickle.dumps(envvar)`, or a structured logger
that walks the mapping. Treat this as UI-level redaction, not access control (see
i2mint/config2py#16).

### *class* config2py.util.FolderSpec(env_var, default_path, subpath)

Bases: [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

Declarative description of where a given folder kind lives on a platform.

`env_var` is the platform-standard environment variable that, when set,
names the *root* folder.  `default_path` is the root to use when that
variable is absent (`~` is expanded).  `subpath` is a relative path
appended to the root; it exists because some platform standards place a
folder kind *inside* another kind’s root rather than under its own variable
(e.g. Windows cache lives at `%LOCALAPPDATA%\\Temp`).

#### default_path

Alias for field number 1

#### env_var

Alias for field number 0

#### subpath

Alias for field number 2

### config2py.util.LEGACY_DATA_FALLBACK_ENV_VAR *= 'CONFIG2PY_LEGACY_DATA_FALLBACK'*

Environment variable that turns the legacy-data fallback of [`get_app_data_folder()`](_autosummary/config2py.util.html.md#config2py.util.get_app_data_folder)
off (`0`, `false`, `no` or `off`); the `legacy_fallback` argument overrides it.

### config2py.util.LegacyFallback

a switch, or a rule
`(new folder, old folder) -> the folder to use, or None for "use the new one"`.

* **Type:**
  What `legacy_fallback` of [`get_app_data_folder()`](_autosummary/config2py.util.html.md#config2py.util.get_app_data_folder) takes

alias of [`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]

### config2py.util.always_true(x)

Function that just returns True.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.util.app_folder_standards(os_name='posix')

Return the `{folder_kind: FolderSpec}` table for the given `os.name`.

This is the *single* place where config2py branches on the operating
system: everything else consumes the returned table.  Exposing it as a
function (rather than an `if` at import time) keeps the branch testable
on any platform – callers can ask for the table of an OS they are not
running on.

* **Parameters:**
  **os_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – An `os.name` value; `"nt"` selects the Windows standards,
  anything else selects the XDG Base Directory standards.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

```pycon
>>> app_folder_standards("nt")["cache"]
FolderSpec(env_var='LOCALAPPDATA', default_path='~\\AppData\\Local', subpath='Temp')
>>> app_folder_standards("posix")["cache"]
FolderSpec(env_var='XDG_CACHE_HOME', default_path='~/.cache', subpath='')
```

### config2py.util.ask_user_for_input(prompt, default='', \*, mask_input=<function looks_like_secret>, masking_toggle_str=None, egress=<function identity>)

Ask the user for input, optionally masking, validating and transforming the input.

* **Parameters:**
  * **prompt** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Prompt to display to the user
  * **default** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Default value to return if the user enters nothing
  * **mask_input** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`bool`](https://docs.python.org/3/builtins/functions.html#bool)]) – Whether to mask the user’s input: a bool, or a
    `prompt -> bool` predicate. The default, `looks_like_secret`, masks
    prompts that mention something secret-looking (`API_KEY`, `TOKEN`,
    `PASSWORD`, …) and echoes the others. When masking is decided by a
    predicate and stdin is piped (not a terminal), the response is read from
    stdin, as it was before this default existed. An explicit `True` always
    uses `getpass.getpass`, which reads the terminal even when stdin is piped.
  * **masking_toggle_str** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – String to toggle input masking. If `None`, no toggle
    is available. If not `None` (a common choice is the empty string)
    the user can enter this string to toggle input masking (so it can’t be an
    answer: a toggle string that is empty or equal to a non-empty `default`
    raises `ValueError`, since the default could not then be accepted).
  * **egress** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – Function to apply to the user’s response before returning it.
    This can be used to validate the response, for example.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  The user’s response (or the default value if the user entered nothing)

### config2py.util.atomic_write_bytes(path, data, `*`, follow_symlinks=None, beneath=None)

Write `data` to `path` (`0o600`) so a crash never leaves it empty or partial.

The bytes go to a `0o600` temp file in the same folder (through `secure_open`,
with the same `follow_symlinks` and `beneath` guarantees), are `fsync`-ed, and
then `os.replace` d over `path`: atomic on POSIX, and on Windows within one
volume. On any failure the temp file is removed and the old content is untouched
(see [https://github.com/i2mint/config2py/issues/52](https://github.com/i2mint/config2py/issues/52)).

With `follow_symlinks=False` a symlink at `path` is refused (never replaced), as
is a file with several hard links (the rename would silently detach them). With
`follow_symlinks=True` a symlink is followed: its target is what gets replaced,
and hard links to the old file are detached (the new file is a new inode). The
symlink check is by path, so a symlink planted in the instant before the rename is
replaced rather than written through: no data leaks, but the guarantee is not
race-proof. The temp file is hidden (`.<name>.<hex>.tmp`), so key listings skip it.

```pycon
>>> import tempfile, os
>>> path = os.path.join(tempfile.mkdtemp(), "secret")
>>> atomic_write_bytes(path, b"one"); atomic_write_bytes(path, b"two")
>>> open(path, "rb").read()
b'two'
>>> os.listdir(os.path.dirname(path))
['secret']
```

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.util.check_folder_is_private(dirpath, `*`, on_unsafe='warn', stacklevel=2, check_ancestors=True, ignore_sticky=False)

Check `dirpath` with `unsafe_folder_reason`, and act on a problem.

* **Parameters:**
  * **on_unsafe** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `"warn"` (the default) issues an
    `InsecureConfigFolderWarning` (once per folder), `"raise"` raises
    `PermissionError`, `"ignore"` skips the check. Fix a folder you own with
    `chmod 700`
    (see [https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)).
  * **check_ancestors** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Also check the folders above `dirpath`.
  * **ignore_sticky** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Accept `dirpath` itself being sticky (like `/tmp`).
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.util.create_directories(dirpath, max_dirs_to_make=None)

Create directories up to a specified limit.

* **Parameters:**
  * **dirpath** ([*str*](https://docs.python.org/3/builtins/stdtypes.html#str)) – The directory path to create.
  * **max_dirs_to_make** ([*int*](https://docs.python.org/3/builtins/functions.html#int) *,* *optional*) – The maximum number of directories to
    create. If None, there’s no limit.
* **Returns:**
  True if the directory was created successfully, False otherwise.
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If max_dirs_to_make is negative.

### Examples

```pycon
>>> import tempfile, shutil
>>> temp_dir = tempfile.mkdtemp()
>>> target_dir = os.path.join(temp_dir, 'a', 'b', 'c')
>>> create_directories(target_dir, max_dirs_to_make=2)
False
>>> create_directories(target_dir, max_dirs_to_make=3)
True
>>> os.path.isdir(target_dir)
True
>>> shutil.rmtree(temp_dir)  # Cleanup
```

```pycon
>>> temp_dir = tempfile.mkdtemp()
>>> target_dir = os.path.join(temp_dir, 'a', 'b', 'c', 'd')
>>> create_directories(target_dir)
True
>>> os.path.isdir(target_dir)
True
>>> shutil.rmtree(temp_dir)  # Cleanup
```

### config2py.util.ensure_default_configs_folder()

Create config2py’s own configs folder if needed, and return its path.

The folder’s modes are re-tightened (see `setup_configs_folder`) once per
process; a folder deleted in the meantime is re-created.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### config2py.util.ensure_seeded(target, package_name, seed_subpackage, filename, `*`, seed_data_dir='_seed_data')

Copy a bundled seed file to *target* if it does not already exist.

Reads the seed from `importlib.resources.files(
"{package_name}.{seed_data_dir}.{seed_subpackage}") / filename`
and writes its bytes to *target*.  If *target* already exists, this is
a no-op (user edits are preserved).

* **Parameters:**
  * **target** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]) – Destination path for the seeded file.
  * **package_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Top-level Python package that ships the seed data.
  * **seed_subpackage** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Subdirectory inside `_seed_data` (e.g. `"resources"`
    or `"config"`).
  * **filename** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the seed file.
  * **seed_data_dir** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the seed-data directory inside *package_name*
    (default `"_seed_data"`).
* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)
* **Returns:**
  The resolved *target* as a `Path`.

### Example

```pycon
>>> from config2py import ensure_seeded
>>> # ensure_seeded("/tmp/myfile.txt", "mypkg", "resources", "myfile.txt")
```

### config2py.util.extract_variable_declarations(string, expand=None)

Reads the contents of a config file, extracting Unix-style environment variable
declarations of the form
`export {NAME}={value}`, returning a dictionary of `{NAME: value, ...}` pairs.

See issue for more info and applications:
[https://github.com/i2mint/config2py/issues/2](https://github.com/i2mint/config2py/issues/2)

* **Parameters:**
  * **string** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – String to extract variable declarations from
  * **expand** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – An optional dictionary of variable names and values to use to
    expand variables that are referenced (i.e. `$NAME` is a reference to `NAME`
    variable) in the values of config variables.
    If `True`, `expand` is replaced with an empty dictionary, which means we
    want to expand variables recursively, but we have no references to seed the
    expansion with. If `False`, `expand` is replaced with `None`, indicating
    that we don’t want to expand any variables.
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
* **Returns:**
  A dictionary of variable names and values.

```pycon
>>> config = 'export ENVIRONMENT="dev"\nexport PORT=8080\nexport DEBUG=true'
>>> extract_variable_declarations(config)
{'ENVIRONMENT': 'dev', 'PORT': '8080', 'DEBUG': 'true'}
```

```pycon
>>> config = 'export PATH="$PATH:/usr/local/bin"\nexport EDITOR="nano"'
>>> extract_variable_declarations(config)
{'PATH': '$PATH:/usr/local/bin', 'EDITOR': 'nano'}
```

The `expand` argument can be used to expand variables in the values of other.

Let’s add a reference to the `PATH` variable in the `EDITOR` variable:

```pycon
>>> config = 'export PATH="$PATH:/usr/local/bin"\nexport EDITOR="nano $PATH"'
```

If you specify a value for `PATH` in the `expand` argument, you’ll see it
reflected in the `PATH` variable (self reference) and the `EDITOR` variable.
(Note if you changed the order of `PATH` and `EDITOR` in the `config`,
you wouldn’t get the same thing though.)

```pycon
>>> extract_variable_declarations(config, expand={'PATH': '/root'})
{'PATH': '/root:/usr/local/bin', 'EDITOR': 'nano /root:/usr/local/bin'}
```

If you specify `expand={}`, the first `PATH` variable will not be expanded,
since PATH is not in the expand dictionary. But the second `PATH` variable,
referenced in the definition of `EDITOR` will be expanded, since it is in the
expand dictionary.

```pycon
>>> extract_variable_declarations(config, expand={})
{'PATH': '$PATH:/usr/local/bin', 'EDITOR': 'nano $PATH:/usr/local/bin'}
```

### config2py.util.get_app_config_folder(app_name='config2py', \*, setup_callback=<function \_default_folder_setup>, ensure_exists=False, folder_kind='config')

Retrieve or create the app directory specific to the given app name and folder kind.

The folder kind determines where the app’s files are stored. Here are concise
explanations for each folder kind:

- **config**: User preferences and settings files (e.g., API keys, theme
  preferences, editor settings). Files users might edit manually or that
  define how the app behaves.
- **data**: Essential user-created content and application state (e.g.,
  databases, saved games, user documents, session files). Data that should
  be backed up and persists across updates.
- **cache**: Temporary, regeneratable files (e.g., downloaded images,
  compiled assets, web cache). Can be safely deleted to free space without
  losing user work.
- **state**: Application state and logs that persist between sessions but
  aren’t critical user data (e.g., command history, undo history, recently
  opened files, log files). Unlike cache, shouldn’t be auto-deleted.
- **runtime**: Temporary runtime files that only exist while the app runs
  (e.g., PID files, Unix sockets, lock files, named pipes). Typically
  cleared on logout/reboot.
- **TL;DR**: config = settings, data = user files, cache = disposable,
  state = logs/history, runtime = process files.

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the app for which the directory is needed.
  * **setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to initialize the directory.
    Default is \_default_folder_setup.
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to ensure the directory exists.
  * **folder_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'config'`, `'data'`, `'cache'`, `'state'`, `'runtime'`]) – Type of folder (‘config’, ‘data’, ‘cache’, ‘state’, or ‘runtime’).
    Default is ‘config’ for backward compatibility.
* **Returns:**
  Path to the app directory.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

By default, the app will be “config2py” and folder_kind will be “config”.
The exact text of the path is platform-specific (`~/.config/config2py` under
the XDG standards, `%APPDATA%\config2py` on Windows), so we assert the
properties that hold everywhere: it is an absolute path named after the app,
sitting directly inside the ‘config’ root directory.

```pycon
>>> folder = get_app_folder()
>>> os.path.isabs(folder)
True
>>> os.path.basename(folder)
'config2py'
>>> os.path.dirname(folder) == get_app_rootdir('config')
True
```

You can specify a different app name and folder kind:

```pycon
>>> get_app_folder('my_app', folder_kind='data')
'/Users/.../.local/share/my_app'
>>> get_app_folder('my_app', folder_kind='cache')
'/Users/.../.cache/my_app'
```

You can also specify a path relative to the app root directory:

```pycon
>>> get_app_folder('another/app/subfolder', folder_kind='data')
'/Users/.../.local/share/another/app/subfolder'
```

If ensure_exists is True, the directory will be created and initialized
with the setup_callback:

```pycon
>>> path = get_app_folder('my_app', ensure_exists=True)
>>> os.path.exists(path)
True
```

### config2py.util.get_app_data_directory(app_name='config2py', \*, setup_callback=<function \_default_folder_setup>, ensure_exists=False, folder_kind='config')

Retrieve or create the app directory specific to the given app name and folder kind.

The folder kind determines where the app’s files are stored. Here are concise
explanations for each folder kind:

- **config**: User preferences and settings files (e.g., API keys, theme
  preferences, editor settings). Files users might edit manually or that
  define how the app behaves.
- **data**: Essential user-created content and application state (e.g.,
  databases, saved games, user documents, session files). Data that should
  be backed up and persists across updates.
- **cache**: Temporary, regeneratable files (e.g., downloaded images,
  compiled assets, web cache). Can be safely deleted to free space without
  losing user work.
- **state**: Application state and logs that persist between sessions but
  aren’t critical user data (e.g., command history, undo history, recently
  opened files, log files). Unlike cache, shouldn’t be auto-deleted.
- **runtime**: Temporary runtime files that only exist while the app runs
  (e.g., PID files, Unix sockets, lock files, named pipes). Typically
  cleared on logout/reboot.
- **TL;DR**: config = settings, data = user files, cache = disposable,
  state = logs/history, runtime = process files.

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the app for which the directory is needed.
  * **setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to initialize the directory.
    Default is \_default_folder_setup.
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to ensure the directory exists.
  * **folder_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'config'`, `'data'`, `'cache'`, `'state'`, `'runtime'`]) – Type of folder (‘config’, ‘data’, ‘cache’, ‘state’, or ‘runtime’).
    Default is ‘config’ for backward compatibility.
* **Returns:**
  Path to the app directory.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

By default, the app will be “config2py” and folder_kind will be “config”.
The exact text of the path is platform-specific (`~/.config/config2py` under
the XDG standards, `%APPDATA%\config2py` on Windows), so we assert the
properties that hold everywhere: it is an absolute path named after the app,
sitting directly inside the ‘config’ root directory.

```pycon
>>> folder = get_app_folder()
>>> os.path.isabs(folder)
True
>>> os.path.basename(folder)
'config2py'
>>> os.path.dirname(folder) == get_app_rootdir('config')
True
```

You can specify a different app name and folder kind:

```pycon
>>> get_app_folder('my_app', folder_kind='data')
'/Users/.../.local/share/my_app'
>>> get_app_folder('my_app', folder_kind='cache')
'/Users/.../.cache/my_app'
```

You can also specify a path relative to the app root directory:

```pycon
>>> get_app_folder('another/app/subfolder', folder_kind='data')
'/Users/.../.local/share/another/app/subfolder'
```

If ensure_exists is True, the directory will be created and initialized
with the setup_callback:

```pycon
>>> path = get_app_folder('my_app', ensure_exists=True)
>>> os.path.exists(path)
True
```

### config2py.util.get_app_data_folder(app_name='config2py', \*, setup_callback=<function \_default_folder_setup>, ensure_exists=False, folder_kind='data', legacy_fallback=None)

The app’s **data** folder (`~/.local/share/<app>` under XDG), with a read-side
fallback to where it used to live.

Before config2py 0.1.41 this function returned the app’s *config* folder
(`~/.config/<app>`), so an app that stored data through it left that data there.
Now that it returns the data folder, such data would silently vanish. So: when the
data folder is missing or empty and the config folder of the same name holds
something, **that old folder is returned instead**, with one warning per app and
process that names [`migrate_app_data_folder()`](_autosummary/config2py.util.html.md#config2py.util.migrate_app_data_folder). Nothing is created, moved or
deleted by the fallback. What config2py keeps in a config folder itself (its
`.config2py` marker and the `configs` folder) is not data and does not trigger it.
Within one process the choice is sticky: an app that was given the old folder keeps
it, even if the data folder gets files meanwhile; a later process, once the data
folder holds anything, prefers it (so migrate before that, or the app will look in
the data folder and not find what it wrote to the old one).

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The app’s name (may be a relative subpath, as for [`get_app_folder()`](_autosummary/config2py.util.html.md#config2py.util.get_app_folder)).
  * **setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Initialises the folder when `ensure_exists` creates it (never
    called on the legacy folder).
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Create (and initialise) the data folder if it is missing. Not done
    when the legacy folder is returned.
  * **folder_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'config'`, `'data'`, `'cache'`, `'state'`, `'runtime'`]) – Another kind (`"config"`, `"cache"`…) is resolved as
    [`get_app_folder()`](_autosummary/config2py.util.html.md#config2py.util.get_app_folder) does, with no fallback.
  * **legacy_fallback** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`bool`](https://docs.python.org/3/builtins/functions.html#bool), [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – `False` turns the fallback off (always the data folder);
    `True` uses the built-in rule described above; `None` (the default)
    obeys the [`LEGACY_DATA_FALLBACK_ENV_VAR`](_autosummary/config2py.util.html.md#config2py.util.LEGACY_DATA_FALLBACK_ENV_VAR) environment variable, and the
    fallback is on unless that says otherwise. A callable
    `(new_folder, old_folder) -> folder or None` replaces the built-in rule:
    it returns the folder to use, or `None` to use the new one. An exception
    it raises propagates. Like `True` and `False`, an explicit callable
    overrides the environment variable. The fallback (and so the callable)
    applies to `folder_kind="data"` only.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

```pycon
>>> os.path.basename(get_app_data_folder("my_app", legacy_fallback=False))
'my_app'
```

### config2py.util.get_app_folder(app_name='config2py', \*, setup_callback=<function \_default_folder_setup>, ensure_exists=False, folder_kind='config')

Retrieve or create the app directory specific to the given app name and folder kind.

The folder kind determines where the app’s files are stored. Here are concise
explanations for each folder kind:

- **config**: User preferences and settings files (e.g., API keys, theme
  preferences, editor settings). Files users might edit manually or that
  define how the app behaves.
- **data**: Essential user-created content and application state (e.g.,
  databases, saved games, user documents, session files). Data that should
  be backed up and persists across updates.
- **cache**: Temporary, regeneratable files (e.g., downloaded images,
  compiled assets, web cache). Can be safely deleted to free space without
  losing user work.
- **state**: Application state and logs that persist between sessions but
  aren’t critical user data (e.g., command history, undo history, recently
  opened files, log files). Unlike cache, shouldn’t be auto-deleted.
- **runtime**: Temporary runtime files that only exist while the app runs
  (e.g., PID files, Unix sockets, lock files, named pipes). Typically
  cleared on logout/reboot.
- **TL;DR**: config = settings, data = user files, cache = disposable,
  state = logs/history, runtime = process files.

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the app for which the directory is needed.
  * **setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to initialize the directory.
    Default is \_default_folder_setup.
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to ensure the directory exists.
  * **folder_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'config'`, `'data'`, `'cache'`, `'state'`, `'runtime'`]) – Type of folder (‘config’, ‘data’, ‘cache’, ‘state’, or ‘runtime’).
    Default is ‘config’ for backward compatibility.
* **Returns:**
  Path to the app directory.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

By default, the app will be “config2py” and folder_kind will be “config”.
The exact text of the path is platform-specific (`~/.config/config2py` under
the XDG standards, `%APPDATA%\config2py` on Windows), so we assert the
properties that hold everywhere: it is an absolute path named after the app,
sitting directly inside the ‘config’ root directory.

```pycon
>>> folder = get_app_folder()
>>> os.path.isabs(folder)
True
>>> os.path.basename(folder)
'config2py'
>>> os.path.dirname(folder) == get_app_rootdir('config')
True
```

You can specify a different app name and folder kind:

```pycon
>>> get_app_folder('my_app', folder_kind='data')
'/Users/.../.local/share/my_app'
>>> get_app_folder('my_app', folder_kind='cache')
'/Users/.../.cache/my_app'
```

You can also specify a path relative to the app root directory:

```pycon
>>> get_app_folder('another/app/subfolder', folder_kind='data')
'/Users/.../.local/share/another/app/subfolder'
```

If ensure_exists is True, the directory will be created and initialized
with the setup_callback:

```pycon
>>> path = get_app_folder('my_app', ensure_exists=True)
>>> os.path.exists(path)
True
```

### config2py.util.get_app_rootdir(folder_kind='config', `*`, ensure_exists=True)

Returns the root directory for a specific folder kind.

The folder kind determines which standard directory is returned:

- ‘config’: Configuration files (XDG_CONFIG_HOME, default ~/.config)
- ‘data’: Application data (XDG_DATA_HOME, default ~/.local/share)
- ‘cache’: Temporary/cache files (XDG_CACHE_HOME, default ~/.cache)
- ‘state’: State data/logs (XDG_STATE_HOME, default ~/.local/state)
- ‘runtime’: Runtime files (XDG_RUNTIME_DIR, default /tmp)

On Windows:

- ‘config’: %APPDATA%
- ‘data’: %LOCALAPPDATA%
- ‘cache’: %LOCALAPPDATA%Temp
- ‘state’: %LOCALAPPDATA%
- ‘runtime’: %TEMP%

* **Parameters:**
  * **folder_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'config'`, `'data'`, `'cache'`, `'state'`, `'runtime'`]) – The kind of folder to get. One of ‘config’, ‘data’, ‘cache’, ‘state’, ‘runtime’.
    Defaults to ‘config’.
    Here are concise explanations for each folder kind:
    **config**: User preferences and settings files (e.g., API keys, theme preferences, editor settings). Files users might edit manually or that define how the app behaves.
    **data**: Essential user-created content and application state (e.g., databases, saved games, user documents, session files). Data that should be backed up and persists across updates.
    **cache**: Temporary, regeneratable files (e.g., downloaded images, compiled assets, web cache). Can be safely deleted to free space without losing user work.
    **state**: Application state and logs that persist between sessions but aren’t critical user data (e.g., command history, undo history, recently opened files, log files). Unlike cache, shouldn’t be auto-deleted.
    **runtime**: Temporary runtime files that only exist while the app runs (e.g., PID files, Unix sockets, lock files, named pipes). Typically cleared on logout/reboot.
    **TL;DR**: config = settings, data = user files, cache = disposable, state = logs/history, runtime = process files.
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to create the directory if it doesn’t exist
* **Returns:**
  The full path of the app root folder for the specified kind.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### NOTE
The default root folder follows XDG Base Directory standards on Unix/Linux/macOS.
You can override this by setting environment variables:

- CONFIG2PY_CONFIG_DIR, CONFIG2PY_DATA_DIR, CONFIG2PY_CACHE_DIR, etc.
  (highest priority, overrides everything, and works on **every** platform –
  see `config2py_env_var` for the full list of names)
- The platform’s own standard variable: XDG_CONFIG_HOME, XDG_DATA_HOME,
  XDG_CACHE_HOME, etc. on Unix/Linux/macOS; APPDATA / LOCALAPPDATA / TEMP on
  Windows. The XDG variables are a POSIX standard and are **not** consulted on
  Windows – use the CONFIG2PY_\* variables above for platform-neutral overrides.
- If neither is set, uses platform defaults

### Examples

```pycon
>>> get_app_rootdir('config')
'/Users/.../.config'
>>> get_app_rootdir('data')
'/Users/.../.local/share'
>>> get_app_rootdir('cache')
'/Users/.../.cache'
```

### config2py.util.get_configs_directory_for_app(app_name='config2py', \*, configs_name='configs', app_dir_setup_callback=<function \_default_folder_setup>, config_dir_setup_callback=<function \_default_folder_setup>, ensure_exists=True)

Retrieve or create the configs directory specific to the given app name.

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the app for which the configs directory is needed.
  * **configs_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the configs directory.
  * **app_dir_setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to
    initialize the app directory. Default is \_default_folder_setup.
  * **config_dir_setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to
    initialize the configs directory. Default is \_default_folder_setup.
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to create (and set up) the directory. With
    `False`, only the path is computed: nothing is created or chmod-ed.

### config2py.util.get_configs_folder_for_app(app_name='config2py', \*, configs_name='configs', app_dir_setup_callback=<function \_default_folder_setup>, config_dir_setup_callback=<function \_default_folder_setup>, ensure_exists=True)

Retrieve or create the configs directory specific to the given app name.

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the app for which the configs directory is needed.
  * **configs_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the configs directory.
  * **app_dir_setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to
    initialize the app directory. Default is \_default_folder_setup.
  * **config_dir_setup_callback** ([`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – A callback function to
    initialize the configs directory. Default is \_default_folder_setup.
  * **ensure_exists** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to create (and set up) the directory. With
    `False`, only the path is computed: nothing is created or chmod-ed.

### config2py.util.identity(x)

Function that just returns its argument.

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

### config2py.util.is_default_configs_folder(path)

Whether `path` (however spelled) is config2py’s own configs folder.

A string without a path separator (that doesn’t start with `~`) is an app name,
not a path (see [https://github.com/i2mint/config2py/issues/28](https://github.com/i2mint/config2py/issues/28)), so it is never
the default folder, whatever the current directory.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.util.is_not_empty(x)

Function that returns True if x is not empty.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.util.is_repl()

Determines if the Python interpreter is running in REPL.

To test: If you put it in a module.py, do a print of it in the module, and do
`python module.py` it should print False.
If you do `python -i module.py`, or call it from a python console or jupyter
notebook, it should return `True`.

* **Returns:**
  True if running in a REPL, False otherwise.
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

`is_repl` returns `True` if any function in `is_repl.repl_conditions`
(a set of no-argument callables) returns `True`. By default that set checks
whether `get_ipython` is in globals, or whether `__main__` has no
`__file__` attribute. Mutate `is_repl.repl_conditions` in place (e.g.
`is_repl.repl_conditions.add(fn)`) to change the checks – rebinding the
attribute to a new set has no effect, since `is_repl` reads the original set.

### config2py.util.looks_like_path(src)

Whether `src` is spelled as a filesystem path rather than as an app name.

A `pathlib.Path` (or any `os.PathLike`), an absolute path, or a string
containing `os.sep` or `os.altsep` (so `"C:/work/configs"` on Windows) is a
path. A bare name such as `"configs"` is not, whether or not a directory of that
name exists (see [https://github.com/i2mint/config2py/issues/28](https://github.com/i2mint/config2py/issues/28)).

```pycon
>>> looks_like_path("my_app")
False
>>> looks_like_path("configs/")
True
>>> from pathlib import Path
>>> looks_like_path(Path("configs"))
True
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.util.looks_like_secret(text)

True if `text` (typically a prompt naming a config key) looks secret.

It errs on the side of masking: a false positive only means the user doesn’t see
what they type, while a false negative echoes a secret to the terminal. It is a
plain substring match on the whole prompt, so `KEYS_DIR` or `AUTHOR` also
match, as would a custom prompt template mentioning “key”. Pass an explicit
`mask_input` (or your own predicate) when that matters.

```pycon
>>> looks_like_secret("Enter a value for OPENAI_API_KEY: ")
True
>>> looks_like_secret("Enter a value for github_token: ")
True
>>> looks_like_secret("Enter a value for DATA_DIR: ")
False
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.util.migrate_app_data_folder(app_name='config2py', `*`, dry_run=False, overwrite=False)

Copy an app’s files from its old config-kind folder to its data folder.

The one-line migration for the fallback in [`get_app_data_folder()`](_autosummary/config2py.util.html.md#config2py.util.get_app_data_folder):

```default
config2py.migrate_app_data_folder("my_app")
```

It **copies** and nothing else: the old folder is left exactly as it was (no move,
no delete), a file already in the data folder is kept unless `overwrite=True`, and
the `.config2py` markers and the `configs` folder config2py manages are not
copied. Symbolic links are skipped (neither followed nor copied). Folders created
in the data folder get the permission bits of their sources. Once the data folder
holds the files, the fallback no longer applies. Safe to run twice (a run that
stopped part way is finished by the next one).

* **Parameters:**
  * **app_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The app’s name.
  * **dry_run** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Report what would be copied, copy nothing, create nothing.
  * **overwrite** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Replace files that already exist in the data folder.
* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  The relative paths copied (or that would be, for `dry_run`), sorted.

### config2py.util.owner_only_opener(path, flags, `*`, follow_symlinks=None, dir_fd=None)

An `opener` for `open` that creates (or re-tightens) `path` as `0o600`.

With `follow_symlinks=False` a symlink at `path` is refused (`OSError`,
`ELOOP`) instead of followed – through `O_NOFOLLOW` where the platform has
it (which only covers the last path component), else by an `islink` check; a file
with several hard links is refused too, and left untouched. `dir_fd` makes
`path` relative to that open folder (POSIX; see `secure_open`’s `beneath`).
Opening a symlink *you* control is fine; one planted by someone else in a folder
they can write to would redirect (and `chmod`) a file of theirs choosing
(see [https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)).

- *New* file: the restrictive mode is applied atomically at creation via
  `os.open`, so there is no window where the file briefly exists with the
  process’s default umask (commonly world-readable, `0o644`).
- *Pre-existing* file with looser permissions: `os.open`’s `mode` argument
  is a POSIX no-op in this case (only consulted when a new file is actually
  created), so an explicit `os.fchmod` re-tightens it – on the open file
  descriptor, not the path, so it’s not subject to a TOCTOU swap either.

### config2py.util.parse_assignments_from_py_source(source_code, \*, name_filt=None, value_filt=<function \_value_node_is_instance_of>)

Parse assignments from python source code.

```pycon
>>> source_code = '''a = 1
... b = 'hello'
... c = [1, 2, 3]
... def func():
...     d = 4
... '''
>>> dict(parse_assignments_from_py_source(source_code))
{'a': 1, 'b': 'hello', 'c': [1, 2, 3], 'd': 4}
```

### config2py.util.resolve_follow_symlinks(follow_symlinks, path, `*`, stacklevel=3)

The boolean to act on for a `follow_symlinks` argument that defaults to `None`.

`True` and `False` are returned as they are. `None` (the default, i.e. “not
chosen”) means *follow*, as always, but warns with `SymlinkFollowedWarning` (once
per link) when `path` actually is a symlink: the default will change to refuse
symlinks in a future minor release, and passing `follow_symlinks=True` keeps the
current behavior silently (see [https://github.com/i2mint/config2py/issues/54](https://github.com/i2mint/config2py/issues/54)).

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.util.secure_makedirs(dirpath, `*`, exist_ok=True)

`os.makedirs(dirpath, mode=0o700)`, re-tightening the mode if it already exists.

`os.makedirs(..., mode=0o700, exist_ok=True)` alone won’t re-tighten an existing
directory’s mode, so this follows up with `tighten_mode` (which warns, rather
than raises, if that isn’t possible). Intended for directories that may hold
config/secret files (see i2mint/config2py#15).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.util.secure_open(path, mode='w', `*`, follow_symlinks=None, beneath=None, \*\*open_kwargs)

`open(path, mode, **open_kwargs)` with owner-only (`0o600`) permissions.

The file is created (or re-tightened) by `owner_only_opener`. Being the builtin
`open`, it honors `encoding`, `newline`, and binary modes (`O_BINARY` on
Windows). Pass `encoding=` explicitly for text: the default is the locale’s.

The `mode` is honored as is (`"a"` appends; before #35 every mode truncated).
Any mode, including `"r"`, sets the file’s permissions to `0o600`.

A symlink at `path` is followed (like `open`) unless `follow_symlinks=False`,
which raises `OSError` instead (see `owner_only_opener`). With
`follow_symlinks=False` and `beneath=<folder>` (a folder `path` is inside),
a symlink at *any* folder between `beneath` and the file is refused too (not
`beneath` itself, nor the folders above it: those are yours to choose). On POSIX
each folder is opened relative to its parent with `O_NOFOLLOW`, so the check
can’t be raced; elsewhere it is an `islink` check
(see [https://github.com/i2mint/config2py/issues/51](https://github.com/i2mint/config2py/issues/51)).

Intended for files that may hold secrets (see i2mint/config2py#15).

```pycon
>>> import tempfile, os
>>> path = tempfile.mktemp()
>>> with secure_open(path, "w") as f:
...     _ = f.write("secret")
>>> # Unix mode bits aren't meaningful on Windows -- os.stat there reports 0o666
>>> # regardless of what secure_open does, so only assert the mode on POSIX.
>>> oct(os.stat(path).st_mode & 0o777) if os.name == "posix" else "0o600"
'0o600'
>>> os.remove(path)
```

### config2py.util.setup_configs_folder(configs_dir, \*, setup_callback=<function \_default_folder_setup>)

Create `configs_dir` (via `setup_callback`) and return it.

If the folder is one config2py manages (it holds a `.config2py` marker), its
modes are also re-tightened, as `get_configs_folder_for_app` does.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### config2py.util.system_default_for_app_data_folder(folder_kind='config', `*`, standards=None)

Get the system default folder for `folder_kind`.

The root is the value of the platform’s standard environment variable for
that kind, falling back to the spec’s `default_path`; the spec’s
`subpath` (usually empty) is then appended.

* **Parameters:**
  * **folder_kind** ([`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'config'`, `'data'`, `'cache'`, `'state'`, `'runtime'`]) – One of ‘config’, ‘data’, ‘cache’, ‘state’, ‘runtime’.
  * **standards** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]) – The `{folder_kind: FolderSpec}` table to resolve against.
    Defaults to the running platform’s (`APP_FOLDER_STANDARDS`);
    pass another platform’s table to resolve as that platform would.
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### config2py.util.tighten_mode(path, mode, `*`, strict=False)

Set `path`’s permission bits to `mode`, only if they differ. POSIX only.

Returns `True` if `path` ends up with `mode`. A failing `chmod` (read-only
file system, a path owned by someone else) raises if `strict`, and otherwise
only warns and returns `False`: tightening is best-effort hardening, and must not
make, for example, `import config2py` crash
(see [https://github.com/i2mint/config2py/issues/35](https://github.com/i2mint/config2py/issues/35)).

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.util.unsafe_folder_reason(dirpath, `*`, check_ancestors=True, ignore_sticky=False)

Why a folder isn’t safe to keep secrets in, or `None` if it looks fine.

Like ssh’s `StrictModes`: a folder owned by someone other than the current user
(or root), or writable by its group or by others, lets those users plant a
symlink or a file there to redirect or read what config2py writes. A group the
current user is alone in does not count as “its group”. With `check_ancestors`
(the default) the folders above it are checked the same way (those who can write
to a parent can swap the folder itself for a symlink), except that a sticky
parent, such as `/tmp`, is fine, and root does not mind a parent that is merely
owned by another user. `ignore_sticky` also accepts the folder
itself being sticky (as `/tmp` is), for a file kept directly in a shared folder.
POSIX only (`None` elsewhere); a missing folder is `None` too.

```pycon
>>> import tempfile
>>> with tempfile.TemporaryDirectory() as d:  # created 0o700
...     unsafe_folder_reason(d, check_ancestors=False)
>>> unsafe_folder_reason("/no/such/folder")
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]


# _autosummary/config2py.secret_text.html.md

# config2py.secret_text

Value-level detection of credentials in free text.

[`config2py.util.looks_like_secret()`](_autosummary/config2py.util.html.md#config2py.util.looks_like_secret) judges a *key name* (`OPENAI_API_KEY`);
[`has_secret()`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.has_secret) judges a *value*: it is for text about to be written somewhere
others can read it (a report, an issue body, a log line), where the credential is
in the text rather than in its label.

### Module Attributes

| [`SECRET_TEXT_PATTERNS`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.SECRET_TEXT_PATTERNS)   | Shapes of a credential in free text (some prefix alternatives here are looser than the matching [`SECRET_RULES`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.SECRET_RULES) entry, kept so no earlier match is lost): a header or cookie line, a secret-named key with a value (any value for a password, secret or key; an opaque one holding a digit for a token, session or auth key), credentials in a URL, a JWT, a known key prefix, or a long opaque string with at least four digits.   |
|-------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`PRIVATE_KEY_PATTERN`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.PRIVATE_KEY_PATTERN)    | PEM's <br/><br/>```<br/>``<br/>```<br/><br/>-----BEGIN .                                                                                                                                                                                                                                                                                                                                                                                                                          |
| [`TOKEN_SHAPES`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.TOKEN_SHAPES)           | the GitHub (`ghp_` and its siblings, `github_pat_`), `sk-` API key, AWS access key, Hugging Face (`hf_`) and Slack (`xoxb-` and its siblings) shapes.                                                                                                                                                                                                                                                                                                                             |
| [`TOKEN_RULES`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.TOKEN_RULES)            | The rule id of each of [`TOKEN_SHAPES`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.TOKEN_SHAPES), in order.                                                                                                                                                                                                                                                                                                                                                                                   |
| [`TOKEN_LITERALS`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.TOKEN_LITERALS)         | The literals every match of each of [`TOKEN_SHAPES`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.TOKEN_SHAPES) contains, in order.                                                                                                                                                                                                                                                                                                                                                             |
| [`SECRET_RULES`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.SECRET_RULES)           | the token shapes and private-key header, then distinctive-prefix rules adapted from gitleaks (the gitleaks id precedes each).                                                                                                                                                                                                                                                                                                                                                     |

### Functions

| [`has_secret`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.has_secret)(text, \*[, rules, word_start, ...])   | Whether `text` looks like it holds a credential.   |
|---------------------------------------------------------------------------------------------------|----------------------------------------------------|

### Classes

| [`SecretRule`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.SecretRule)(rule, pattern[, literals, ...])   | A secret's shape: `rule` names it, `pattern` is its expression.   |
|-----------------------------------------------------------------------------------------------|-------------------------------------------------------------------|

### config2py.secret_text.PRIVATE_KEY_PATTERN *= '-----BEGIN (?:(?:[A-Z0-9]{1,16} ){0,4}PRIVATE KEY|PGP PRIVATE KEY BLOCK)-----'*

PEM’s `-----BEGIN ... PRIVATE KEY-----`, its type’s words
bounded, or PGP’s `-----BEGIN PGP PRIVATE KEY BLOCK-----`.

* **Type:**
  A private key’s first line

### config2py.secret_text.SECRET_RULES *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[SecretRule](_autosummary/config2py.secret_text.html.md#config2py.secret_text.SecretRule), ...]* *= (SecretRule(rule='github-token', pattern='gh[pousr]_[A-Za-z0-9]{20,}', literals=('ghp_', 'gho_', 'ghu_', 'ghs_', 'ghr_'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='github-fine-grained-token', pattern='github_pat_\\\\w{20,}', literals=('github_pat_',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='sk-api-key', pattern='sk-[\\\\w-]{20,}', literals=('sk-',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='aws-access-key', pattern='AKIA[0-9A-Z]{16}\\\\b', literals=('AKIA',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='hugging-face-token', pattern='hf_[A-Za-z0-9]{30,}', literals=('hf_',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='slack-token', pattern='xox[baprs]-[A-Za-z0-9-]{10,}', literals=('xoxb-', 'xoxa-', 'xoxp-', 'xoxr-', 'xoxs-'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='private-key', pattern='-----BEGIN (?:(?:[A-Z0-9]{1,16} ){0,4}PRIVATE KEY|PGP PRIVATE KEY BLOCK)-----', literals=('-----BEGIN ',), word_start=False, wrappable=False, ignore_case=False), SecretRule(rule='gitlab-token', pattern='glpat-[\\\\w-]{20}', literals=('glpat-',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='google-api-key', pattern='AIza[\\\\w-]{35}', literals=('AIza',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='npm-token', pattern='(?i:npm_[a-z0-9]{36})', literals=('npm_',), word_start=True, wrappable=True, ignore_case=True), SecretRule(rule='pypi-token', pattern='pypi-AgEIcHlwaS5vcmc[\\\\w-]{50,1000}', literals=('pypi-AgEIcHlwaS5vcmc',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='sendgrid-api-key', pattern='SG\\\\.[A-Za-z0-9=_.-]{66}', literals=('SG.',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='age-secret-key', pattern='AGE-SECRET-KEY-1[QPZRY9X8GF2TVDW0S3JN54KHCE6MUA7L]{58}', literals=('AGE-SECRET-KEY-1',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='telegram-bot-token', pattern='[0-9]{5,16}:A[\\\\w-]{34}(?![\\\\w-])', literals=(':A',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='stripe-key', pattern='(?:sk|rk)_(?:test|live|prod)_[A-Za-z0-9]{10,99}', literals=('k_test_', 'k_live_', 'k_prod_'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='shopify-token', pattern='shpat_[a-fA-F0-9]{32}', literals=('shpat_',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='digitalocean-token', pattern='dop_v1_[a-f0-9]{64}', literals=('dop_v1_',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='slack-webhook', pattern='(?:https?://)?hooks\\\\.slack\\\\.com/(?:services|workflows|triggers)/[A-Za-z0-9+/]{43,56}', literals=('hooks.slack.com/',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='slack-app-token', pattern='(?i:xapp-\\\\d-[A-Z0-9]{1,64}-\\\\d{1,16}-[a-z0-9]{1,128})', literals=('xapp-',), word_start=True, wrappable=True, ignore_case=True), SecretRule(rule='doppler-token', pattern='dp\\\\.pt\\\\.[A-Za-z0-9]{43}', literals=('dp.pt.',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='linear-api-key', pattern='lin_api_[A-Za-z0-9]{40}', literals=('lin_api_',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='hugging-face-org-token', pattern='api_org_[A-Za-z]{34}', literals=('api_org_',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='aws-access-key-id', pattern='(?:A3T[A-Z0-9]|ASIA|ABIA|ACCA)[A-Z2-7]{16}\\\\b', literals=('A3T', 'ASIA', 'ABIA', 'ACCA'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='postman-api-key', pattern='PMAK-[A-Fa-f0-9]{24}-[A-Fa-f0-9]{34}', literals=('PMAK-',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='grafana-service-account-token', pattern='(?i:glsa_[a-z0-9]{32}_[a-f0-9]{8})', literals=('glsa_',), word_start=True, wrappable=True, ignore_case=True), SecretRule(rule='perplexity-api-key', pattern='pplx-[A-Za-z0-9]{48}', literals=('pplx-',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='sentry-user-token', pattern='sntryu_[a-f0-9]{64}', literals=('sntryu_',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='pulumi-token', pattern='pul-[a-f0-9]{40}', literals=('pul-',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='vault-token', pattern='hvs\\\\.[\\\\w-]{90,120}', literals=('hvs.',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='1password-service-account-token', pattern='ops_eyJ[A-Za-z0-9+/]{250,}={0,3}', literals=('ops_eyJ',), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='jwt', pattern='ey[A-Za-z0-9]{17,4096}\\\\.ey[A-Za-z0-9/\\\\\\\\_-]{17,4096}\\\\.(?:[A-Za-z0-9/\\\\\\\\_-]{10,4096}={0,2})?', literals=('.ey',), word_start=True, wrappable=False, ignore_case=False), SecretRule(rule='azure-sas', pattern='[?&]sig=[A-Za-z0-9%+/=]{40,}', literals=('sig=',), word_start=False, wrappable=True, ignore_case=False), SecretRule(rule='azure-storage-account-key', pattern='AccountKey=[A-Za-z0-9+/=]{80,100}', literals=('AccountKey=',), word_start=False, wrappable=True, ignore_case=False), SecretRule(rule='azure-shared-access-key', pattern='SharedAccessKey=[A-Za-z0-9+/=]{40,50}', literals=('SharedAccessKey=',), word_start=False, wrappable=True, ignore_case=False), SecretRule(rule='azure-connection-sas', pattern='SharedAccessSignature=[^;\\\\s]{20,}', literals=('SharedAccessSignature=',), word_start=False, wrappable=True, ignore_case=False))*

the token shapes and
private-key header, then distinctive-prefix rules adapted from gitleaks (the gitleaks id
precedes each).

* **Type:**
  The secret rules (liaise’s `secret_detector` scans with them by default)

### config2py.secret_text.SECRET_TEXT_PATTERNS *= (re.compile('(?i)(?<![a-z0-9-])(?:proxy-)?(?:authorization|cookie|set-cookie)\\\\s\*:', re.IGNORECASE), re.compile('(?i)\\\\b(?:bearer|basic)\\\\s+(?=[a-z0-9._~+/=-]{0,512}(?-i:[A-Z0-9]))[a-z0-9._~+/=-]{8,}', re.IGNORECASE), re.compile('(?i)(?<![a-z0-9])(?:[a-z0-9]{1,32}[_.-]|[a-z][a-z0-9]{0,31}(?=(?-i:[A-Z]))){0,4}(?:pass(?:wor)?d|pass|pwd|secret|api[_-]?key|access[_-]?key|private[_-]?key|credentials?)(?:[_.-]?(?:id|key|token))?[\\\\, re.IGNORECASE), re.compile('(?i)(?<![a-z0-9])(?:[a-z0-9]{1,32}[_.-]|[a-z][a-z0-9]{0,31}(?=(?-i:[A-Z]))){0,4}(?:token|session|sid|auth)(?:[_.-]?(?:id|key|token))?[\\\\"\\']?\\\\s\*[=:]\\\\s\*[\\\\"\\']?(?=[^\\\\s\\\\"\\',;]{0,512}\\\\d)[^\\\\s\\\\"\\',, re.IGNORECASE), re.compile('(?i)\\\\b[a-z][a-z0-9+.-]{0,15}://[^/\\\\s:@]{1,64}:[^/\\\\s@]{1,128}@', re.IGNORECASE), re.compile('-----BEGIN [A-Z ]\*PRIVATE KEY-----'), re.compile('\\\\beyJ[a-zA-Z0-9_-]{8,}\\\\.[a-zA-Z0-9_-]{8,}'), re.compile('\\\\b(?:(?:sk|pk|rk)[-_](?:live[-_]|test[-_])?[a-zA-Z0-9]{8,}|sk-[a-zA-Z0-9_-]{20,}|gh[pousr]_[a-zA-Z0-9]{20,}|github_pat_[a-zA-Z0-9_]{20,}|whsec_[a-zA-Z0-9]{16,}|glpat-[a-zA-Z0-9_-]{16,}|AIza[a-zA-Z0-), re.compile('(?<![a-zA-Z0-9_-])(?=(?:[a-zA-Z_-]\*\\\\d){4})(?![a-zA-Z0-9_]\*-[a-zA-Z0-9_]\*-[a-zA-Z0-9_]\*-)[a-zA-Z0-9_-]{32,}'))*

Shapes of a credential in free text (some prefix alternatives here are looser than the
matching [`SECRET_RULES`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.SECRET_RULES) entry, kept so no earlier match is lost): a header or cookie line, a secret-named key
with a value (any value for a password, secret or key; an opaque one holding a
digit for a token, session or auth key), credentials in a URL, a JWT, a known key
prefix, or a long opaque string with at least four digits. Errs on the side of
flagging: a false positive keeps a harmless fact out of public text, a false
negative publishes a secret.

### *class* config2py.secret_text.SecretRule(rule, pattern, literals=(), word_start=True, wrappable=True, ignore_case=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A secret’s shape: `rule` names it, `pattern` is its expression.

Data only; the matching engine is the user’s (liaise scans message views with it,
[`has_secret()`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.has_secret) a plain string). `literals`: strings one of which every match
contains (in case-folded text, with `ignore_case`), a cheap pre-filter; empty:
always scan. `word_start`: a match must start a word. `wrappable`: a hint for
engines that also look for the rule in text with line breaks and markup removed (a
token split by them): such a pattern must not fail after an unbounded repetition.
[`has_secret()`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.has_secret) scans the text as given and ignores it.

#### may_match(text)

Whether `text` holds one of `literals`, or the rule has none.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### search(text)

Whether the rule matches `text`.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### config2py.secret_text.TOKEN_LITERALS *= (('ghp_', 'gho_', 'ghu_', 'ghs_', 'ghr_'), ('github_pat_',), ('sk-',), ('AKIA',), ('hf_',), ('xoxb-', 'xoxa-', 'xoxp-', 'xoxr-', 'xoxs-'))*

The literals every match of each of [`TOKEN_SHAPES`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.TOKEN_SHAPES) contains, in order.

### config2py.secret_text.TOKEN_RULES *= ('github-token', 'github-fine-grained-token', 'sk-api-key', 'aws-access-key', 'hugging-face-token', 'slack-token')*

The rule id of each of [`TOKEN_SHAPES`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.TOKEN_SHAPES), in order.

### config2py.secret_text.TOKEN_SHAPES *= ('gh[pousr]_[A-Za-z0-9]{20,}', 'github_pat_\\\\w{20,}', 'sk-[\\\\w-]{20,}', 'AKIA[0-9A-Z]{16}\\\\b', 'hf_[A-Za-z0-9]{30,}', 'xox[baprs]-[A-Za-z0-9-]{10,}')*

the
GitHub (`ghp_` and its siblings, `github_pat_`), `sk-` API key, AWS access key,
Hugging Face (`hf_`) and Slack (`xoxb-` and its siblings) shapes.

* **Type:**
  The token shapes of liaise’s 0.1 leak scan, each without the word boundary it starts at

### config2py.secret_text.has_secret(text, \*, rules=(SecretRule(rule='github-token', pattern='gh[pousr]_[A-Za-z0-9]{20, }', literals=('ghp_', 'gho_', 'ghu_', 'ghs_', 'ghr_'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='github-fine-grained-token', pattern='github_pat_\\\\w{20, }', literals=('github_pat_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='sk-api-key', pattern='sk-[\\\\w-]{20, }', literals=('sk-', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='aws-access-key', pattern='AKIA[0-9A-Z]{16}\\\\b', literals=('AKIA', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='hugging-face-token', pattern='hf_[A-Za-z0-9]{30, }', literals=('hf_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='slack-token', pattern='xox[baprs]-[A-Za-z0-9-]{10, }', literals=('xoxb-', 'xoxa-', 'xoxp-', 'xoxr-', 'xoxs-'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='private-key', pattern='-----BEGIN (?:(?:[A-Z0-9]{1, 16} ){0, 4}PRIVATE KEY|PGP PRIVATE KEY BLOCK)-----', literals=('-----BEGIN ', ), word_start=False, wrappable=False, ignore_case=False), SecretRule(rule='gitlab-token', pattern='glpat-[\\\\w-]{20}', literals=('glpat-', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='google-api-key', pattern='AIza[\\\\w-]{35}', literals=('AIza', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='npm-token', pattern='(?i:npm_[a-z0-9]{36})', literals=('npm_', ), word_start=True, wrappable=True, ignore_case=True), SecretRule(rule='pypi-token', pattern='pypi-AgEIcHlwaS5vcmc[\\\\w-]{50, 1000}', literals=('pypi-AgEIcHlwaS5vcmc', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='sendgrid-api-key', pattern='SG\\\\.[A-Za-z0-9=_.-]{66}', literals=('SG.', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='age-secret-key', pattern='AGE-SECRET-KEY-1[QPZRY9X8GF2TVDW0S3JN54KHCE6MUA7L]{58}', literals=('AGE-SECRET-KEY-1', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='telegram-bot-token', pattern='[0-9]{5, 16}: A[\\\\w-]{34}(?![\\\\w-])', literals=(':A', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='stripe-key', pattern='(?:sk|rk)_(?:test|live|prod)_[A-Za-z0-9]{10, 99}', literals=('k_test_', 'k_live_', 'k_prod_'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='shopify-token', pattern='shpat_[a-fA-F0-9]{32}', literals=('shpat_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='digitalocean-token', pattern='dop_v1_[a-f0-9]{64}', literals=('dop_v1_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='slack-webhook', pattern='(?:https?://)?hooks\\\\.slack\\\\.com/(?:services|workflows|triggers)/[A-Za-z0-9+/]{43, 56}', literals=('hooks.slack.com/', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='slack-app-token', pattern='(?i:xapp-\\\\d-[A-Z0-9]{1, 64}-\\\\d{1, 16}-[a-z0-9]{1, 128})', literals=('xapp-', ), word_start=True, wrappable=True, ignore_case=True), SecretRule(rule='doppler-token', pattern='dp\\\\.pt\\\\.[A-Za-z0-9]{43}', literals=('dp.pt.', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='linear-api-key', pattern='lin_api_[A-Za-z0-9]{40}', literals=('lin_api_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='hugging-face-org-token', pattern='api_org_[A-Za-z]{34}', literals=('api_org_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='aws-access-key-id', pattern='(?:A3T[A-Z0-9]|ASIA|ABIA|ACCA)[A-Z2-7]{16}\\\\b', literals=('A3T', 'ASIA', 'ABIA', 'ACCA'), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='postman-api-key', pattern='PMAK-[A-Fa-f0-9]{24}-[A-Fa-f0-9]{34}', literals=('PMAK-', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='grafana-service-account-token', pattern='(?i:glsa_[a-z0-9]{32}_[a-f0-9]{8})', literals=('glsa_', ), word_start=True, wrappable=True, ignore_case=True), SecretRule(rule='perplexity-api-key', pattern='pplx-[A-Za-z0-9]{48}', literals=('pplx-', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='sentry-user-token', pattern='sntryu_[a-f0-9]{64}', literals=('sntryu_', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='pulumi-token', pattern='pul-[a-f0-9]{40}', literals=('pul-', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='vault-token', pattern='hvs\\\\.[\\\\w-]{90, 120}', literals=('hvs.', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='1password-service-account-token', pattern='ops_eyJ[A-Za-z0-9+/]{250, }={0, 3}', literals=('ops_eyJ', ), word_start=True, wrappable=True, ignore_case=False), SecretRule(rule='jwt', pattern='ey[A-Za-z0-9]{17, 4096}\\\\.ey[A-Za-z0-9/\\\\\\\\_-]{17, 4096}\\\\.(?: [A-Za-z0-9/\\\\\\\\_-]{10, 4096}={0, 2})?', literals=('.ey', ), word_start=True, wrappable=False, ignore_case=False), SecretRule(rule='azure-sas', pattern='[?&]sig=[A-Za-z0-9%+/=]{40, }', literals=('sig=', ), word_start=False, wrappable=True, ignore_case=False), SecretRule(rule='azure-storage-account-key', pattern='AccountKey=[A-Za-z0-9+/=]{80, 100}', literals=('AccountKey=', ), word_start=False, wrappable=True, ignore_case=False), SecretRule(rule='azure-shared-access-key', pattern='SharedAccessKey=[A-Za-z0-9+/=]{40, 50}', literals=('SharedAccessKey=', ), word_start=False, wrappable=True, ignore_case=False), SecretRule(rule='azure-connection-sas', pattern='SharedAccessSignature=[^;\\\\s]{20, }', literals=('SharedAccessSignature=', ), word_start=False, wrappable=True, ignore_case=False)), patterns=(re.compile('(?i)(?<![a-z0-9-])(?:proxy-)?(?:authorization|cookie|set-cookie)\\\\s\*:', re.IGNORECASE), re.compile('(?i)\\\\b(?: bearer|basic)\\\\s+(? = [a-z0-9._~+/=-]{0, 512}(?-i: [A-Z0-9]))[a-z0-9._~+/ = -]{8, }', re.IGNORECASE), re.compile('(?i)(?<![a-z0-9])(?: [a-z0-9]{1, 32}[_.-]|[a-z][a-z0-9]{0, 31}(?=(?-i:[A-Z]))){0, 4}(?: pass(?:wor)?d|pass|pwd|secret|api[_-]?key|access[_-]?key|private[_-]?key|credentials?)(?:[_.-]?(?:id|key|token))?[\\\\, re.IGNORECASE), re.compile('(?i)(?<![a-z0-9])(?: [a-z0-9]{1, 32}[_.-]|[a-z][a-z0-9]{0, 31}(?=(?-i:[A-Z]))){0, 4}(?: token|session|sid|auth)(?:[_.-]?(?:id|key|token))?[\\\\"\\']?\\\\s\*[ = :]\\\\s\*[\\\\"\\']?(?=[^\\\\s\\\\"\\', ;]{0, 512}\\\\d)[^\\\\s\\\\"\\', re.IGNORECASE), re.compile('(?i)\\\\b[a-z][a-z0-9+.-]{0, 15}: //[^/\\\\s:@]{1, 64}: [^/\\\\s@]{1, 128}@', re.IGNORECASE), re.compile('-----BEGIN [A-Z ]\*PRIVATE KEY-----'), re.compile('\\\\beyJ[a-zA-Z0-9_-]{8, }\\\\.[a-zA-Z0-9_-]{8, }'), re.compile('\\\\b(?: (?:sk|pk|rk)[-_](?:live[-_]|test[-_])?[a-zA-Z0-9]{8, }|sk-[a-zA-Z0-9_-]{20, }|gh[pousr]_[a-zA-Z0-9]{20, }|github_pat_[a-zA-Z0-9_]{20, }|whsec_[a-zA-Z0-9]{16, }|glpat-[a-zA-Z0-9_-]{16, }|AIza[a-zA-Z0-), re.compile('(?<![a-zA-Z0-9_-])(?=(?:[a-zA-Z_-]\*\\\\d){4})(?![a-zA-Z0-9_]\*-[a-zA-Z0-9_]\*-[a-zA-Z0-9_]\*-)[a-zA-Z0-9_-]{32, }')))

Whether `text` looks like it holds a credential.

True when a contextual pattern ([`SECRET_TEXT_PATTERNS`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.SECRET_TEXT_PATTERNS): headers, key=value,
URL credentials, JWTs, long opaque strings) or a distinctive-prefix rule
([`SECRET_RULES`](_autosummary/config2py.secret_text.html.md#config2py.secret_text.SECRET_RULES)) matches. Both are keyword-only seams.

```pycon
>>> [has_secret(t) for t in ("cursor (size=first, cursor=after)", "10000 results",
...                          "needs Cookie: sid=abc", "api_key=a1b2c3d4e5",
...                          "page via ?pageToken=", "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0",
...                          "use glpat-" + "a" * 20)]
[False, False, True, True, False, True, True]
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)


# _autosummary/config2py.sync_store.html.md

# config2py.sync_store

Synchronized key-value stores with automatic persistence.

Provides MutableMapping interfaces that automatically sync changes to their backing
storage. Supports deferred sync via context manager for batch operations.

```pycon
>>> import tempfile
>>> import json
>>>
>>> # Basic usage
>>> with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
...     _ = f.write('{"key": "value"}')
...     temp_file = f.name
>>>
>>> store = FileStore(temp_file)
>>> store['new_key'] = 'new_value'  # Auto-syncs immediately
>>> assert 'new_key' in store
>>>
>>> # Batch operations with context manager
>>> with store:
...     store['a'] = 1
...     store['b'] = 2
...     store['c'] = 3
...     # No sync until context exit
>>>
>>> import os
>>> os.unlink(temp_file)
```

### Functions

| [`register_extension`](_autosummary/config2py.sync_store.html.md#config2py.sync_store.register_extension)(ext, loader, dumper)   | Register loader/dumper for a file extension.     |
|--------------------------------------------------------------------------------------------|--------------------------------------------------|
| [`get_format_handlers`](_autosummary/config2py.sync_store.html.md#config2py.sync_store.get_format_handlers)(filepath)             | Get loader/dumper for a file based on extension. |

### Classes

| [`SyncStore`](_autosummary/config2py.sync_store.html.md#config2py.sync_store.SyncStore)(loader, dumper)                        | A MutableMapping that automatically syncs changes to backing storage.   |
|---------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`FileStore`](_autosummary/config2py.sync_store.html.md#config2py.sync_store.FileStore)(filepath, \*[, key_path, loader, ...]) | A SyncStore backed by a file with automatic format detection.           |
| [`JsonStore`](_autosummary/config2py.sync_store.html.md#config2py.sync_store.JsonStore)(filepath, \*[, key_path, indent, ...]) | A FileStore specialized for JSON files.                                 |

### *class* config2py.sync_store.FileStore(filepath, `*`, key_path=None, loader=None, dumper=None, mode='r', dump_kwargs=None, create_file_content=None, create_key_path_content=None, follow_symlinks=None)

Bases: [`SyncStore`](_autosummary/config2py.sync_store.html.md#config2py.sync_store.SyncStore)

A SyncStore backed by a file with automatic format detection.

Supports nested key paths for working with specific sections.

The values of an ini file (`.ini`, `.cfg`) are read as written: `[DEFAULT]`,
when it has values, is a section like any other, and `%(name)s` is not expanded, so that a write keeps
them (but not the comments, the layout, or the case of the keys). Use
`ConfigReader` or `ConfigStore` to read them with the defaults and expansions of
`configparser`, and write a literal `%` as `%%` if anything reads the file
that way. (Up to 0.1.91, they were read with the defaults and expansions, and
a write lost the originals.)

* **Parameters:**
  * **filepath** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]) – Path to file (supports ~ expansion)
  * **key_path** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Optional nested path to operate on
  * **loader** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]) – Optional custom loader (auto-detected from extension if not provided)
  * **dumper** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)], [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]) – Optional custom dumper (auto-detected from extension if not provided)
  * **mode** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – File read mode (‘r’ for text, ‘rb’ for binary)
  * **dump_kwargs** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]) – Additional kwargs for dumper
  * **create_file_content** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]]) – Optional factory callable that returns initial dict content
    for missing files. If None, FileNotFoundError is raised for missing files.
  * **create_key_path_content** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – Optional factory callable that returns initial content
    for missing key_path. If None, KeyError is raised for missing key paths.
  * **follow_symlinks** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – If False, writing refuses (`OSError`) to go through a symlink
    at `filepath` (or a file with several hard links), instead of writing
    to its target (see i2mint/config2py#45). Default `None`: follows, like
    `open`, but warns when it does (`True` follows silently); the default will
    become False in a future minor release.

### Example

```pycon
>>> import tempfile
>>> import os
>>>
>>> # Basic usage with existing file
>>> with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
...     _ = f.write('{"section": {"key": "value"}}')
...     temp_file = f.name
>>>
>>> section = FileStore(temp_file, key_path='section')
>>> section['key']
'value'
>>> section['new'] = 'data'
>>> os.unlink(temp_file)
>>>
>>> # Auto-create missing file and key_path
>>> with tempfile.TemporaryDirectory() as tmpdir:
...     new_file = os.path.join(tmpdir, 'config.json')
...     store = FileStore(
...         new_file,
...         key_path='servers',
...         create_file_content=lambda: {},
...         create_key_path_content=lambda: {}
...     )
...     store['myserver'] = {'command': 'python'}
...     'myserver' in store
True
```

### *class* config2py.sync_store.JsonStore(filepath, `*`, key_path=None, indent=2, ensure_ascii=False, follow_symlinks=None, \*\*dump_kwargs)

Bases: [`FileStore`](_autosummary/config2py.sync_store.html.md#config2py.sync_store.FileStore)

A FileStore specialized for JSON files.

Pre-configured with json.loads/dumps and sensible defaults.

* **Parameters:**
  * **filepath** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]) – Path to JSON file
  * **key_path** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Optional nested path to operate on
  * **indent** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – JSON indentation (default: 2)
  * **follow_symlinks** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – See `FileStore`.
  * **ensure_ascii** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to escape non-ASCII (default: False)
  * **follow_symlinks** – See `FileStore`.
  * **\*\*dump_kwargs** – Additional kwargs for json.dumps

### *class* config2py.sync_store.SyncStore(loader, dumper)

Bases: [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)

A MutableMapping that automatically syncs changes to backing storage.

Supports deferred sync via context manager for efficient batch operations.

* **Parameters:**
  * **loader** ([`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[], [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]) – Function that returns the current data as a dict
  * **dumper** ([`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)], [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Function that persists the data dict to storage

### Example

```pycon
>>> def my_loader():
...     return {'x': 1}
>>>
>>> data_holder = []
>>> def my_dumper(data):
...     data_holder.clear()
...     data_holder.append(data.copy())
>>>
>>> store = SyncStore(my_loader, my_dumper)
>>> store['y'] = 2  # Auto-syncs
>>> data_holder[0]
{'x': 1, 'y': 2}
>>>
>>> # Batch with context manager
>>> with store:
...     store['a'] = 1
...     store['b'] = 2
...     # Not synced yet
>>> data_holder[0]  # Now synced
{'x': 1, 'y': 2, 'a': 1, 'b': 2}
```

#### flush()

Sync data to backing storage if changes exist.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.sync_store.get_format_handlers(filepath)

Get loader/dumper for a file based on extension.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable), [`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)]]

### config2py.sync_store.register_extension(ext, loader, dumper)

Register loader/dumper for a file extension.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/config2py.codecs.html.md

# config2py.codecs

Extension-based codec registries for configuration file parsing.

This module provides a flexible pattern for encoding and decoding configuration files
based on their file extensions. It includes codecs for bytes <-> JSON-friendly Python types.

### Examples

```pycon
>>> # Basic usage
>>> data = {'name': 'config2py', 'version': '1.0'}
>>>
>>> # Encode to bytes
>>> encoded = encode_by_extension('config.json', data)
>>> assert isinstance(encoded, bytes)
>>>
>>> # Decode from bytes
>>> decoded = decode_by_extension('config.json', encoded)
>>> assert decoded == data
>>>
>>> # Register custom codec
>>> @register_decoder('.custom')
... def decode_custom(data: bytes) -> dict:
...     return {'custom': data.decode()}
>>>
>>> @register_encoder('.custom')
... def encode_custom(obj: dict) -> bytes:
...     return obj.get('custom', '').encode()
```

The module automatically registers codecs for standard formats (json, toml, ini, etc.)
and conditionally registers codecs that require third-party libraries (yaml, json5, etc.).

Security: `.pkl` and `.pickle` are encoded by default but NOT decoded, because
`pickle.loads` can execute arbitrary code. Call `enable_pickle_decoding()` to
decode them, and only on bytes you fully trust (never bytes fetched from a remote or
shared store). See [https://github.com/i2mint/config2py/issues/29](https://github.com/i2mint/config2py/issues/29).

### Functions

| [`enable_pickle_decoding`](_autosummary/config2py.codecs.html.md#config2py.codecs.enable_pickle_decoding)()                           | Let `decode_by_extension` decode `.pkl` and `.pickle` with `pickle.loads`.                          |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|
| [`disable_pickle_decoding`](_autosummary/config2py.codecs.html.md#config2py.codecs.disable_pickle_decoding)()                          | Undo [`enable_pickle_decoding()`](_autosummary/config2py.codecs.html.md#config2py.codecs.enable_pickle_decoding) (the default state). |
| [`pickle_decoding`](_autosummary/config2py.codecs.html.md#config2py.codecs.pickle_decoding)()                                  | Allow `.pkl` / `.pickle` decoding inside a `with` block only.                                       |
| [`decode_by_extension`](_autosummary/config2py.codecs.html.md#config2py.codecs.decode_by_extension)(key, data, \*[, allow_pickle]) | Decode data based on key's extension.                                                               |
| [`encode_by_extension`](_autosummary/config2py.codecs.html.md#config2py.codecs.encode_by_extension)(key, obj)                      | Encode object based on key's extension.                                                             |
| [`get_extension`](_autosummary/config2py.codecs.html.md#config2py.codecs.get_extension)(key)                                 | Extract extension from a key (filename, path, etc.).                                                |
| [`register_codec`](_autosummary/config2py.codecs.html.md#config2py.codecs.register_codec)(extension, \*[, encoder, ...])      | Register encoder and/or decoder for an extension.                                                   |
| [`register_decoder`](_autosummary/config2py.codecs.html.md#config2py.codecs.register_decoder)(extension, \*[, overwrite])       | Decorator to register a decoder function.                                                           |
| [`register_encoder`](_autosummary/config2py.codecs.html.md#config2py.codecs.register_encoder)(extension, \*[, overwrite])       | Decorator to register an encoder function.                                                          |
| [`list_registered_extensions`](_autosummary/config2py.codecs.html.md#config2py.codecs.list_registered_extensions)()                       | List all registered extensions.                                                                     |
| [`is_extension_registered`](_autosummary/config2py.codecs.html.md#config2py.codecs.is_extension_registered)(extension)                 | Check if an extension has any codec registered.                                                     |
| [`get_codec_info`](_autosummary/config2py.codecs.html.md#config2py.codecs.get_codec_info)(extension)                          | Get information about a registered codec.                                                           |

### config2py.codecs.decode_by_extension(key, data, `*`, allow_pickle=False)

Decode data based on key’s extension.

* **Parameters:**
  * **key** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Key or filename with extension
  * **data** ([`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)) – Bytes to decode
  * **allow_pickle** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Decode `.pkl` / `.pickle` with `pickle.loads` for this
    call only, without the process-wide `enable_pickle_decoding()`. Same
    trust requirement. `pickle_decoding()` does the same for a block.
* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)
* **Returns:**
  Decoded Python object
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If no decoder registered for extension

#### WARNING
The decoder is chosen by the key’s extension alone. `.pkl` and
`.pickle` have no decoder until `enable_pickle_decoding()` is called
(or `allow_pickle=True` / `pickle_decoding()` is used),
because `pickle.loads` can execute arbitrary code.

### Examples

```pycon
>>> data = b'{"key": "value"}'
>>> decode_by_extension('config.json', data)
{'key': 'value'}
```

### config2py.codecs.disable_pickle_decoding()

Undo [`enable_pickle_decoding()`](_autosummary/config2py.codecs.html.md#config2py.codecs.enable_pickle_decoding) (the default state).

Only removes the plain `pickle.loads` decoder: a safer decoder you registered
yourself for `.pkl`/`.pickle` is left in place.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.codecs.enable_pickle_decoding()

Let `decode_by_extension` decode `.pkl` and `.pickle` with `pickle.loads`.

Off by default because `pickle.loads` can execute arbitrary code: call this
only when every `.pkl`/`.pickle` byte string you decode is data you produced
yourself or otherwise fully trust (never bytes from a remote or shared store).

```pycon
>>> import pickle
>>> try:
...     enable_pickle_decoding()
...     decode_by_extension('x.pkl', pickle.dumps({'a': 1}))
... finally:
...     disable_pickle_decoding()
{'a': 1}
```

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.codecs.encode_by_extension(key, obj)

Encode object based on key’s extension.

* **Parameters:**
  * **key** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Key or filename with extension
  * **obj** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Python object to encode
* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)
* **Returns:**
  Encoded bytes
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If no encoder registered for extension

### Examples

```pycon
>>> obj = {'key': 'value'}
>>> encoded = encode_by_extension('config.json', obj)
>>> assert b'"key"' in encoded
```

### config2py.codecs.get_codec_info(extension)

Get information about a registered codec.

* **Parameters:**
  **extension** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – File extension (with or without leading dot)
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dictionary with codec information

### Examples

```pycon
>>> info = get_codec_info('.json')
>>> info['has_encoder']
True
>>> info['has_decoder']
True
```

### config2py.codecs.get_extension(key)

Extract extension from a key (filename, path, etc.).

* **Parameters:**
  **key** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – A string that may contain a file extension
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Extension without the dot, or empty string if no extension found

### Examples

```pycon
>>> get_extension('config.json')
'json'
>>> get_extension('/path/to/data.yaml')
'yaml'
>>> get_extension('no_extension')
''
>>> get_extension('.env')
'env'
>>> get_extension('/path/to/.env')
'env'
```

### config2py.codecs.is_extension_registered(extension)

Check if an extension has any codec registered.

* **Parameters:**
  **extension** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – File extension (with or without leading dot)
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if decoder or encoder is registered

### Examples

```pycon
>>> is_extension_registered('.json')
True
>>> is_extension_registered('.nonexistent')
False
```

### config2py.codecs.list_registered_extensions()

List all registered extensions.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  Sorted list of registered extensions

### Examples

```pycon
>>> extensions = list_registered_extensions()
>>> '.json' in extensions
True
```

### config2py.codecs.pickle_decoding()

Allow `.pkl` / `.pickle` decoding inside a `with` block only.

Backed by a `ContextVar`: other threads are unaffected, which the process-wide
[`enable_pickle_decoding()`](_autosummary/config2py.codecs.html.md#config2py.codecs.enable_pickle_decoding) does not give you. But every `decode_by_extension`
call made in this context while the block is open is covered, including one made by
a library you call, and any task or `asyncio.to_thread` call *started inside* the
block inherits the permission (it copies the context) even after the block exits.
Never `yield` or `await` inside the block. For the narrowest permission prefer
`decode_by_extension(..., allow_pickle=True)`. Same trust requirement: only for
bytes you produced yourself.

```pycon
>>> import pickle
>>> blob = pickle.dumps({'a': 1})
>>> with pickle_decoding():
...     decode_by_extension('x.pkl', blob)
{'a': 1}
>>> decode_by_extension('x.pkl', blob)
Traceback (most recent call last):
  ...
ValueError: No decoder registered for extension: '.pkl'...
```

### config2py.codecs.register_codec(extension, `*`, encoder=None, decoder=None, overwrite=False, dependency=None)

Register encoder and/or decoder for an extension.

* **Parameters:**
  * **extension** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – File extension (with or without leading dot)
  * **encoder** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)]]) – Function to encode objects to bytes
  * **decoder** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Callable`](https://docs.python.org/3/library/typing.html#typing.Callable)[[[`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – Function to decode bytes to objects
  * **overwrite** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to overwrite existing codec
  * **dependency** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Optional package name required for this codec
* **Raises:**
  [**ValueError**](https://docs.python.org/3/builtins/exceptions.html#ValueError) – If codec already registered and overwrite=False
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### Examples

```pycon
>>> def my_encoder(obj): return str(obj).encode()
>>> def my_decoder(data): return data.decode()
>>> register_codec('.custom', encoder=my_encoder, decoder=my_decoder, overwrite=True)
```

### config2py.codecs.register_decoder(extension, `*`, overwrite=False)

Decorator to register a decoder function.

* **Parameters:**
  * **extension** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – File extension (with or without leading dot)
  * **overwrite** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to overwrite existing decoder
* **Returns:**
  Decorator function

### Examples

```pycon
>>> @register_decoder('.custom', overwrite=True)
... def decode_custom(data: bytes) -> dict:
...     return {'data': data.decode()}
```

### config2py.codecs.register_encoder(extension, `*`, overwrite=False)

Decorator to register an encoder function.

* **Parameters:**
  * **extension** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – File extension (with or without leading dot)
  * **overwrite** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to overwrite existing encoder
* **Returns:**
  Decorator function

### Examples

```pycon
>>> @register_encoder('.custom', overwrite=True)
... def encode_custom(obj: dict) -> bytes:
...     return obj.get('data', '').encode()
```


# _autosummary/config2py.scopes.html.md

# config2py.scopes

Where an app’s folders go, by deployment shape.

`config2py.util.get_app_folder` answers for one shape: a per-user app (XDG on
Linux and macOS, `%APPDATA%` and friends on Windows). A package can also ship as a
**system daemon**, whose folders belong to the system rather than to whoever runs it,
or live inside a **project** (a repo), or be told where to go by its caller. This
module routes by that *scope*, and `AppData(..., scope=...)` uses it:

On macOS the system scope is under `/Library` and on Windows under `%PROGRAMDATA%`;
other platforms have no system layout here (`NotImplementedError`). Under systemd,
the variables it sets for a service (`$CONFIGURATION_DIRECTORY`, `$STATE_DIRECTORY`
for data, `$LOGS_DIRECTORY` for state, `$CACHE_DIRECTORY`, `$RUNTIME_DIRECTORY`)
are honoured first, so a unit’s `StateDirectory=` and friends decide. An `env_override` (the name of an environment variable holding an absolute path, e.g.
set by a systemd unit) beats every scope: the kinds are then `<that path>/<kind>`.

`native=True` asks [platformdirs](https://pypi.org/project/platformdirs/) for the
*user* folders instead, which puts them where the platform’s own conventions say
(`~/Library/Application Support` on macOS). It is opt-in and platformdirs is an
optional dependency (the `native` extra): the default layout is unchanged, so
existing apps keep finding their files, and nothing new is required.

```pycon
>>> scoped_app_folder("demo", "state", scope="system", platform="linux")
'/var/log/demo'
>>> scoped_app_folder("demo", "data", scope="project", root=".").endswith(
...     os.path.join(".demo", "data"))
True
```

### Module Attributes

| [`SYSTEMD_VARS`](_autosummary/config2py.scopes.html.md#config2py.scopes.SYSTEMD_VARS)   | The variables systemd sets from `ConfigurationDirectory=`, `StateDirectory=`...   |
|-----------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`SYSTEM_FOLDERS`](_autosummary/config2py.scopes.html.md#config2py.scopes.SYSTEM_FOLDERS) | `{platform: {kind: path template}}`; `{app}` is the app name.                     |

### Functions

| [`ensure_folder`](_autosummary/config2py.scopes.html.md#config2py.scopes.ensure_folder)(folder, \*[, scope, env_override])   | Create `folder` the way its scope calls for.                                   |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| [`override_base`](_autosummary/config2py.scopes.html.md#config2py.scopes.override_base)(env_override)                        | The folder `env_override` (an environment variable's name) points at, if set.  |
| [`scoped_app_folder`](_autosummary/config2py.scopes.html.md#config2py.scopes.scoped_app_folder)(app_name[, folder_kind, ...])    | The folder of `app_name` for `folder_kind` under `scope` (see the module doc). |

### config2py.scopes.SYSTEMD_VARS *= {'cache': 'CACHE_DIRECTORY', 'config': 'CONFIGURATION_DIRECTORY', 'data': 'STATE_DIRECTORY', 'runtime': 'RUNTIME_DIRECTORY', 'state': 'LOGS_DIRECTORY'}*

The variables systemd sets from `ConfigurationDirectory=`, `StateDirectory=`…

### config2py.scopes.SYSTEM_FOLDERS *= {'darwin': {'cache': '/Library/Caches/{app}', 'config': '/Library/Application Support/{app}/config', 'data': '/Library/Application Support/{app}/data', 'runtime': '/var/run/{app}', 'state': '/Library/Logs/{app}'}, 'linux': {'cache': '/var/cache/{app}', 'config': '/etc/{app}', 'data': '/var/lib/{app}', 'runtime': '/run/{app}', 'state': '/var/log/{app}'}}*

`{platform: {kind: path template}}`;
`{app}` is the app name. Windows’ root is `%PROGRAMDATA%` (see the function).

* **Type:**
  The system folder of each kind, by platform

### config2py.scopes.ensure_folder(folder, `*`, scope='user', env_override=None)

Create `folder` the way its scope calls for.

A per-user folder, or one an `env_override` names, is the user’s own: created 0700
(`secure_makedirs`). A project folder also gets its parent `.<app>` 0700 and a
`.gitignore` of `*`, so config and secrets seeded there are never committed. A
system folder is made as it is (a daemon’s folders are set up by its packaging or
by systemd, with the owner and mode it needs) and never re-tightened; refused, it
says how to get it made.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.scopes.override_base(env_override)

The folder `env_override` (an environment variable’s name) points at, if set.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.scopes.scoped_app_folder(app_name, folder_kind='data', `*`, scope='user', root=None, env_override=None, native=False, platform=None)

The folder of `app_name` for `folder_kind` under `scope` (see the module doc).

Nothing is created. `root` is required for `scope="project"`. `platform` is
for asking as another platform would answer (`sys.platform` by default).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# ai-agents.html.md

# For AI agents

`config2py` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `config2py-quickstart`

Use config2py to get configuration values and secrets into Python code: layered lookup (environment variables, then a local config folder, then an interactive prompt whose answer is saved), per-app config/data/cache/state folders that follow XDG and Windows conventions, JSON/INI/YAML/TOML files exposed as dicts that save on write, and extension-based codecs. Use when code needs an API key or setting “from the environment or a config file”, when prompting a user once for a value and remembering it, when deciding where an app should store its files, or when reading and writing config files as mappings. Triggers: config2py, config_getter, simple_config_getter, get_config, user_gettable, ask_user_for_input, get_app_folder, AppData, FileStore, JsonStore, ConfigStore, ConfigReader, decode_by_extension.

```bash
gh skill install i2mint/config2py config2py-quickstart --agent claude-code
```

Source: [`config2py/data/skills/config2py-quickstart`](https://github.com/i2mint/config2py/tree/HEAD/config2py/data/skills/config2py-quickstart) (bundled with the pip package).

### `app-folders`

Decide where a Python package keeps its config, data, state and cache folders, by deployment shape (per-user app, system daemon, project-local, caller-chosen), and whether to use platformdirs directly or config2py’s AppData. Use when asked “where should this package put its files”, “config dir”, “data dir”, “log dir”, “platformdirs”, “XDG”, or when setting up an app folder for a package.

```bash
gh skill install i2mint/config2py app-folders --agent claude-code
```

Source: [`skills/app-folders`](https://github.com/i2mint/config2py/tree/HEAD/skills/app-folders).

### `config2py-dev`

Work on the config2py codebase itself: module map, how to run the tests the way CI does (doctests included), the dependents gate before changing a default, the docs-examples test that runs README and skill snippets, the release flow (merging to master publishes to PyPI), and the invariants and open design issues to read before “fixing” something. Use when contributing to, reviewing, debugging or releasing config2py (i2mint/config2py), or when a change touches get_config, simple_config_getter, ask_user_for_input, app folders or any public default.

```bash
gh skill install i2mint/config2py config2py-dev --agent claude-code
```

Source: [`skills/config2py-dev`](https://github.com/i2mint/config2py/tree/HEAD/skills/config2py-dev).

The bundled skills are also on disk after `pip install config2py`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Instruction files

Files agents read before working in this repository.

- [`.claude/CLAUDE.md`](https://github.com/i2mint/config2py/tree/HEAD/.claude/CLAUDE.md): read by Claude Code

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://i2mint.github.io/config2py/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`config2py.md`](https://i2mint.github.io/config2py/config2py.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://i2mint.github.io/config2py/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-24 02:30 UTC** from commit df19d16 on branch master, for **config2py 0.1.92** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | df19d16790a9ea12d38af9f0fc31c632827dc323 |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/config2py      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/config2py                                                              |
| Run          | 51491861492                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | df19d16790a9ea12d38af9f0fc31c632827dc323 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme pydata_sphinx_theme) |
| accent        | #723e8a                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.1.92, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/i2mint/config2py && cd config2py
git checkout df19d16790a9ea12d38af9f0fc31c632827dc323
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


