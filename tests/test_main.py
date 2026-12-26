"""Tiny Scripts Manager (tsm) tests.

The commands run in a subprocess with a temporary home folder, so that the user's configuration is never touched, and
 the scripts are served by a local HTTP server.

"""
import json
import os
import re
import shutil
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
        config = {'darwin': ["Library", "Application Support"], 'win32': ["AppData", "Local"]}
        cls.config = join(cls.home, *config.get(sys.platform, [".config"]))
        cls.sources = join(cls.config, "tinyscript", "sources.conf")
        cls.cache = join(cls.config, "tinyscript", "cache.json")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def serve(self, name, content):
        with open(join(self.www, name), 'w', encoding="utf-8", newline="") as f:
            f.write(content)
        return self.url + name

    def tsm(self, *args, code=None, gnupghome=None, **environ):
        env = dict(os.environ, HOME=self.home, USERPROFILE=self.home, LOCALAPPDATA=self.config,
                   PATH=join(self.home, ".bin") + os.pathsep + os.environ['PATH'])
        env.pop('GNUPGHOME', None)
        if gnupghome:
            env['GNUPGHOME'] = gnupghome
        env.pop('PYTHONPATH', None)
        env['PYTHONPATH'] = join(dirname(dirname(__file__)), "src")
        env.update(environ)
        code = code or "from tinyscript.__main__ import main; main()"
        p = subprocess.run([sys.executable, "-W", "ignore", "-c", code] + list(args), env=env, capture_output=True,
                           text=True, timeout=60)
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

    def test_nested_lists(self):
        self.serve("nested-a.py", SCRIPT % "1.0")
        self.serve("nested-b.py", SCRIPT % "1.0")
        # a nested list with a relative link, an aliased absolute link and a cycle back to the top-level list
        self.serve("sub.list", "nested-b.py|nested-alias\n%s\nmain.list\n" % (self.url + "nested-a.py"))
        url = self.serve("main.list", "# comment\nsub.list\n")
        out = self.tsm("update", "-s", url)
        self.assertIn("Fetching nested list", out)
        self.assertIn("already fetched", out)
        with open(self.cache) as f:
            scripts = json.load(f).get(url, {})
        self.assertEqual(scripts.get("nested-a", {}).get('link'), self.url + "nested-a.py")
        self.assertEqual(scripts.get("nested-alias", {}).get('link'), self.url + "nested-b.py")
        self.assertNotIn("sub", scripts)
        self.assertIn("installed", self.tsm("install", "nested-alias", "-s", url))
        # a missing nested list does not prevent the other scripts from being cached
        url = self.serve("broken.list", "missing.list\nnested-a.py\n")
        self.assertIn("status code: 404", self.tsm("update", "-s", url))
        with open(self.cache) as f:
            self.assertIn("nested-a", json.load(f).get(url, {}))

    def test_show(self):
        import hashlib
        makedirs(join(self.www, "show-a"), exist_ok=True)
        makedirs(join(self.www, "show-b"), exist_ok=True)
        script = SCRIPT % "1.2" + "__author__ = \"John Doe\"\n"
        self.serve("show-a/show-a.py", script)
        # the README is not covered by the hashes of the list, so its control characters must not reach the terminal
        self.serve("show-a/README.md", "## Show A\n\nThis tool \x1b[31mshows\x1b[0m things.\n")
        doc = "__doc__ = \"\"\"\n*Show B* is described by its docstring.\n\"\"\"\n"
        self.serve("show-b/show-b.py", SCRIPT % "1.0" + doc)
        lines = ["show-a/show-a.py#sha256=" + hashlib.sha256(script.encode()).hexdigest(), "show-b/show-b.py",
                 "show-a/show-a.py#sha256=%s|show-c" % ("0" * 64)]
        url = self.serve("show.list", "\n".join(lines) + "\n")
        self.tsm("update", "-s", url)
        out = self.tsm("show", "show-a", "-s", url)
        self.assertIn("URL   : " + self.url + "show-a/show-a.py", out)
        self.assertIn("SHA256: " + hashlib.sha256(script.encode()).hexdigest(), out)
        self.assertIn("Version: 1.2", out)
        self.assertIn("Author : John Doe", out)
        self.assertIn("This tool [31mshows[0m things.", out)
        self.assertNotIn("\x1b", out)
        with open(self.cache) as f:
            self.assertEqual(json.load(f)[url]["show-a"].get('version'), "1.2")
        # no README.md next to the script: its docstring is shown instead, without an error
        out = self.tsm("show", "show-b", "-s", url)
        self.assertIn("*Show B* is described by its docstring.", out)
        self.assertNotIn("ERROR", out)
        # a script that does not match its hash is not shown, nor is an unknown script
        self.assertIn("does not match the SHA256 hash", self.tsm("show", "show-c", "-s", url))
        self.assertIn("not found", self.tsm("show", "missing", "-s", url))

    def test_completion(self):
        def complete(line):
            out = join(self.tmp.name, "completions")
            self.tsm(_ARGCOMPLETE="1", _ARGCOMPLETE_IFS="\n", _ARGCOMPLETE_STDOUT_FILENAME=out, COMP_LINE=line,
                     COMP_POINT=str(len(line)))
            with open(out) as f:
                return [c.strip() for c in f.read().split("\n")]
        url1 = self.serve("compl1.list", "compl-a.py\ncompl-b.py\nother.py\n")
        url2 = self.serve("compl2.list", "compl-b.py\ncompl-c.py\n")
        self.tsm("update", "-s", url1, url2)
        for command in ["install", "search", "show"]:
            self.assertEqual(complete("tsm %s compl" % command), ["compl-a", "compl-b", "compl-c"])
        self.assertEqual(complete("tsm show -s %s compl" % url2), ["compl-b", "compl-c"])
        self.assertEqual(complete("tsm sh"), ["show"])
        self.tsm("add-source", url1)
        self.assertTrue(any(c.endswith("compl1.list") for c in complete("tsm remove-source http")))
        self.tsm("remove-source", url1)

    def test_default_source_key(self):
        code = "import tinyscript.__main__ as m; print(m._get_sources()[m.DEFAULT_SOURCE] == [m.DEFAULT_KEY]); " \
               "print(m.DEFAULT_KEY); print(m.DEFAULT_KEY_FILE)"
        out = self.tsm(code=code).split()
        self.assertEqual(out[0], "True")
        if shutil.which("gpg"):
            p = subprocess.run(["gpg", "--show-keys", "--with-colons", out[2]], capture_output=True, text=True)
            fprs = [l.split(":")[9] for l in p.stdout.splitlines() if l.startswith("fpr")]
            self.assertEqual(fprs[:1], [out[1]])

    def test_migrate_default_source(self):
        new = "https://raw.githubusercontent.com/dhondta/python-tinyscript/scripts-list/docs/scripts.list"
        old = "https://raw.githubusercontent.com/dhondta/python-tinyscript/main/docs/scripts.list"
        self.tsm("list")  # creates sources.conf and the cache folder
        with open(self.sources) as f:
            backup = f.read()
        with open(self.sources, 'w') as f:
            f.write("# comment\n%s\nhttps://example.com/other.list\n%s\n" % (old, old))
        with open(self.cache, 'w') as f:
            json.dump({old: {'stegolsb': {'link': "https://example.com/stegolsb.py"}}}, f)
        try:
            self.assertIn("Default source replaced", self.tsm("list"))
            with open(self.sources) as f:
                self.assertEqual(f.read(), "# comment\n%s\nhttps://example.com/other.list\n" % new)
            with open(self.cache) as f:
                self.assertNotIn(old, json.load(f))
            self.assertNotIn("Default source replaced", self.tsm("list"))
        finally:
            with open(self.sources, 'w') as f:
                f.write(backup)

    def test_signed_source(self):
        if shutil.which("gpg") is None:
            self.skipTest("gpg is not installed")
        gnupg = join(self.tmp.name, "gnupg")
        makedirs(gnupg, mode=0o700)
        
        def gpg(*args):
            # relative home folder: the gpg provided with Git for Windows does not support paths like "C:\\..."
            p = subprocess.run(["gpg", "--homedir", ".", "--batch", "--passphrase", "", *args], cwd=gnupg,
                               capture_output=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr.decode(errors="replace"))
            return p.stdout.decode()
        
        # home folder in the form expected by the installed gpg (e.g. "/c/..." with Git for Windows)
        gnupghome = re.search(r"(?m)^Home: (.*?)\r?$", gpg("--version")).group(1)
        try:
            gpg("--quick-gen-key", "tsm test <test@example.com>", "ed25519", "sign", "never")
            key = gpg("--armor", "--export")
            self.serve("signed-key.asc", key)
            script, nested = self.serve("signed-a.py", SCRIPT % "1.0"), self.serve("signed-b.py", SCRIPT % "1.0")
            self.serve("signed-sub.list", "signed-b.py\n")
            url = self.serve("signed.list", "# signed list\n%s|signed-alias\nsigned-sub.list\n" % script)
            # sign-list sets the hashes of the scripts and of the nested list (processed first), then signs the list
            out = self.tsm("sign-list", join(self.www, "signed.list"), gnupghome=gnupghome)
            self.assertIn("Signature written", out)
            with open(join(self.www, "signed.list")) as f:
                content = f.read()
            self.assertRegex(content, r"signed-a\.py#sha256=[0-9a-f]{64}\|signed-alias\n")
            self.assertRegex(content, r"signed-sub\.list#sha256=[0-9a-f]{64}\n")
            with open(join(self.www, "signed-sub.list")) as f:
                self.assertRegex(f.read(), r"^signed-b\.py#sha256=[0-9a-f]{64}\n$")
            # add-source imports the key and records its fingerprint
            out = self.tsm("add-source", url, "--key", self.url + "signed-key.asc", "--fetch")
            self.assertIn("(signed)", out)
            self.assertNotIn("is not signed", out)
            with open(self.sources) as f:
                self.assertRegex(f.read(), re.escape(url) + r" signed-by=[0-9A-F]{40}\n")
            with open(self.cache) as f:
                scripts = json.load(f)[url]
            self.assertEqual(set(scripts), {"signed-alias", "signed-b"})
            self.assertEqual(len(scripts['signed-b']['sha256']), 64)
            self.assertIn("SHA256 verified", self.tsm("install", "signed-alias", "-s", url))
            # a modified script is not installed
            self.serve("signed-a.py", SCRIPT % "2.0")
            self.assertIn("does not match the SHA256 hash", self.tsm("install", "signed-alias", "-s", url, "--force"))
            with open(join(self.home, ".bin", "signed-alias")) as f:
                self.assertIn('"1.0"', f.read())
            # a modified nested list is rejected, while the scripts of the signed list are still cached
            self.serve("signed-sub.list", "signed-b.py\nsigned-a.py\n")
            self.assertIn("does not match its SHA256 hash", self.tsm("update", "-s", url))
            with open(self.cache) as f:
                self.assertEqual(set(json.load(f)[url]), {"signed-alias"})
            # a modified list is rejected and removed from the cache
            self.serve("signed.list", content + "signed-a.py\n")
            self.assertIn("no valid signature", self.tsm("update", "-s", url))
            with open(self.cache) as f:
                self.assertNotIn(url, json.load(f))
            # a list signed with another key is rejected too
            gpg("--quick-gen-key", "other <other@example.com>", "ed25519", "sign", "never")
            self.serve("signed.list", content)
            self.assertIn("Signature written", self.tsm("sign-list", join(self.www, "signed.list"), "-k",
                                                        "other@example.com", gnupghome=gnupghome))
            self.assertIn("no valid signature", self.tsm("update", "-s", url))
            # ... even when this key is trusted for another source, as each source is bound to its own keys
            self.serve("other-key.asc", gpg("--armor", "--export", "other@example.com"))
            self.assertIn("Added source", self.tsm("add-source", self.url + "other.list", "-k",
                                                   self.url + "other-key.asc"))
            self.assertIn("no valid signature", self.tsm("update", "-s", url))
            self.tsm("remove-source", self.url + "other.list")
            self.assertIn("Removed source", self.tsm("remove-source", url))
        finally:
            for home in filter(exists, [gnupg, join(self.config, "tinyscript", "gnupg")]):
                subprocess.run(["gpgconf", "--homedir", ".", "--kill", "all"], cwd=home, capture_output=True)

    def test_unsigned_source_with_hashes(self):
        script = self.serve("hashed.py", SCRIPT % "1.0")
        url = self.serve("hashed.list", "%s#sha256=%s|hashed\n" % (script, "0" * 64))
        self.assertIn("is not signed", self.tsm("update", "-s", url))
        self.assertIn("does not match the SHA256 hash", self.tsm("install", "hashed", "-s", url))
        self.assertFalse(exists(join(self.home, ".bin", "hashed")))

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
