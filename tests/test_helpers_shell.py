"""Pseudo-shell helper function tests.

"""
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest import skipIf
from urllib.parse import parse_qs, quote, urlparse
from urllib.request import urlopen

from tinyscript.helpers.shell import PseudoShell

from utils import *


def _session(lines, **kwargs):
    """ Run a pseudo-shell on the given input lines, returning the shell, the prompts and the written texts. """
    it, prompts, written = iter(lines), [], []

    def read(prompt):
        prompts.append(prompt)
        line = next(it, None)
        if line is None:
            raise EOFError
        if isinstance(line, type) and issubclass(line, BaseException):
            raise line
        return line

    sh = PseudoShell(read=read, write=written.append, **kwargs)
    sh.run()
    return sh, prompts, written


class _WebShell(BaseHTTPRequestHandler):
    """ Minimal Web shell, executing the 'cmd' parameter. """
    def do_GET(self):
        cmd = parse_qs(urlparse(self.path).query).get('cmd', [""])[0]
        out = subprocess.run(cmd, shell=True, capture_output=True).stdout
        self.send_response(200)
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):
        pass


class TestHelpersShell(TestCase):
    def test_pseudoshell_input_function(self):
        cmds = []
        f = lambda c: cmds.append(c) or f"output of {c}\n"
        _, prompts, written = _session(["id", "", "   ", "uname -a", "exit", "never sent"], input_func=f,
                                       banner="hello", exitmsg="bye")
        self.assertEqual(cmds, ["id", "uname -a"])
        self.assertEqual(written, ["hello", "output of id", "output of uname -a", "bye"])
        self.assertEqual(prompts, ["$ "] * 5)

    def test_pseudoshell_output_function(self):
        sent, outputs = [], iter([b"first", "", None])
        _, _, written = _session(["a", "b", "c"], input_func=sent.append, output_func=lambda: next(outputs))
        self.assertEqual(sent, ["a", "b", "c"])
        self.assertEqual(written, ["first", ""])  # the last "" comes from EOF

    def test_pseudoshell_bytes_and_prompt_function(self):
        cwd = ["/"]

        def f(cmd):
            if cmd.startswith("cd "):
                cwd[0] = cmd[3:]
                return None
            return b"\xe9t\xe9\r\n"

        _, prompts, written = _session(["cd /tmp", "cat x", "quit"], input_func=f, prompt=lambda: f"{cwd[0]}$ ")
        self.assertEqual(prompts, ["/$ ", "/tmp$ ", "/tmp$ "])
        self.assertEqual(written, ["\xe9t\xe9"])

    def test_pseudoshell_errors_and_interrupts(self):
        def f(cmd):
            if cmd == "fail":
                raise ConnectionError("target unreachable")
            if cmd == "silent-fail":
                raise RuntimeError
            if cmd == "long":
                raise KeyboardInterrupt
            return "ok"

        _, _, written = _session(["fail", "silent-fail", KeyboardInterrupt, "long", "x"], input_func=f)
        self.assertEqual(written, ["ConnectionError: target unreachable", "RuntimeError", "", "", "ok", ""])

    def test_pseudoshell_local_commands(self):
        class MyShell(PseudoShell):
            def do_upload(self, args):
                self.write(f"uploading {args}")

            def do_leave(self, args):
                return True

        sent, written = [], []
        lines = iter(["upload  a.txt ", "ls", "leave", "ls"])
        sh = MyShell(lambda c: sent.append(c), read=lambda p: next(lines), write=written.append,
                     exit_commands=["bye"])
        self.assertEqual(sh.local_commands, ["bye", "leave", "upload"])
        sh.cmdloop()
        self.assertEqual(sent, ["ls"])
        self.assertEqual(written, ["uploading a.txt"])
        self.assertTrue(sh.onecmd("bye"))
        self.assertIsNone(sh.execute("whoami"))

    def test_pseudoshell_sigint_handler(self):
        from signal import default_int_handler, getsignal, signal, SIGINT
        custom, seen = lambda *a: None, []
        old = signal(SIGINT, custom)
        self.addCleanup(signal, SIGINT, old)
        sh = PseudoShell(print, read=lambda p: seen.append(getsignal(SIGINT)) or "exit", write=lambda t: None)
        sh.run()
        self.assertEqual(seen, [default_int_handler])
        self.assertIs(getsignal(SIGINT), custom)
    
    def test_pseudoshell_bad_arguments(self):
        self.assertRaises(ValueError, PseudoShell, "not a function")
        self.assertRaises(ValueError, PseudoShell, print, "not a function")

    @skipIf(WINDOWS, "readline is not available on Windows")
    def test_pseudoshell_readline(self):
        hist = Path(tmpf("history", "txt"))
        self.addCleanup(remove, str(hist))
        sh = PseudoShell(lambda c: None, history=hist)
        with mock_patch("builtins.input", side_effect=["echo test", "exit"]):
            sh.read = input  # the patched built-in, so that readline is set up
            temp_stdout(self)
            sh.run()
        self.assertTrue(hist.exists())

    def test_pseudoshell_web_shell(self):
        if WINDOWS:
            self.skipTest("relies on a POSIX shell")
        srv = HTTPServer(("127.0.0.1", 0), _WebShell)
        Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        url = f"http://127.0.0.1:{srv.server_port}/shell.php?cmd="
        _, _, written = _session(["echo hello", "printf 'a\\nb'", "exit"],
                                 input_func=lambda c: urlopen(url + quote(c)).read())
        self.assertEqual(written, ["hello", "a\nb"])
