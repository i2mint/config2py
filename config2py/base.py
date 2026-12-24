"""
Base for getting configs from various sources and formats
"""

import sys
from collections import ChainMap
from typing import (
    Type,
    Tuple,
    KT,
    VT,
    Any,
    Protocol,
    Union,
    runtime_checkable,
    Optional,
)
from collections.abc import Callable, Iterable, MutableMapping
from dataclasses import dataclass
from functools import lru_cache, partial

from config2py.util import always_true, ask_user_for_input, no_default, not_found
from config2py.errors import ConfigNotFound, UserInputUnavailable

Exceptions = tuple[type[Exception], ...]

#: The exceptions that mean "this source has no value for the key": the default
#: ``config_not_found_exceptions``. Any other error raised by a callable source (a
#: network blip, a bug, a missing import, rejected credentials) propagates instead of
#: silently falling through to the next, possibly less trusted, source (issue #25).
DFLT_CONFIG_NOT_FOUND_EXCEPTIONS: Exceptions = (
    KeyError,
    LookupError,
    FileNotFoundError,
    ConfigNotFound,
)

#: What the user-prompt source (``user_gettable``) treats as "not found": the lookup
#: errors, plus ``EOFError``, which ``input()`` raises when there is no one to ask
#: (stdin closed or at end of file: cron, CI, a subprocess). So a prompt that cannot
#: be answered falls through to ``get_config``'s ``default`` instead of crashing.
DFLT_USER_PROMPT_NOT_FOUND_EXCEPTIONS: Exceptions = DFLT_CONFIG_NOT_FOUND_EXCEPTIONS + (
    EOFError,
)

#: The default before config2py 0.1.80: *any* exception from a callable source means
#: "not found". Pass it as ``config_not_found_exceptions`` to keep falling through on
#: every error.
LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS: Exceptions = (Exception,)


@runtime_checkable
class GettableContainer(Protocol):
    """``Containers`` that are "gettable"".

    By "gettable", we mean that we can fetch an element from ``obj`` with brackets:
    ``obj[k]``. That is, ``obj`` has a ``__getitem__`` method.
    A ``Container`` means that ``obj`` has a ``__contains__`` method, i.e. the
    expression ``k in obj`` is valid.

    >>> isinstance(3, GettableContainer)  # 3 is not Gettable (can't do 3[...])
    False

    But ``dict``, ``list``, and ``str`` are GettableContainer:

    >>> isinstance([1, 2, 3], GettableContainer)
    True
    >>> isinstance({'foo': 'bar'}, GettableContainer)
    True
    >>> isinstance('foo', GettableContainer)
    True

    Note that so are their types:

    >>> all(isinstance(c, GettableContainer) for c in (list, dict, str))
    True

    But `set` is not a ``GettableContainer``.

    >>> myset = {1, 2, 3}
    >>> isinstance(myset, GettableContainer)
    False

    This is because a ``set`` is a ``Container``, but it is not gettable:

    >>> 4 in myset  # set is a container
    False
    >>> myset[4]  # ... but not gettable
    Traceback (most recent call last):
    ...
    TypeError: 'set' object is not subscriptable

    """

    def __getitem__(self, k: KT) -> VT:
        """Return the value stored under ``k``."""
        pass

    def __contains__(self, k: KT) -> bool:
        """Return whether ``k`` is a key (that is, whether getting it succeeds)."""
        pass


Getter = Callable[[KT], VT]
Sources = Iterable[Union[GettableContainer, Getter]]
GetConfigEgress = Callable[[KT, VT], VT]


def is_not_none_nor_empty(x: object) -> bool:
    """True unless ``x`` is ``None`` or the empty string.

    >>> is_not_none_nor_empty(None)
    False
    >>> is_not_none_nor_empty('')
    False
    >>> is_not_none_nor_empty('a')
    True
    >>> is_not_none_nor_empty(0)
    True
    """
    if isinstance(x, str):
        return x != ""
    else:
        return x is not None


