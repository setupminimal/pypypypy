#!/usr/bin/env pypy

# pypypypy: bundle-pypy

import sys
import os

# Either we're running in the build environment
# where pypy is checked out,
# or we're running self-hosted, and the containing
# version of us has already unzipped the bundled
# version.
sys.path.insert(0, 'pypy')

import py

import tempfile, shutil
import zipfile

import random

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

def debug(msg):
    try:
        os.write(2, "debug: " + msg + '\n')
    except OSError:
        pass     # bah, no working stderr :-(

def debug_end(msg):
    os.write(2, "DEBUG: " + str(msg) + '\\n')
    os.execve('/bin/sh', ['/bin/sh'], {})

def delete_dir(dir):
    for dirpath, dirnames, filenames in os.walk(dir, topdown=False):
        for file in filenames:
            os.remove(os.path.join(dirpath, file))
        for directory in dirnames:
            os.rmdir(os.path.join(dirpath, directory))

    os.rmdir(dir)

def hexify(s):
    digits = "0123456789ABCDEF"
    out = ''
    for c in s:
        hi = ord(c) / 16
        lo = ord(c) % 16
        out += digits[hi] + digits[lo]
    return out

# __________  Entry point  __________
def create_entry_point(space, w_dict):
    w_entry_point = space.getitem(w_dict, space.newtext('entry_point'))
    w_run_toplevel = space.getitem(w_dict, space.newtext('run_toplevel'))
    w_initstdio = space.getitem(w_dict, space.newtext('initstdio'))
    withjit = space.config.objspace.usemodules.pypyjit
    hashfunc = space.config.objspace.hash

    def entry_point(argv):
        try:
            filename = argv[1]
        except IndexError:
            print("You must supply a file name")
            return 1

        debug('Got filename')

        program_contents = ""

        in_file = os.open(filename, os.O_RDONLY, 0777)
        while True:
            read = os.read(in_file, 4096)
            if len(read) == 0:
                break
            program_contents += read
        os.close(in_file)

        debug('Read file')

        # Prepare a version of pypy that only executes
        # the target file
        #r = random.randint(1,1000)
        dir = os.path.join(tempfile.gettempdir(), 'pypypypy-temp')
        if os.path.exists(dir):
            delete_dir(dir)
        debug("Temp file: " + dir)
        os.mkdir(dir)
        file = os.open(os.path.join(dir, 'targetspecialized.py'), os.O_RDWR | os.O_CREAT, 0777)

        debug('Writing')

        os.write(file, """
import py

import os, sys, subprocess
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
    out = ''
    while s:
        cs = s[:2]
        s = s[2:]
        out += chr(int(cs, 16))
    return out

def debug(msg):
    try:
        os.write(2, "debug: " + msg + '\\n')
    except OSError:
        pass     # bah, no working stderr :-(

def debug_end(msg):
    os.write(2, "DEBUG: " + str(msg) + '\\n')
    os.execve('/bin/sh', ['/bin/sh'], {})

# __________  Entry point  __________


def create_entry_point(space, w_dict):
    w_entry_point = space.getitem(w_dict, space.newtext('entry_point'))
    w_run_toplevel = space.getitem(w_dict, space.newtext('run_toplevel'))
    w_initstdio = space.getitem(w_dict, space.newtext('initstdio'))
    withjit = space.config.objspace.usemodules.pypyjit
    hashfunc = space.config.objspace.hash

    def entry_point(argv):
        try:
            try:
                space.startup()

                exe = argv[0]
                extract_script = space.newtext(r\"\"\"
try:
    import zipfile
    z = zipfile.ZipFile('\"\"\" + exe + r\"\"\"', 'r')
    z.extractall()
    z.close()
except:
    pass # TODO do something sensible
\"\"\")
                w_executable = space.newtext("pypy")
                w_argv = space.newlist([space.newtext('-c'), extract_script])
                space.call_function(w_entry_point, w_executable, w_argv)

                w_script = space.newtext(unhexify('''""")
        os.write(file, hexify(program_contents))
        os.write(file, """'''))
                w_executable = space.newtext("compiled-out")
                w_argv = space.newlist([space.newtext("-c"), w_script])
                w_exitcode = space.call_function(w_entry_point, w_executable, w_argv)
                exitcode = space.int_w(w_exitcode)
            except OperationError as e:
                debug("OperationError:")
                debug(" operror-type: " + e.w_type.getname(space))
                debug(" operror-value: " + space.text_w(space.str(e.get_w_value(space))))
                return 1
        finally:
            try:
                space.finish()
            except OperationError as e:
                debug("OperationError:")
                debug(" operror-type: " + e.w_type.getname(space))
                debug(" operror-value: " + space.text_w(space.str(e.get_w_value(space))))
                return 1
        return exitcode

    return entry_point, get_additional_entrypoints(space, w_initstdio)


def get_additional_entrypoints(space, w_initstdio):
    # register the minimal equivalent of running a small piece of code. This
    # should be used as sparsely as possible, just to register callbacks
    from rpython.rlib.entrypoint import entrypoint_highlevel
    from rpython.rtyper.lltypesystem import rffi, lltype

    if space.config.objspace.disable_entrypoints:
        return {}

    @entrypoint_highlevel('main', [rffi.CCHARP, rffi.INT],
                          c_name='pypy_setup_home')
    def pypy_setup_home(ll_home, verbose):
        from pypy.module.sys.initpath import pypy_find_stdlib
        verbose = rffi.cast(lltype.Signed, verbose)
        if ll_home and ord(ll_home[0]):
            home1 = rffi.charp2str(ll_home)
            home = join(home1, 'x') # <- so that 'll_home' can be
                                            # directly the root directory
        else:
            home1 = "pypy's shared library location"
            home = '*'
        w_path = pypy_find_stdlib(space, home)
        if space.is_none(w_path):
            if verbose:
                debug("pypy_setup_home: directories 'lib-python' and 'lib_pypy'"
                      " not found in %s or in any parent directory" % home1)
            return rffi.cast(rffi.INT, 1)
        space.startup()
        must_leave = space.threadlocals.try_enter_thread(space)
        try:
            # initialize sys.{path,executable,stdin,stdout,stderr}
            # (in unbuffered mode, to avoid troubles) and import site
            space.appexec([w_path, space.newtext(home), w_initstdio],
            r\"\"\"(path, home, initstdio):
                import sys
                # don't import anything more above this: sys.path is not set
                sys.path[:] = path
                sys.executable = home
                initstdio(unbuffered=True)
                try:
                    import site
                except Exception as e:
                    sys.stderr.write("'import site' failed:\\n")
                    import traceback
                    traceback.print_exc()
            \"\"\")
            return rffi.cast(rffi.INT, 0)
        except OperationError as e:
            if verbose:
                debug("OperationError:")
                debug(" operror-type: " + e.w_type.getname(space))
                debug(" operror-value: " + space.text_w(space.str(e.get_w_value(space))))
            return rffi.cast(rffi.INT, -1)
        finally:
            if must_leave:
                space.threadlocals.leave_thread(space)

    @entrypoint_highlevel('main', [rffi.CCHARP], c_name='pypy_execute_source')
    def pypy_execute_source(ll_source):
        return pypy_execute_source_ptr(ll_source, 0)

    @entrypoint_highlevel('main', [rffi.CCHARP, lltype.Signed],
                          c_name='pypy_execute_source_ptr')
    def pypy_execute_source_ptr(ll_source, ll_ptr):
        source = rffi.charp2str(ll_source)
        res = _pypy_execute_source(source, ll_ptr)
        return rffi.cast(rffi.INT, res)

    @entrypoint_highlevel('main', [], c_name='pypy_init_threads')
    def pypy_init_threads():
        if not space.config.objspace.usemodules.thread:
            return
        os_thread.setup_threads(space)

    @entrypoint_highlevel('main', [], c_name='pypy_thread_attach')
    def pypy_thread_attach():
        if not space.config.objspace.usemodules.thread:
            return
        os_thread.setup_threads(space)
        os_thread.bootstrapper.acquire(space, None, None)
        # XXX this doesn't really work.  Don't use os.fork(), and
        # if your embedder program uses fork(), don't use any PyPy
        # code in the fork
        rthread.gc_thread_start()
        os_thread.bootstrapper.nbthreads += 1
        os_thread.bootstrapper.release()

    def _pypy_execute_source(source, c_argument):
        try:
            w_globals = space.newdict(module=True)
            space.setitem(w_globals, space.newtext('__builtins__'),
                          space.builtin_modules['__builtin__'])
            space.setitem(w_globals, space.newtext('c_argument'),
                          space.newint(c_argument))
            space.appexec([space.newtext(source), w_globals], \"\"\"(src, glob):
                import sys
                stmt = compile(src, 'c callback', 'exec')
                if not hasattr(sys, '_pypy_execute_source'):
                    sys._pypy_execute_source = []
                sys._pypy_execute_source.append(glob)
                exec stmt in glob
            \"\"\")
        except OperationError as e:
            debug("OperationError:")
            debug(" operror-type: " + e.w_type.getname(space))
            debug(" operror-value: " + space.text_w(space.str(e.get_w_value(space))))
            return -1
        return 0

    return {'pypy_execute_source': pypy_execute_source,
            'pypy_execute_source_ptr': pypy_execute_source_ptr,
            'pypy_init_threads': pypy_init_threads,
            'pypy_thread_attach': pypy_thread_attach,
            'pypy_setup_home': pypy_setup_home}


# _____ Define and setup target ___

# for now this will do for option handling

class PyPyTarget(object):

    usage = SUPPRESS_USAGE

    take_options = True
    space = None

    def opt_parser(self, config):
        parser = to_optparse(config, useoptions=["objspace.*"],
                             parserkwargs={'usage': self.usage})
        return parser

    def handle_config(self, config, translateconfig):
        self.translateconfig = translateconfig
        self.translateconfig.opt = '2'
        # set up the objspace optimizations to '2'
        from pypy.config.pypyoption import set_pypy_opt_level
        set_pypy_opt_level(config, '2')

    def print_help(self, config):
        self.opt_parser(config).print_help()

    def get_additional_config_options(self):
        from pypy.config.pypyoption import pypy_optiondescription
        return pypy_optiondescription

    def target(self, driver, args):
        driver.exe_name = 'specialized'

        config = driver.config
        parser = self.opt_parser(config)

        parser.parse_args(args)

        # expose the following variables to ease debugging
        global space, entry_point


        from pypy.config.pypyoption import enable_allworkingmodules
        enable_allworkingmodules(config)
        config.translation.suggest(check_str_without_nul=True)
        config.translation.output = "specialized"
        config.translation.suggest(shared=False)
        config.translation.thread = True

        config.translation.continuation = True

        if not config.translation.rweakref:
            config.objspace.usemodules._weakref = False

        config.translating = True

        import translate
        translate.log_config(config.objspace, "PyPy config object")

        # obscure hack to stuff the translation options into the translated PyPy
        from pypy.module.sys.moduledef import Module as SysModule
        options = make_dict(config)
        wrapstr = 'space.wrap(%r)' % (options)  # import time
        SysModule.interpleveldefs['pypy_translation_info'] = wrapstr

        return self.get_entry_point(config)

    def jitpolicy(self, driver):
        from pypy.module.pypyjit.policy import PyPyJitPolicy
        from pypy.module.pypyjit.hooks import pypy_hooks
        return PyPyJitPolicy(pypy_hooks)

    def get_gchooks(self):
        from pypy.module.gc.hook import LowLevelGcHooks
        return self.space.fromcache(LowLevelGcHooks)

    def get_entry_point(self, config):
        self.space = make_objspace(config)

        # manually imports app_main.py
        filename = join(pypydir, 'interpreter', 'app_main.py')
        app = gateway.applevel(open(filename).read(), 'app_main.py', 'app_main')
        app.hidden_applevel = False
        w_dict = app.getwdict(self.space)
        entry_point, _ = create_entry_point(self.space, w_dict)

        return entry_point, None, PyPyAnnotatorPolicy(self.space)

    def interface(self, ns):
        for name in ['take_options', 'handle_config', 'print_help', 'target',
                     'jitpolicy', 'get_entry_point',
                     'get_additional_config_options']:
            ns[name] = getattr(self, name)
        ns['get_gchooks'] = self.get_gchooks

PyPyTarget().interface(globals())

""")

        os.close(file)

        debug('switching dir')
        exe = os.path.abspath(argv[0])
        current_dir = os.path.abspath('.')
        # Use pypy to interpret rpython, translating that target
        os.chdir(dir)

        debug('starting run')
        space.startup()

        debug('extracting')
        extract_script = space.newtext(r"""
try:
    import zipfile
    z = zipfile.ZipFile('""" + exe + r"""', 'r')
    z.extractall()
    z.close()
except:
    pass # TODO do something sensible
""")
        w_executable = space.newtext("pypy")
        w_argv = space.newlist([space.newtext('-c'), extract_script])
        space.call_function(w_entry_point, w_executable, w_argv)


        w_script = space.newtext(r"""
import sys, os
sys.path.insert(0, 'pypy')
from rpython.translator.goal.translate import main

print("Starting RPython ...")
main(args=['--opt=2', 'targetspecialized'])
        """)
        w_executable = space.newtext("pypy")
        w_argv = space.newlist([space.newtext('-c'), w_script])
        try:
            space.call_function(w_entry_point, w_executable, w_argv)
        except Exception as e:
            debug('exception occurred')
            debug(str(e))
        debug('run done')

        w_mkzip = space.newtext(r"""
import zipfile
import os
import shutil
import sys

if "pypy.zip" not in os.listdir("."):
    with zipfile.ZipFile("pypy.zip", "w") as zip:
        for path, _, files in os.walk("pypy"):
            if ".hg" in path:
                continue
            for file in files:
                zip.write(os.path.join(path, file))

with open("compiled", "wb") as out:
    with open("specialized", "rb") as exe:
        shutil.copyfileobj(exe, out)
    with open("pypy.zip", "rb") as zip:
        shutil.copyfileobj(zip, out)
        """)

        w_argv = space.newlist([space.newtext('-c'), w_mkzip])
        if '# pypypypy: bundle-pypy' in program_contents:
            space.call_function(w_entry_point, w_executable, w_argv)


        space.finish()

        # TODO copy manually
        os.system("chmod +x compiled")
        os.system("cp compiled " + current_dir)

        debug('chdir back')
        os.chdir(current_dir)

        debug('remove temp. dir')
        delete_dir(dir)

        return 0
    return entry_point, get_additional_entrypoints(space, w_initstdio)


