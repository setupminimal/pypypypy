#!/usr/bin/env pypy

from __future__ import print_function
import sys
import os
import shutil
import tempfile

template = r"""
import py

import os, sys
from os.path import join

import pypy
from pypy.interpreter import gateway
from pypy.interpreter.error import OperationError
from pypy.tool.ann_override import PyPyAnnotatorPolicy
from rpython.config.config import to_optparse, make_dict, SUPPRESS_USAGE
from rpython.config.config import ConflictConfigError
from pypy.tool.option import make_objspace
from pypy import pypydir
from rpython.rlib import rthread
from pypy.module.thread import os_thread


def unhexify(s):
    out = ""
    while s:
        cs = s[:2]
        s = s[2:]
        out += chr(int(cs, 16))
    return out


def debug(msg):
    try:
        os.write(2, "debug: " + msg + "\n")
    except OSError:
        pass  # bah, no working stderr :-(


def create_entry_point(space, w_dict):
    w_entry_point = space.getitem(w_dict, space.newtext("entry_point"))
    w_run_toplevel = space.getitem(w_dict, space.newtext("run_toplevel"))
    w_initstdio = space.getitem(w_dict, space.newtext("initstdio"))
    withjit = space.config.objspace.usemodules.pypyjit
    hashfunc = space.config.objspace.hash

    def entry_point(argv):
        # TODO include real argv in argv of compiled script
        try:
            try:
                space.startup()

                argv_wd = []
                for arg in argv[1:]:
                    argv_wd.append(space.newtext(arg))

                source = unhexify("HEXIFIED_SOURCE")
                w_script = space.newtext(source)
                w_executable = space.newtext("compiled-out")
                w_argv = space.newlist([space.newtext("-c"), w_script] + argv_wd)
                w_exitcode = space.call_function(w_entry_point, w_executable, w_argv)
                exitcode = space.int_w(w_exitcode)
            except OperationError as e:
                debug("OperationError:")
                debug(" operror-type: " + e.w_type.getname(space))
                debug(
                    " operror-value: " + space.text_w(space.str(e.get_w_value(space)))
                )
                return 1
        finally:
            try:
                space.finish()
            except OperationError as e:
                debug("OperationError:")
                debug(" operror-type: " + e.w_type.getname(space))
                debug(
                    " operror-value: " + space.text_w(space.str(e.get_w_value(space)))
                )
                return 1
        return exitcode

    return entry_point, get_additional_entrypoints(space, w_initstdio)


def get_additional_entrypoints(space, w_initstdio):
    # register the minimal equivalent of running a small piece of code. This
    # should be used as sparsely as possible, just to register callbacks
    from rpython.rlib.entrypoint import entrypoint_highlevel
    from rpython.rtyper.lltypesystem import rffi, lltype

    @entrypoint_highlevel("main", [rffi.CCHARP, rffi.INT], c_name="pypy_setup_home")
    def pypy_setup_home(ll_home, verbose):
        raise Exception("Could not")

    @entrypoint_highlevel("main", [rffi.CCHARP], c_name="pypy_execute_source")
    def pypy_execute_source(ll_source):
        return pypy_execute_source_ptr(ll_source, 0)

    @entrypoint_highlevel(
        "main", [rffi.CCHARP, lltype.Signed], c_name="pypy_execute_source_ptr"
    )
    def pypy_execute_source_ptr(ll_source, ll_ptr):
        source = rffi.charp2str(ll_source)
        res = _pypy_execute_source(source, ll_ptr)
        return rffi.cast(rffi.INT, res)

    @entrypoint_highlevel("main", [], c_name="pypy_init_threads")
    def pypy_init_threads():
        raise Exception("No threads")

    @entrypoint_highlevel("main", [], c_name="pypy_thread_attach")
    def pypy_thread_attach():
        raise Exception("No threads")

    def _pypy_execute_source(source, c_argument):
        try:
            w_globals = space.newdict(module=True)
            space.setitem(
                w_globals,
                space.newtext("__builtins__"),
                space.builtin_modules["__builtin__"],
            )
            space.setitem(
                w_globals, space.newtext("c_argument"), space.newint(c_argument)
            )
            space.appexec(
                [space.newtext(source), w_globals],
                '''(src, glob):
                import sys
                stmt = compile(src, 'c callback', 'exec')
                if not hasattr(sys, '_pypy_execute_source'):
                    sys._pypy_execute_source = []
                sys._pypy_execute_source.append(glob)
                exec stmt in glob
            ''',
            )
        except OperationError as e:
            debug("OperationError:")
            debug(" operror-type: " + e.w_type.getname(space))
            debug(" operror-value: " + space.text_w(space.str(e.get_w_value(space))))
            return -1
        return 0

    return {
        "pypy_execute_source": pypy_execute_source,
        "pypy_execute_source_ptr": pypy_execute_source_ptr,
        "pypy_init_threads": pypy_init_threads,
        "pypy_thread_attach": pypy_thread_attach,
        "pypy_setup_home": pypy_setup_home,
    }


class PyPyTarget(object):
    space = None

    def get_additional_config_options(self):
        from pypy.config.pypyoption import pypy_optiondescription

        return pypy_optiondescription

    def target(self, driver, args):
        driver.exe_name = "OUTPUT_NAME"

        config = driver.config

        from pypy.config.pypyoption import enable_allworkingmodules

        # TODO: check if allworkingmodules is really needed
        # (May be able to specialize set of compiled modules based on what is needed by target program)
        enable_allworkingmodules(config)
        config.translation.suggest(check_str_without_nul=True)
        config.translation.output = "OUTPUT_NAME"
        config.translation.suggest(shared=False)
        config.translation.backendopt.suggest(remove_asserts=True)
        # TODO: investigate/justify thread/continuation settings
        config.translation.thread = True
        config.translation.continuation = True
        config.translation.lto = True
        config.translating = True

        import translate

        translate.log_config(config.objspace, "PyPy config object")

        # obscure hack to stuff the translation options into the translated PyPy
        from pypy.module.sys.moduledef import Module as SysModule

        options = make_dict(config)
        wrapstr = "space.wrap(%r)" % (options)  # import time
        SysModule.interpleveldefs["pypy_translation_info"] = wrapstr

        return self.get_entry_point(config)

    def get_gchooks(self):
        from pypy.module.gc.hook import LowLevelGcHooks

        return self.space.fromcache(LowLevelGcHooks)

    def get_entry_point(self, config):
        self.space = make_objspace(config)

        # manually imports app_main.py
        filename = join(pypydir, "interpreter", "app_main.py")
        app = gateway.applevel(open(filename).read(), "app_main.py", "app_main")
        app.hidden_applevel = False
        w_dict = app.getwdict(self.space)
        entry_point, _ = create_entry_point(self.space, w_dict)

        return entry_point, None, PyPyAnnotatorPolicy(self.space)

    def interface(self, ns):
        for name in [
            "target",
            "get_additional_config_options",
        ]:
            ns[name] = getattr(self, name)
        ns["get_gchooks"] = self.get_gchooks


PyPyTarget().interface(globals())

"""