def get_config(
    key: KT = None,
    sources: Sources = None,
    *,
    default: VT = no_default,
    egress: GetConfigEgress | None = None,
    val_is_valid: Callable[[VT], bool] | None = always_true,
    config_not_found_exceptions: Exceptions = DFLT_CONFIG_NOT_FOUND_EXCEPTIONS,
):
    """Get a config value from a list of sources

    A source can be a function or a ``GettableContainer``.
    (A ``GettableContainer`` is anything that can be indexed with brackets: ``obj[k]``,
    like ``dict``, ``list``, ``str``, etc..).

    Let's take two sources: a ``dict`` and a ``Callable``.

    >>> def func(k):
    ...     if k == 'foo':
    ...         return 'quux'
    ...     elif k == 'green':
    ...         return 'eggs'
    ...     else:
    ...         raise KeyError(k)
    >>> dict_ = {'foo': 'bar', 'baz': 'qux'}
    >>> sources = [func, dict_]


    See that ``get_config`` go through the sources in the order they were listed,
    and returns the first value it finds (or manages to compute) for the key:

    ``get_config`` finds ``'foo'`` in the very first source (``func``):

    >>> get_config('foo', sources)
    'quux'

    But ``baz`` makes ``func`` raise an error, so it goes to the next source: ``dict_``.
    There, it finds ``'baz'`` and returns its value:

    >>> get_config('baz', sources)
    'qux'

    On the other hand, no one manages to find a config value for ``'no_a_key'``, so
    ``get_config`` raises an error:

    >>> get_config('no_a_key', sources)
    Traceback (most recent call last):
    ...
    config2py.errors.ConfigNotFound: Could not find config for key: no_a_key

    But if you provide a default value, it will return that instead:

    >>> get_config('no_a_key', sources, default='default')
    'default'

    You can also provide a function that will be called on the value before it is
    returned. This is useful if you want to do some post-processing on the value,
    or if you want to make sure that the value is of a certain type:

    This "search the next source if the previous one fails" behavior only applies to
    errors that mean "not found": the ``config_not_found_exceptions`` argument, which
    defaults to ``DFLT_CONFIG_NOT_FOUND_EXCEPTIONS`` (``KeyError``, ``LookupError``,
    ``FileNotFoundError``, ``ConfigNotFound``). Any other error raised by a callable
    source (a network blip, a bug, a missing import, rejected credentials) propagates,
    rather than being hidden by a silent move to the next, possibly less trusted,
    source:

    >>> def flaky(k):
    ...     raise RuntimeError("network blip")
    >>> get_config('foo', [flaky, dict_])
    Traceback (most recent call last):
    ...
    RuntimeError: network blip

    Pass ``config_not_found_exceptions=LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS`` (that is,
    ``(Exception,)``, the default before config2py 0.1.80) to fall through on any
    error (see https://github.com/i2mint/config2py/issues/25):

    >>> get_config('foo', [flaky, dict_],
    ...            config_not_found_exceptions=LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS)
    'bar'

    Further, your sources may return a value, but not one that you consider valid:
    For example, a sentinel like ``None``. In this case you may want the search to
    continue. This is what the ``val_is_valid`` argument is for. It is a function
    that takes a value and returns a boolean. If it returns ``False``, the search
    will continue. If it returns ``True``, the search will stop and the value will
    be returned. The check applies to every source, functions and containers alike (if
    it raises a ``KeyError``, that counts as ``False``; any other error propagates):

    >>> get_config('foo', [{'foo': ''}, {'foo': 'bar'}], val_is_valid=bool)
    'bar'

    Each function in ``sources`` is called at most once per lookup, so a source that
    asks the user, or fetches over the network, does so once.

    Finally, we have ``egress : Callable[[KT, TT], VT]``.
    This is a function that takes a key and a value, and
    returns a value. It is called after the value has been found, and its return
    value is the one that is returned by ``get_config``. This is useful if you want
    to do some post-processing on the value, or before you return the value, or if you
    want to do some caching.

    >>> config_store = dict()
    >>> def store_before_returning(k, v):
    ...    config_store[k] = v
    ...    return v
    >>> get_config('foo', sources, egress=store_before_returning)
    'quux'
    >>> config_store
    {'foo': 'quux'}

    Note that a source can be a callable or a ``GettableContainer`` (most of the
    time, a ``Mapping`` (e.g. ``dict``)).
    Here, you should be compelled to use the resources of ``dol``
    (https://pypi.org/project/dol/) which will allow you to make ``Mapping`` objects
    for all sorts of data sources.

    For more info, see: https://github.com/i2mint/config2py/issues/4

    """
    if key is None and sources is not None:
        get_config_ = partial(
            get_config,
            sources=sources,
            default=default,
            egress=egress,
            val_is_valid=val_is_valid,
            config_not_found_exceptions=config_not_found_exceptions,
        )
        get_config_.sources = sources
        return get_config_
    # A list, so that an unusable source is reported even if an earlier one has the key
    containers = list(
        gettable_containers(sources, val_is_valid, config_not_found_exceptions)
    )
    value = _first_value(key, containers, default=not_found)
    if value is not_found:
        if default is no_default:
            raise ConfigNotFound(f"Could not find config for key: {key}")
        else:
            value = default
    if egress is not None:
        return egress(key, value)
    else:
        return value


