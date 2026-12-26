"""Module for modifying the source code of functions at runtime.

This is adapted from Patchy (https://github.com/adamchainz/patchy), distributed under the following license.

MIT License

Copyright (c) 2017 Adam Johnson

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
import __future__
import ast
import inspect
import os
from functools import lru_cache, wraps
from textwrap import dedent
from weakref import WeakKeyDictionary


__all__ = ["get_source", "is_definition", "patch", "set_source", "temp_patch", "unpatch"]


FEATURES = 0
for _name in __future__.all_feature_names:
    FEATURES |= getattr(__future__, _name).compiler_flag
# source of the functions that were modified, as 'inspect' would still give the original one
_sources = WeakKeyDictionary()


def _real(func):
    """ Get the underlying function of a method. """
    return func.__func__ if inspect.ismethod(func) else func


def get_source(func):
    """ Get the current source code of a function. """
    try:
        return _sources[_real(func)]
    except KeyError:
        return dedent(inspect.getsource(func))


def is_definition(source, name):
    """ Check whether the given source code is the definition of the function with the given name. """
    try:
        body = ast.parse(dedent(source)).body
    except SyntaxError:
        return False
    return len(body) == 1 and isinstance(body[0], (ast.FunctionDef, ast.AsyncFunctionDef)) and body[0].name == name


def set_source(func, source):
    """ Replace the source code of a function.
    
    :param func:   function object to be modified
    :param source: new definition of the function
    """
    source, real, name = dedent(source), _real(func), func.__name__
    flags, freevars = real.__code__.co_flags & FEATURES, func.__code__.co_freevars
    _compile = lambda code, extra=0: compile(code, "<tinyscript>", "exec", flags=flags | extra, dont_inherit=True)
    definition = next(iter(_compile(source, ast.PyCF_ONLY_AST).body), None)
    if not isinstance(definition, (ast.FunctionDef, ast.AsyncFunctionDef)) or definition.name != name:
        raise ValueError(f"The new code is not a definition of function '{name}'")
    # the new code object must have the same free variables as the original one, hence:
    #  - it is defined in a wrapper that holds these variables
    #  - statements using these variables are appended, in case the new code does not use them anymore
    definition.body.extend(ast.parse("\n".join(freevars)).body)
    # for a method, it is defined in a class with the same name so that private names are mangled the same way
    parts = func.__qualname__.split(".")
    cls = parts[-2] if len(parts) > 1 and parts[-2] != "<locals>" else None
    wrapper = ["def __wrapper__():"] + [f"    {v} = object()" for v in freevars]
    if (cls or name) not in freevars:
        wrapper.append(f"    global {cls or name}")
    wrapper += [f"    class {cls}:", "        pass", f"    return {cls}.{name}"] if cls else \
               ["    pass", f"    return {name}"]
    tree = _compile("\n".join(wrapper), ast.PyCF_ONLY_AST)
    if cls:
        tree.body[0].body[-2].body[0] = definition
    else:
        tree.body[0].body[-2] = definition
    namespace = {}
    exec(_compile(tree), dict(func.__globals__), namespace)
    real.__code__ = _real(namespace['__wrapper__']()).__code__
    _sources[real] = source


@lru_cache(maxsize=100)
def _apply(source, patch_text, reverse, name):
    """ Apply a patch to some source code with the 'patch' command. """
    from subprocess import run
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(prefix="tinyscript-patch") as folder:
        src, diff = os.path.join(folder, "source.py"), os.path.join(folder, "source.patch")
        for path, content in [(src, source), (diff, patch_text.rstrip("\n") + "\n")]:
            # keep the same line endings on every platform ; 'patch' fails on Windows if they are converted to CRLF
            with open(path, 'w', encoding="utf-8", newline="\n") as f:
                f.write(content)
        p = run(["patch", "--force"] + ["--reverse"] * reverse + [src, diff], capture_output=True, text=True)
        if p.returncode != 0:
            raise ValueError(f"Could not {['apply the patch to', 'unapply the patch from'][reverse]} '{name}':\n"
                             f"{p.stdout}\n{p.stderr}\nThe code to patch was:\n{source}\nThe patch was:\n{patch_text}")
        with open(src, encoding="utf-8") as f:
            return f.read()


def _patch(func, patch_text, reverse=False):
    if isinstance(func, str):
        from pkgutil import resolve_name
        func = resolve_name(func)
    set_source(func, _apply(get_source(func), dedent(patch_text), reverse, func.__name__))


def patch(func, patch_text):
    """ Apply a patch to a function.
    
    :param func:       function object or its dotted path
    :param patch_text: text of the patch (unified diff)
    """
    _patch(func, patch_text)


def unpatch(func, patch_text):
    """ Revert a patch previously applied to a function.
    
    :param func:       function object or its dotted path
    :param patch_text: text of the patch (unified diff)
    """
    _patch(func, patch_text, True)


class temp_patch:
    """ Context manager (also usable as a decorator) for temporarily applying a patch to a function.
    
    :param func:       function object or its dotted path
    :param patch_text: text of the patch (unified diff)
    """
    def __init__(self, func, patch_text):
        self.func, self.patch_text = func, patch_text
    
    def __enter__(self):
        patch(self.func, self.patch_text)
    
    def __exit__(self, *args):
        unpatch(self.func, self.patch_text)
    
    def __call__(self, f):
        @wraps(f)
        def _wrapper(*args, **kwargs):
            with self:
                return f(*args, **kwargs)
        return _wrapper