def hexify(s):
    digits = "0123456789ABCDEF"
    out = ""
    for c in s:
        hi = ord(c) // 16
        lo = ord(c) % 16
        out += digits[hi] + digits[lo]
    return out


def compyle(source, out_name):
    # rpython's own build/session state (udir) already lives under the OS
    # temp dir and is isolated per-process, but it hardcodes the *name* of
    # the target script it loads, so concurrent invocations sharing a
    # directory would otherwise clobber each other's target script. Giving
    # each invocation its own temp directory for that script fixes this.
    #
    # Note: rpython's create_exe() always drops the compiled binary at
    # ./<out_name> relative to the actual cwd, ignoring any directory
    # component we might pass, so we must not os.chdir() here.
    tmpdir = tempfile.mkdtemp(prefix="compyle-")
    try:
        target = os.path.join(tmpdir, "target.py")
        with open(target, "w") as f:
            print("Encoding")
            hxs = hexify(source)
            print("Templating")
            tr = template.replace("HEXIFIED_SOURCE", hxs)
            tr = tr.replace("OUTPUT_NAME", out_name)
            print("Writing")
            f.write(
                tr
            )

        print("Compiling")
        # TODO: investigate --opt=size and --opt=jit as alternatives
        os.system(
            'pypy ./pypy/rpython/bin/rpython --opt=2 "%s"' % target[: -len(".py")]
        )
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Please supply the name of the script to compile")
        sys.exit(1)

    to_compile = sys.argv[1]
    out_name = os.path.splitext(os.path.basename(to_compile))[0]

    with open(to_compile, "r") as f:
        source = f.read()

    compyle(source, out_name)