# TODO: add/enable an __iter__ method if the function's first arg is annotated with
#  an Enum or Literal?
@dataclass
class FuncBasedGettableContainer:
    """A class that wraps a ``Callable[[KT], VT]`` function so it has a (partial)
    Mapping[KT, TT] interface. It is "partial" in the sense that it only implements
    ``__getitem__``, raise a ``KeyError`` when a key can't be computed.
    This is the standard for ``Mapping`` types, which enables us to use the
    ``FuncBasedGettable`` in a ``collections.ChainMap`` to catch the error and move on
    to the next source.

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

    Observe below that though the ``getter`` function raises a ``LookupError``, the
    ``FuncBasedGettableContainer`` raises a ``KeyError``, to conform to the
    ``Mapping`` protocol.

    >>> gc['no_a_key']
    Traceback (most recent call last):
    ...
    KeyError: 'no_a_key'

    The ``KeyError`` message is just the key: neither the upstream exception text nor
    the rejected value is interpolated into it, since getters commonly wrap credential
    checks and these errors commonly end up in logs. The upstream exception is still
    available, through the standard exception chain:

    >>> try:
    ...     gc['no_a_key']
    ... except KeyError as e:
    ...     print(type(e.__cause__).__name__, e.__cause__, sep=': ')
    LookupError: I don't handle that: no_a_key

    Note that by default, ``FuncBasedGettableContainer`` only turns the "not found"
    exceptions of ``DFLT_CONFIG_NOT_FOUND_EXCEPTIONS`` into a ``KeyError``; any other
    error the getter raises propagates. Pass ``config_not_found_exceptions`` to choose
    a different set (``LEGACY_CONFIG_NOT_FOUND_EXCEPTIONS``, i.e. ``(Exception,)``,
    catches everything).

    Note as well that you can specify a ``val_is_valid`` function that will be used to
    check the value returned by the ``getter`` function. If the value is not valid, a
    ``KeyError`` will also be raised.
    This is useful, for example, when you have a function that returns a sentinel like
    ``None`` instead of raising an exception, but you want to treat that as a
    ``KeyError``.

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

    """

    getter: Callable[[KT], VT]
    val_is_valid: Callable[[VT], bool] = always_true
    config_not_found_exceptions: Exceptions = DFLT_CONFIG_NOT_FOUND_EXCEPTIONS
    cache_getter = False

    def __post_init__(self) -> None:
        """Set up the (optional) cache after the dataclass fields are assigned."""
        if self.cache_getter:
            # Note: The only purpose of the cache is to avoid calling the getter function
            # twice when doing a ``in`` check before doing a ``[]`` lookup, for instance,
            # in a``collections.ChainMap``.
            # But this caching can lead to unexpected behavior if the getter function
            # has side effects, or if the value it returns changes over time.
            self.getter = lru_cache(maxsize=1)(self.getter)

    def __getitem__(self, k: KT) -> VT:
        """Return the value stored under ``k``."""
        try:
            v = self.getter(k)
        except self.config_not_found_exceptions as e:
            # Note: The upstream exception text is deliberately NOT interpolated into
            # the message. Getters here often wrap credential validation, and SDKs
            # routinely echo the rejected secret back in their exception text
            # ("authentication failed for token sk-..."). These KeyErrors are caught
            # and logged by callers, so anything in the message ends up in logs.
            # The upstream exception remains reachable via ``__cause__``.
            # Errors *not* in ``config_not_found_exceptions`` are not caught, so they
            # propagate with their original text: a getter that may echo a secret
            # in a non-lookup error should catch and re-raise it itself.
            raise KeyError(k) from e
        if not self.val_is_valid(v):
            # Same reasoning: ``v`` is the *rejected* value, which is precisely the
            # thing that is often a secret (that's why it's being validated).
            raise KeyError(k)
        return v

    # TODO: Is this used to indicate that the getter couldn't find a key.
    def __contains__(self, k: KT) -> bool:
        """Return whether ``k`` is a key (that is, whether getting it succeeds)."""
        try:
            self[k]
        except KeyError:
            return False
        else:
            return True

    def __iter__(self):
        """Iterate over the keys."""
        raise TypeError(
            f"Iteration is NOT ACTUALLY implemented for {type(self).__name__}. "
            "The reason we still stuck it in the class is because python will "
            "automatically try to use __getitem__ on 0, 1, ... to iterate over the "
            "object, and we want to avoid that, since this would result in an obscure "
            "error message saying that the getter function can't be called on 0"
        )