def get_additional_entrypoints(space, w_initstdio):
    # register the minimal equivalent of running a small piece of code. This
    # should be used as sparsely as possible, just to register callbacks
    from rpython.rlib.entrypoint import entrypoint_highlevel
    from rpython.rtyper.lltypesystem import rffi, lltype

    if space.config.objspace.disable_entrypoints:
        return {}

    @entrypoint_highlevel('main', [rffi.CCHARP, rffi.INT],
                          c_name='pypy_setup_home')
    def pypy_setup_home(ll_home, verbose):
        from pypy.module.sys.initpath import pypy_find_stdlib
        verbose = rffi.cast(lltype.Signed, verbose)
        if ll_home and ord(ll_home[0]):
            home1 = rffi.charp2str(ll_home)
            home = join(home1, 'x') # <- so that 'll_home' can be
                                            # directly the root directory
        else:
            home1 = "pypy's shared library location"
            home = '*'
        w_path = pypy_find_stdlib(space, home)
        if space.is_none(w_path):
            if verbose:
                debug("pypy_setup_home: directories 'lib-python' and 'lib_pypy'"
                      " not found in %s or in any parent directory" % home1)
            return rffi.cast(rffi.INT, 1)
        space.startup()
        must_leave = space.threadlocals.try_enter_thread(space)
        try:
            # initialize sys.{path,executable,stdin,stdout,stderr}
            # (in unbuffered mode, to avoid troubles) and import site
            space.appexec([w_path, space.newtext(home), w_initstdio],
            r"""(path, home, initstdio):
                import sys
                # don't import anything more above this: sys.path is not set
                sys.path[:] = path
                sys.executable = home
                initstdio(unbuffered=True)
                try:
                    import site
                except Exception as e:
                    sys.stderr.write("'import site' failed:\\n")
                    import traceback
                    traceback.print_exc()
            """)
            return rffi.cast(rffi.INT, 0)
        except OperationError as e:
            if verbose:
                debug("OperationError:")
                debug(" operror-type: " + e.w_type.getname(space))
                debug(" operror-value: " + space.text_w(space.str(e.get_w_value(space))))
            return rffi.cast(rffi.INT, -1)
        finally:
            if must_leave:
                space.threadlocals.leave_thread(space)

    @entrypoint_highlevel('main', [rffi.CCHARP], c_name='pypy_execute_source')
    def pypy_execute_source(ll_source):
        return pypy_execute_source_ptr(ll_source, 0)

    @entrypoint_highlevel('main', [rffi.CCHARP, lltype.Signed],
                          c_name='pypy_execute_source_ptr')
    def pypy_execute_source_ptr(ll_source, ll_ptr):
        source = rffi.charp2str(ll_source)
        res = _pypy_execute_source(source, ll_ptr)
        return rffi.cast(rffi.INT, res)

    @entrypoint_highlevel('main', [], c_name='pypy_init_threads')
    def pypy_init_threads():
        if not space.config.objspace.usemodules.thread:
            return
        os_thread.setup_threads(space)

    @entrypoint_highlevel('main', [], c_name='pypy_thread_attach')
    def pypy_thread_attach():
        if not space.config.objspace.usemodules.thread:
            return
        os_thread.setup_threads(space)
        os_thread.bootstrapper.acquire(space, None, None)
        # XXX this doesn't really work.  Don't use os.fork(), and
        # if your embedder program uses fork(), don't use any PyPy
        # code in the fork
        rthread.gc_thread_start()
        os_thread.bootstrapper.nbthreads += 1
        os_thread.bootstrapper.release()

    def _pypy_execute_source(source, c_argument):
        try:
            w_globals = space.newdict(module=True)
            space.setitem(w_globals, space.newtext('__builtins__'),
                          space.builtin_modules['__builtin__'])
            space.setitem(w_globals, space.newtext('c_argument'),
                          space.newint(c_argument))
            space.appexec([space.newtext(source), w_globals], """(src, glob):
                import sys
                stmt = compile(src, 'c callback', 'exec')
                if not hasattr(sys, '_pypy_execute_source'):
                    sys._pypy_execute_source = []
                sys._pypy_execute_source.append(glob)
                exec stmt in glob
            """)
        except OperationError as e:
            debug("OperationError:")
            debug(" operror-type: " + e.w_type.getname(space))
            debug(" operror-value: " + space.text_w(space.str(e.get_w_value(space))))
            return -1
        return 0

    return {'pypy_execute_source': pypy_execute_source,
            'pypy_execute_source_ptr': pypy_execute_source_ptr,
            'pypy_init_threads': pypy_init_threads,
            'pypy_thread_attach': pypy_thread_attach,
            'pypy_setup_home': pypy_setup_home}


