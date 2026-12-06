"""Tiny Scripts Manager (tsm) tests.

The commands run in a subprocess with a temporary home folder, so that the user's configuration is never touched, and
 the scripts are served by a local HTTP server.

"""
import json
import os
import subprocess
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from tempfile import TemporaryDirectory
from threading import Thread

from utils import *


SCRIPT = "#!/usr/bin/python3\nfrom tinyscript import *\n__version__ = \"%s\"\n"


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class TestTsm(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        cls.home, cls.www = join(cls.tmp.name, "home"), join(cls.tmp.name, "www")
        makedirs(join(cls.home, ".bin"))
        makedirs(cls.www)
        cls.server = HTTPServer(("127.0.0.1", 0), partial(_QuietHandler, directory=cls.www))
        Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/" % cls.server.server_port
        cls.sources = join(cls.home, ".config", "tinyscript", "sources.conf")
        cls.cache = join(cls.home, ".config", "tinyscript", "cache.json")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def serve(self, name, content):
        with open(join(self.www, name), 'w') as f:
            f.write(content)
        return self.url + name

    def tsm(self, *args):
        env = dict(os.environ, HOME=self.home, PATH=join(self.home, ".bin") + os.pathsep + os.environ['PATH'])
        env.pop('PYTHONPATH', None)
        env['PYTHONPATH'] = join(dirname(dirname(__file__)), "src")
        p = subprocess.run([sys.executable, "-W", "ignore", "-c", "from tinyscript.__main__ import main; main()"] + \
                           list(args), env=env, capture_output=True, text=True, timeout=60)
        return p.stdout + p.stderr

    def test_add_source_one_per_line(self):
        self.tsm("list")  # creates sources.conf with the default source, without a trailing newline
        for name in ["first.list", "second.list"]:
            self.tsm("add-source", self.url + name)
        with open(self.sources) as f:
            lines = f.read().splitlines()
        self.assertIn(self.url + "first.list", lines)
        self.assertIn(self.url + "second.list", lines)
        self.tsm("remove-source", self.url + "first.list")
        self.tsm("remove-source", self.url + "second.list")

    def test_http_error_message(self):
        self.assertIn("status code: 404", self.tsm("add-source", self.url + "missing.list", "--fetch"))

    def test_update_specific_source_and_install(self):
        url = self.serve("test.list", "%s|tsm-test\n" % self.serve("tsm-test.py", SCRIPT % "1.0"))
        self.tsm("update", "-s", url)
        with open(self.cache) as f:
            self.assertIn("tsm-test", json.load(f).get(url, {}))
        script = join(self.home, ".bin", "tsm-test")
        self.assertIn("installed", self.tsm("install", "tsm-test"))
        self.assertTrue(exists(script))
        # a remote version lower than the local one does not replace the script
        self.serve("tsm-test.py", SCRIPT % "0.9")
        self.assertIn("lower version", self.tsm("install", "tsm-test", "--force"))
        with open(script) as f:
            self.assertIn('"1.0"', f.read())
        # a version that is not only made of integers does not make the installation fail
        self.serve("tsm-test.py", SCRIPT % "1.1b1")
        self.assertIn("updated", self.tsm("install", "tsm-test", "--force"))