@dataclass
class _CheckedContainer:
    """A view of ``source`` in which the keys whose value isn't valid don't exist.

    >>> c = _CheckedContainer({'a': 1, 'b': None}, lambda x: x is not None)
    >>> c['a'], 'b' in c, list(c)
    (1, False, ['a'])
    """

    source: GettableContainer
    val_is_valid: Callable[[VT], bool]

    def __getitem__(self, k: KT) -> VT:
        """Return the value stored under ``k``, if it is valid."""
        v = _get_item(self.source, k)
        if not self.val_is_valid(v):
            raise KeyError(k)  # no value in the message: see FuncBasedGettableContainer
        return v

    def __contains__(self, k: KT) -> bool:
        """Return whether ``k`` has a valid value."""
        try:
            self[k]
        except KeyError:
            return False
        else:
            return True

    def __iter__(self):
        """Iterate over the keys that have a valid value."""
        return (k for k in self.source if k in self)


def _get_item(container: GettableContainer, key: KT) -> VT:
    """``container[key]`` if ``key in container``, else a ``KeyError``.

    Containers that answer ``in`` by computing the value are only asked for the value,
    so that it's computed once. The others are asked ``in`` first, since not all of them
    raise a ``KeyError`` on a missing key (``list``), or leave the container unchanged
    (``defaultdict``).
    """
    computes_value_to_test_membership = isinstance(
        container, (FuncBasedGettableContainer, _CheckedContainer)
    )
    if computes_value_to_test_membership or key in container:
        return container[key]
    raise KeyError(key)


def _first_value(key: KT, containers: Iterable[GettableContainer], *, default: VT):
    """The value of ``key`` in the first container that has it, or ``default``.

    Like ``ChainMap(*containers).get(key, default)``, which looks a key up twice (once
    for ``in``, once for the value) in the container that has it.
    """
    for container in containers:
        try:
            return _get_item(container, key)
        except KeyError:
            continue
    return default


def gettable_containers(
    sources: Sources,
    val_is_valid: Callable[[VT], bool] | None = always_true,
    config_not_found_exceptions: Exceptions = DFLT_CONFIG_NOT_FOUND_EXCEPTIONS,
) -> Iterable[GettableContainer]:
    """Convert an iterable of sources into ``GettableContainers``.

    A value that ``val_is_valid`` rejects is treated as missing, whether it comes from a
    function or from a container (``None`` means no check).
    """
    if val_is_valid is None:
        val_is_valid = always_true
    for src in sources:
        if isinstance(src, GettableContainer):
            if val_is_valid is always_true:
                yield src
            else:
                yield _CheckedContainer(src, val_is_valid)
        elif isinstance(src, Callable):
            yield FuncBasedGettableContainer(
                src,
                val_is_valid=val_is_valid,
                config_not_found_exceptions=config_not_found_exceptions,
            )
        else:
            raise AssertionError(
                f"Source must be a Gettable or a Callable, not {type(src)}"
            )


def sources_chainmap(
    sources: Sources,
    val_is_valid: Callable[[VT], bool] | None = always_true,
    config_not_found_exceptions: Exceptions = DFLT_CONFIG_NOT_FOUND_EXCEPTIONS,
) -> ChainMap:
    """Create a ``ChainMap`` from a list of sources.

    The values that ``val_is_valid`` rejects are not in it:

    >>> chain = sources_chainmap([{'a': ''}, {'a': 1, 'b': ''}], val_is_valid=bool)
    >>> chain['a'], 'b' in chain
    (1, False)
    """
    return ChainMap(
        *gettable_containers(sources, val_is_valid, config_not_found_exceptions)
    )


KTSaver = Callable[[KT, VT], Any]
SaveTo = Optional[Union[MutableMapping, KTSaver]]