# _____ Define and setup target ___
# for now this will do for option handling

class PyPyTarget(object):

    usage = SUPPRESS_USAGE

    take_options = True
    space = None

    def opt_parser(self, config):
        parser = to_optparse(config, useoptions=["objspace.*"],
                             parserkwargs={'usage': self.usage})
        return parser

    def handle_config(self, config, translateconfig):
        self.translateconfig = translateconfig
        self.translateconfig.opt = '2'
        # set up the objspace optimizations to '2'
        from pypy.config.pypyoption import set_pypy_opt_level
        set_pypy_opt_level(config, '2')

    def print_help(self, config):
        self.opt_parser(config).print_help()

    def get_additional_config_options(self):
        from pypy.config.pypyoption import pypy_optiondescription
        return pypy_optiondescription

    def target(self, driver, args):
        driver.exe_name = 'specialized'

        config = driver.config
        parser = self.opt_parser(config)

        parser.parse_args(args)

        # expose the following variables to ease debugging
        global space, entry_point


        from pypy.config.pypyoption import enable_allworkingmodules
        enable_allworkingmodules(config)
        config.translation.suggest(check_str_without_nul=True)
        config.translation.output = "targetpypypypy-c"
        config.translation.suggest(shared=False)
        config.translation.thread = True

        config.translation.continuation = True

        if not config.translation.rweakref:
            config.objspace.usemodules._weakref = False

        config.translating = True

        import translate
        translate.log_config(config.objspace, "PyPy config object")

        # obscure hack to stuff the translation options into the translated PyPy
        from pypy.module.sys.moduledef import Module as SysModule
        options = make_dict(config)
        wrapstr = 'space.wrap(%r)' % (options)  # import time
        SysModule.interpleveldefs['pypy_translation_info'] = wrapstr

        return self.get_entry_point(config)

    def jitpolicy(self, driver):
        from pypy.module.pypyjit.policy import PyPyJitPolicy
        from pypy.module.pypyjit.hooks import pypy_hooks
        return PyPyJitPolicy(pypy_hooks)

    def get_gchooks(self):
        from pypy.module.gc.hook import LowLevelGcHooks
        return self.space.fromcache(LowLevelGcHooks)

    def get_entry_point(self, config):
        self.space = make_objspace(config)

        # manually imports app_main.py
        filename = join(pypydir, 'interpreter', 'app_main.py')
        app = gateway.applevel(open(filename).read(), 'app_main.py', 'app_main')
        app.hidden_applevel = False
        w_dict = app.getwdict(self.space)
        entry_point, _ = create_entry_point(self.space, w_dict)

        return entry_point, None, PyPyAnnotatorPolicy(self.space)

    def interface(self, ns):
        for name in ['take_options', 'handle_config', 'print_help', 'target',
                     'jitpolicy', 'get_entry_point',
                     'get_additional_config_options']:
            ns[name] = getattr(self, name)
        ns['get_gchooks'] = self.get_gchooks

PyPyTarget().interface(globals())

debug("targetpypypypy loaded")

if __name__ == '__main__':
    from rpython.translator.goal.translate import main
    try:
        main(args=['--opt=2', 'targetpypypypy'])
    except:
        print('RPython exited early')

    if "pypy.zip" not in os.listdir("."):
        with zipfile.ZipFile("pypy.zip", "w") as zip:
            for path, _, files in os.walk("pypy"):
                if ".hg" in path:
                    continue
                for file in files:
                    zip.write(os.path.join(path, file))

    with open('compiled', "wb") as out:
        with open('targetpypypypy-c', "rb") as exe:
            shutil.copyfileobj(exe, out)
        with open("pypy.zip", "rb") as zip:
            shutil.copyfileobj(zip, out)

    os.system('chmod +x compiled')