def _resolve_saver(save_to: SaveTo) -> Optional[KTSaver]:
    """Resolve a ``SaveTo`` specification into a ``(key, value)`` saver function.

    This is the single place where the ``SaveTo`` union is interpreted, so every
    function that accepts a ``save_to`` agrees on what it means.

    ``None`` means "don't save", and is passed through as such:

    >>> _resolve_saver(None) is None
    True

    Anything with a ``__setitem__`` (any ``MutableMapping``, but also the write-only
    stores that ``dol`` makes) saves through that ``__setitem__``:

    >>> d = {}
    >>> save = _resolve_saver(d)
    >>> save('some_key', 'some_value')
    >>> d
    {'some_key': 'some_value'}

    A callable is used as the saver itself:

    >>> saved = []
    >>> save = _resolve_saver(lambda k, v: saved.append((k, v)))
    >>> save('some_key', 'some_value')
    >>> saved
    [('some_key', 'some_value')]

    Resolution is idempotent, so an already-resolved saver can be passed around
    (and re-resolved) freely:

    >>> _resolve_saver(save) is save
    True

    Anything else is an error, named as such instead of failing obscurely (or
    silently dropping the value) at save time:

    >>> _resolve_saver(42)  # doctest: +ELLIPSIS
    Traceback (most recent call last):
    ...
    TypeError: save_to must be None, a MutableMapping ... Got type: int

    """
    if save_to is None:
        return None
    elif hasattr(save_to, "__setitem__"):
        # Note: We test for ``__setitem__`` rather than ``isinstance(.., MutableMapping)``
        # so that write-only stores (which don't implement the full MutableMapping
        # interface) keep working. Mappings win over callables when an object is both.
        return save_to.__setitem__
    elif callable(save_to):
        return save_to
    else:
        raise TypeError(
            "save_to must be None, a MutableMapping (or anything with a __setitem__), "
            "or a callable taking (key, value). "
            f"Got type: {type(save_to).__name__}"
        )


def is_not_empty(val: object) -> bool:
    """True unless ``val`` is ``None`` or the empty string.

    >>> is_not_empty(None)
    False
    >>> is_not_empty('')
    False
    >>> is_not_empty('a')
    True
    >>> is_not_empty(0)
    True
    """
    if isinstance(val, str):
        return val != ""
    else:
        return val is not None


def ask_user_for_key(
    key=None,
    *,
    prompt_template: str = "Enter a value for {}: ",
    save_to: SaveTo = None,
    save_condition: Callable[[object], bool] = is_not_empty,
    user_asker: Callable[[str], str] = ask_user_for_input,
    egress: Callable | None = None,
):
    """Ask the user for the value of ``key``, optionally saving it.

    :param key: The key to ask the user for. If ``None``, a "curried" version of
        ``ask_user_for_key`` is returned, so you can specify the key later.
    :param prompt_template: A template string to prompt the user with. It should
        contain a placeholder for the key, e.g. ``"Enter a value for {}: "``.
    :param save_to: Where to save the user's response: a ``MutableMapping`` (or
        anything with a ``__setitem__``), or a ``(key, value)`` saver function.
        If ``None``, the response is not saved. See ``_resolve_saver``.
    :param save_condition: A function of the value, deciding whether to save it.
    :param user_asker: A function that takes a prompt string and returns the user's
        response.
    :param egress: A ``(key, value)`` function to apply to the user's response before
        returning (and saving) it.

    The value can be saved to any ``MutableMapping``:

    >>> store = {}
    >>> ask_user_for_key('some_key', save_to=store, user_asker=lambda prompt: 'val')
    'val'
    >>> store
    {'some_key': 'val'}

    ... or to a ``(key, value)`` function, when saving isn't a simple write:

    >>> saved = []
    >>> ask_user_for_key(
    ...     'some_key',
    ...     save_to=lambda k, v: saved.append((k, v)),
    ...     user_asker=lambda prompt: 'val',
    ... )
    'val'
    >>> saved
    [('some_key', 'val')]

    """
    # Note: We resolve ``save_to`` up front (and carry the resolved saver into the
    # curried form) so that an unusable ``save_to`` is reported when it's specified,
    # not after the user has already typed a value we then can't save.
    saver = _resolve_saver(save_to)
    if key is None:
        return partial(
            ask_user_for_key,
            prompt_template=prompt_template,
            save_to=saver,
            save_condition=save_condition,
            user_asker=user_asker,
            egress=egress,
        )
    val = user_asker(prompt_template.format(key))
    if isinstance(egress, Callable):
        val = egress(key, val)
    if saver is not None and save_condition(val):
        saver(key, val)
    return val


@dataclass
class _SavingGettableContainer(FuncBasedGettableContainer):
    """A ``FuncBasedGettableContainer`` that saves the (non-empty) values it accepts."""

    saver: KTSaver | None = None

    def __getitem__(self, k: KT) -> VT:
        """Return the value computed for ``k``, saved if it is valid and not empty."""
        v = super().__getitem__(k)
        if self.saver is not None and is_not_empty(v):
            try:
                self.saver(k, v)
            except self.config_not_found_exceptions as e:
                raise KeyError(k) from e
        return v


def user_gettable(
    save_to: SaveTo = None,
    *,
    prompt_template: str = "Enter a value for {}: ",
    egress: Callable | None = None,
    user_asker: Callable[[str], str] = ask_user_for_input,
    val_is_valid: Callable[[VT], bool] = is_not_empty,
    config_not_found_exceptions: Exceptions = DFLT_USER_PROMPT_NOT_FOUND_EXCEPTIONS,
):
    """
    Create a ``GettableContainer`` that asks the user for a value, optionally saving it.

    Args:
        save_to: Where to save the user's response: a ``MutableMapping`` (or
            anything with a ``__setitem__``), or a ``(key, value)`` saver function.
            If ``None``, the user's response is not saved. An empty response, or one
            that ``val_is_valid`` rejects, is never saved.
        prompt_template: A template string to prompt the user with. It should
            contain a placeholder for the key, e.g. ``"Enter a value for {}: "``.
        egress: A function to apply to the user's response before returning it.
            This can be used to validate the response, for example.
        user_asker: A function that asks the user for input. It should take a
            prompt string and return the user's response.
        val_is_valid: A function that takes a value (the output of ``egress``, if
            given) and returns a boolean. If it returns ``False``, the key is treated
            as not found (a ``KeyError`` here, the next source or the ``default`` in
            ``get_config``). The user is not asked again until the next lookup.
            Note that a ``val_is_valid`` given to ``get_config`` does not decide what
            is saved here: give it to both.
        config_not_found_exceptions: The exceptions that mean "the user gave no
            value": the key is then treated as not found, and ``get_config`` moves
            on (or returns its ``default``). Defaults to
            ``DFLT_USER_PROMPT_NOT_FOUND_EXCEPTIONS``: the lookup errors plus
            ``EOFError``. Any other error (from ``egress`` validation, say)
            propagates, with its own text.

    When nobody can answer the prompt, the key is "not found" too: an ``EOFError``
    or ``OSError`` raised by ``user_asker`` (stdin at end of file, unreadable, or
    captured by pytest), or a ``RuntimeError`` while ``sys.stdin`` is ``None``
    (stdin closed), is re-raised as ``UserInputUnavailable``, a ``ConfigNotFound``.

    Returns:
        A ``GettableContainer`` that asks the user for a value, optionally saving it.

    Example:

        >>> s = user_gettable()
        >>> v = s['SOME_KEY']  # doctest: +SKIP
        'SOME_VAL'

        This will trigger a prompt for the user to enter the value of ``SOME_KEY``.
        When they do (say they entered 'SOME_VAL') it will return that value.

        And if you specify a save_to store (usually a persistent MutableMapping made
        with the ``dol`` package) then it will save the value to that store for
        future use.

        >>> d = dict(some='store')
        >>> s = user_gettable(save_to=d)
        >>> s['SOME_KEY']  # doctest: +SKIP
        'SOME_VAL'
        >>> d  # doctest: +SKIP
        {'some': 'store', 'SOME_KEY': 'SOME_VAL'}

        When saving isn't a simple write (say you need to encrypt, or write to two
        places), ``save_to`` can be a ``(key, value)`` function instead:

        >>> saved = []
        >>> s = user_gettable(
        ...     save_to=lambda k, v: saved.append((k, v)),
        ...     user_asker=lambda prompt: 'SOME_VAL',
        ... )
        >>> s['SOME_KEY']
        'SOME_VAL'
        >>> saved
        [('SOME_KEY', 'SOME_VAL')]

    """

    def asker_or_unavailable(prompt: str) -> str:
        try:
            return user_asker(prompt)
        except (EOFError, OSError, RuntimeError) as error:
            if isinstance(error, RuntimeError) and sys.stdin is not None:
                raise  # a real error, not a missing stdin
            raise UserInputUnavailable(
                f"Nobody to ask for a value ({type(error).__name__})"
            ) from error

    getter = ask_user_for_key(
        prompt_template=prompt_template,
        user_asker=asker_or_unavailable,
        egress=egress,
    )
    return _SavingGettableContainer(
        getter,
        val_is_valid=val_is_valid,
        config_not_found_exceptions=config_not_found_exceptions,
        saver=_resolve_saver(save_to),
    )
