"""Every command runs on a made-up vault in a temporary folder, and after each one Škola/ and _DATA/ are
compared: same names, bytes and times. BRAIN_DIR may point to another folder with brain.py and config.json."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unicodedata
from pathlib import Path
from unittest import mock

SCRIPTS = Path(os.environ.get("BRAIN_DIR", Path(__file__).resolve().parents[2] / "obsidian" / "scripts"))
SAMPLE = Path(__file__).with_name("sample_note.md").read_text(encoding="utf-8")   # the user's own format
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("brain", SCRIPTS / "brain.py")
brain = importlib.util.module_from_spec(spec)
spec.loader.exec_module(brain)
DRAWING = "---\n\nexcalidraw-plugin: parsed\ntags: [excalidraw]\n\n---\n# Excalidraw Data\n```compressed-json\nN4Ig\n```\n"


class Case(unittest.TestCase):
    def setUp(self):
        self.box = Path(tempfile.mkdtemp(prefix="brain-test-"))
        self.addCleanup(self.remove)
        self.vault = self.box / "OneDrive - Škola č. 1" / "Můj vault"
        self.index = self.vault / "secondbrain" / "index"
        self.script = self.vault / "secondbrain" / "scripts" / "brain.py"
        self.script.parent.mkdir(parents=True)
        for name in ("brain.py", "config.json"):
            shutil.copyfile(SCRIPTS / name, self.script.with_name(name))
        self.web = self.box / "veřejný web"
        self.note("Bio/Buňka.md", "# Buňka\n\n## Energie\nATP ![[smhsmt.excal]]\n")
        (self.box / "gitconfig").write_text("[user]\n name = Test\n email = test@example.invalid\n[core]\n autocrlf = true\n"
                                            "[init]\n defaultBranch = main\n[maintenance]\n auto = false\n", encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=str(self.box / "gitconfig"), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CEILING_DIRECTORIES=str(self.box))

    def remove(self):
        def writable(function, path, _):
            os.chmod(path, 0o700)
            function(path)
        shutil.rmtree(self.long(self.box), onerror=writable)

    @staticmethod
    def long(path):
        return Path("\\\\?\\" + str(path) if os.name == "nt" else path)

    def file(self, path, data):
        path = self.long(self.vault) / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return path

    def note(self, path, data):
        return self.file(f"Škola/{path}", data)

    def concept(self, name, body="", status="ok", aliases=""):
        return self.file(f"secondbrain/pojmy/{name}.md", f"---\nPředmět:\n  - Biologie\naliases: [{aliases}]\n"
                         f"status: {status}\n---\n{body}\n- [[Škola/Bio/Buňka#Energie]]\n")

    def snapshot(self):
        out = {}
        for folder, _, files in [*os.walk(self.long(self.vault / "Škola")), *os.walk(self.long(self.vault / "_DATA"))]:
            for path in [Path(folder), *(Path(folder, f) for f in files)]:
                s = path.stat()
                out[path] = s.st_mtime_ns, s.st_ctime_ns, s.st_size, path.is_dir() or path.read_bytes()
        return out

    def brain(self, *args, code=0):
        before = self.snapshot()
        run = subprocess.run([sys.executable, str(self.script), *args, "--json"], env=self.env, cwd=self.box,
                             capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(before, self.snapshot(), "the source folder changed")
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return json.loads(run.stdout)

    def scan(self, code=0):
        data = self.brain("scan", "--limit", "0", code=code)
        return {kind: data.get(kind, []) for kind in ("nova", "zmenena", "presunuta", "smazana", "necitelne")}

    def process_all(self):
        self.brain("done", *[note["id"] for notes in self.scan().values() for note in notes])

    def assertScan(self, **expected):
        found = {kind: [n["cesta"][6:] for n in notes] for kind, notes in self.scan().items() if notes}
        self.assertEqual(found, expected)

    def findings(self, code=1):
        return [(f["kde"], f["text"]) for f in self.brain("check", code=code).get("nalezy", [])]

    def git(self, *args):
        run = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=self.web, env=self.env,
                             capture_output=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout

    def config(self, web=None, **more):
        zdroje = [{"nazev": "Škola", "slozka": "Škola"}]
        text = json.dumps({"zdroje": zdroje, "web": str(self.web if web is None else web), **more}, ensure_ascii=False)
        self.file("secondbrain/scripts/config.json", text)

    def clone(self, **config):
        """The public folder: a repository with the website in it, set in config.json."""
        for name in ("index.html", "tests/site.mjs", ".github/workflows/web.yml"):
            path = self.web / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("web\n", newline="\n")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "start")
        self.config(**config)

    def tree(self, commit="HEAD"):
        """Files of a commit in the public folder, without the website itself."""
        names = self.git("ls-tree", "-r", "-z", "--name-only", commit).split("\0")
        return sorted(n for n in names if n and n not in ("index.html", "tests/site.mjs", ".github/workflows/web.yml"))

    def public(self):
        """Everything in the public folder, on the disk and in Git."""
        disk = {p.relative_to(self.web).as_posix(): p.is_dir() or p.read_bytes()
                for p in self.web.rglob("*") if ".git" not in p.relative_to(self.web).parts}
        return disk, self.git("rev-parse", "HEAD"), self.git("ls-files", "-s"), self.git("status", "--porcelain")

    def finish(self, code=0):
        """True when finish committed, else the reason."""
        data = self.brain("finish", code=code)
        return data["web"]["ulozeno"] or data["web"]["duvod"]

    def refused(self, word):
        before = self.public()
        self.assertIn(word, self.finish(code=1))
        self.assertEqual(self.public(), before)

    def junction(self, link, target):
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, check=True)
            self.addCleanup(lambda: os.path.lexists(link) and os.rmdir(link))
        else:
            link.symlink_to(target)


class Safety(Case):
    def test_source_folder_cannot_be_written(self):
        """All writing goes through put(): from write(), which takes a bare file name, and into the public folder."""
        code = Path(brain.__file__).read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r'"[wax]b?"|\.write_|os\.(?:remove|rename|unlink|rmdir)|\.rename|shutil', code)), 1)
        self.assertEqual(re.findall(r".*\bput\(.*|.*\.unlink\(.*", code), [
            "def put(target, data):", '    put(vault.index / name, text.encode("utf-8", "replace"))',
            "            (web / name).unlink(missing_ok=True)", "                put(web / name, data)"])
        self.assertEqual(set(re.findall(r"\bwrite\(vault, (\".*?\"),", code)),
                         {'"scan.json"', '"state.json"', '"pojmy.tsv"', '"manifest.json"'})

    def test_index_is_no_way_out(self):
        for target in ("Škola/Bio", "Osobní"):
            (self.vault / target).mkdir(exist_ok=True)
            self.junction(self.index, self.vault / target)
            self.assertIn("nezapisuje", self.brain("scan", code=2)["chyba"])
            self.assertFalse(list((self.vault / target).glob("*.json")))
            (os.rmdir if os.name == "nt" else os.unlink)(self.index)

    def test_school_and_data_stay_byte_identical(self):
        self.clone(kresby=True)
        self.file("_DATA/Attachments/cyklus.svg", "<svg>\r\n</svg>\n")
        self.file("_DATA/Attachments/cyklus.md", DRAWING)
        self.note("Bio/kresba.md", DRAWING)
        self.concept("ATP", "![[cyklus]]")
        before = self.snapshot()
        self.assertEqual(len(before), 8)
        self.process_all()
        for args in (["scan"], ["index"], ["check"], ["finish"], ["finish"]):
            self.brain(*args)
        (self.vault / "secondbrain/pojmy/ATP.md").unlink()
        self.concept("ADP")
        self.brain("finish")
        self.assertEqual(self.snapshot(), before)

    def test_edit_between_scan_and_done_stays_changed(self):
        ident = self.scan()["nova"][0]["id"]
        self.note("Bio/Buňka.md", "nový text")
        self.brain("done", ident)
        self.assertScan(zmenena=["Bio/Buňka.md"])
        self.brain("done", ident, code=1)       # an id of the older version is refused now
        self.assertScan(zmenena=["Bio/Buňka.md"])

    def test_crash_while_writing_keeps_the_old_state(self):
        self.process_all()
        old = (self.index / "state.json").read_bytes()
        for broken in ("os.replace", "os.fsync"):
            with mock.patch(broken, side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
                brain.write(brain.find_vault(self.script), "state.json", "{}")
            self.assertEqual((self.index / "state.json").read_bytes(), old)
        self.assertScan()

    def test_damaged_state_is_said_and_kept(self):
        self.process_all()
        for bad in (b'{"a": "b', b"", b"[]", b"\xff\xfe"):
            (self.index / "state.json").write_bytes(bad)
            for args in (["scan"], ["done", "x"]):
                self.assertIn("poškozený", self.brain(*args, code=2)["chyba"])
            self.assertEqual((self.index / "state.json").read_bytes(), bad)

    def test_unreadable_note_or_missing_folder_is_not_deleted(self):
        self.process_all()
        vault = brain.find_vault(self.script)
        with mock.patch.object(brain, "read_note", side_effect=PermissionError):
            code, data, _ = brain.scan(vault, 5)
        self.assertEqual((code, data["pocty"]["smazana"], data["necitelne"]), (1, 0, ["Škola/Bio/Buňka.md"]))
        self.file("secondbrain/scripts/config.json", '{"zdroje": [{"nazev": "x", "slozka": "Jinde"}]}')
        self.assertIn("nejde najít", self.brain("scan", code=2)["chyba"])
        for folder in ("secondbrain/pojmy", "../x", "C:/x", ".", ""):
            self.file("secondbrain/scripts/config.json", json.dumps({"zdroje": [{"nazev": "x", "slozka": folder}]}))
            self.assertIn("nemůže", self.brain("scan", code=2)["chyba"])
        self.file("secondbrain/scripts/config.json", '{"zdroje": []}')
        self.assertIn("žádná složka", self.brain("scan", code=2)["chyba"])


class Public(Case):
    def test_only_the_list_goes_out(self):
        self.clone(kresby=True)
        private = ["Škola/Deník Jiřího.md", "Osobní/Žaneta č. 1.md", "secondbrain/index/konflikty.md", "ěščřžýáíé.md",
                   "secondbrain/index/tajné.txt", "_DATA/Attachments/důvěrná.svg", "_DATA/Attachments/foto Žanety.png",
                   "_DATA/Attachments/cyklus.md", "_DATA/kůň.svg", "secondbrain/pojmy/.space/úkol.md", "secondbrain/pojmy/.ú.md"]
        for name in private:
            self.file(name, f"tajné {name}")
        for name in ("cyklus", "vazba.excalidraw", "Štěpení"):
            self.file(f"_DATA/Attachments/{name}.svg", f"<svg>\r\n{name}\n</svg>")
        self.concept("ATP", "![[cyklus|300]] ![[vazba.excalidraw]] ![[_DATA/Attachments/Štěpení.md#část]] ![[foto Žanety.png]]\n"
                            "![[kůň]] ![[../kůň]] ![[Osobní/Žaneta č. 1]] ![[není]] `![[důvěrná]]`")
        self.concept(unicodedata.normalize("NFD", "Žlutý kůň"))
        self.process_all()
        self.assertTrue(self.finish() is True)
        pictures = [f"_DATA/Attachments/{n}.svg" for n in ("cyklus", "vazba.excalidraw", "Štěpení")]
        notes = ["secondbrain/index/manifest.json", "secondbrain/pojmy/ATP.md", "secondbrain/pojmy/Žlutý kůň.md"]
        self.assertEqual(self.tree(), sorted(pictures + notes))
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(json.loads((self.web / notes[0]).read_bytes()), ["ATP.md", "Žlutý kůň.md"])
        for name in pictures:                   # byte for byte, on the disk and in the commit
            blob = subprocess.run(["git", "show", f"HEAD:{name}"], cwd=self.web, env=self.env, capture_output=True).stdout
            self.assertEqual({blob, (self.web / name).read_bytes()}, {(self.vault / name).read_bytes()})
        self.assertEqual(self.finish(), "žádné změny")
        self.config(kresby="true")              # only a real true counts
        self.finish()
        self.assertEqual(self.tree(), notes)
        for commit in self.git("rev-list", "--all").split():
            self.assertLessEqual(set(self.tree(commit)), {*pictures, *notes})
        history = self.git("log", "--all", "-p", "--format=%B")
        self.assertNotIn("tajné", history)
        self.assertNotIn("Deník", history)

    def test_the_persons_work_over_there_stays(self):
        self.clone()
        (self.web / "smazat.md").write_text("x")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "more")
        (self.web / "index.html").write_text("staged\n", newline="\n")
        (self.web / "nový.md").write_text("staged")
        self.git("add", "index.html", "nový.md")
        self.git("rm", "-q", "--cached", "smazat.md")
        (self.web / "index.html").write_text("staged\nnot staged\n", newline="\n")
        config = (self.web / ".git/config").read_bytes()
        look = [["diff", "--cached"], ["diff"], ["status", "--porcelain"]]
        before = [self.git(*args) for args in look]
        self.concept("ATP")
        self.assertTrue(self.finish() is True)
        self.assertEqual([self.git(*args) for args in look], before)
        self.assertEqual(self.git("show", "--name-only", "--format=").split(),
                         ["secondbrain/index/manifest.json", "secondbrain/pojmy/ATP.md"])
        self.assertEqual((self.web / ".git/config").read_bytes(), config)
        self.assertEqual(self.git("remote"), "")

    def test_gone_and_renamed_concepts(self):
        self.clone()
        for name in ("ATP", "Buněčné dýchání", "dna"):
            self.concept(name)
        self.finish()
        self.git("rm", "-q", "secondbrain/pojmy/ATP.md")        # the person has already staged this one
        for name in ("ATP", "Buněčné dýchání", "dna"):
            (self.vault / f"secondbrain/pojmy/{name}.md").unlink()
        self.concept("DNA", "nový text")
        self.finish()
        files = ["secondbrain/index/manifest.json", "secondbrain/pojmy/DNA.md"]
        self.assertEqual((self.tree(), self.git("status", "--porcelain")), (files, ""))
        self.assertEqual(os.listdir(self.web / "secondbrain/pojmy"), ["DNA.md"])

    def test_shorter_concept_is_a_notice(self):
        self.clone()
        for i in range(12):
            self.concept(f"P{i:02}", "řádek\n" * 9)
        self.concept("Delší", "a")
        self.assertNotIn("upozorneni", self.brain("finish"))
        for i in range(12):
            self.concept(f"P{i:02}", "řádek\n" * 4)
        self.concept("Delší", "a\nb")
        data = self.brain("finish")
        self.assertEqual(data["upozorneni"], [f"P{i:02}.md: ubylo 5 řádků" for i in range(10)] + ["a další: 2"])
        self.assertEqual((data["nalezu"], data["kod"]), (0, 0))

    def test_not_set(self):
        self.concept("ATP")
        for web in ("", None):
            if web is None:         # config.json from before
                self.file("secondbrain/scripts/config.json", '{"zdroje": [{"nazev": "Škola", "slozka": "Škola"}]}')
            self.assertIn("není nastavená", self.finish())
        self.assertTrue((self.index / "manifest.json").exists())
        self.assertFalse(list(self.vault.rglob(".git")))

    def test_wrong_public_folder(self):
        self.clone()
        self.concept("ATP")
        places = {"neexistuje": [self.box / "nikde", "relativní", self.web / "index.html"], "ležet": [
            self.vault, self.vault / "Škola", self.vault / "nový web", self.box], "index.html": [self.box / "prázdná"],
            "klon": [self.box / "bez gitu", self.web / "tests"]}
        for folder in (self.vault / "nový web", self.box / "prázdná", self.box / "bez gitu"):
            folder.mkdir()
        for folder in (self.box / "bez gitu", self.web / "tests"):
            (folder / "index.html").write_text("web")
        for word, folders in places.items():
            for folder in folders:
                self.config(folder)
                (self.index / "manifest.json").unlink(missing_ok=True)
                self.refused(word)
                self.assertTrue((self.index / "manifest.json").exists())        # the vault's own index is fresh
        self.junction(self.box / "zkratka", self.vault / "nový web")
        self.config(self.box / "zkratka")
        self.refused("ležet")

    def test_what_does_not_belong_over_there(self):
        self.clone()
        self.concept("ATP")
        self.finish()
        self.concept("ADP")
        for name in ("secondbrain/state.json", "secondbrain/index/scan.json", "secondbrain/pojmy/obr.png", "_DATA/x.md",
                     "secondbrain/pojmy/Bio/B.md", "secondbrain/pojmy/Cizí.md", "_DATA/Attachments/foto.png"):
            path = self.web / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x")
            self.refused(name if "Bio" not in name else "secondbrain/pojmy/Bio")
            path.unlink()
            if "Bio" in name:
                path.parent.rmdir()
        for link, name in ((self.web / "secondbrain/pojmy/Odkaz.md", "Odkaz.md"), (self.web / "_DATA/Attachments", "_DATA")):
            if link.exists():
                link.rmdir()
            self.junction(link, self.vault / "Škola/Bio")
            self.refused(name)
            (os.rmdir if os.name == "nt" else os.unlink)(link)
        (self.web / "secondbrain/pojmy/.brain.tmp").write_text("half")      # left by a crash of ours
        self.assertTrue(self.finish() is True)
        self.assertEqual(len(self.tree()), 3)

    def test_what_does_not_belong_in_pojmy(self):
        self.clone()
        self.concept("ATP")
        self.finish()
        pojmy = self.vault / "secondbrain/pojmy"
        for name, word in (("obr.png", "obr.png"), ("Bio/B.md", "Bio"), ("Prázdný.md", "Prázdný.md je prázdný"),
                           (unicodedata.normalize("NFD", "Žába.md"), "Žába.md) se liší jen")):
            self.concept("Žába", "[[ATP]]")
            path = self.file(f"secondbrain/pojmy/{name}", "---\nstatus: ok\n---\n\n" if "z" in name else "text")
            self.refused(word)
            path.unlink()
            if "/" in name:
                path.parent.rmdir()
        self.assertEqual(self.brain("check")["nalezu"], 0)
        self.file("secondbrain/pojmy/Bio/B.md", "text")
        self.assertEqual([where for where, _ in self.findings()], ["Bio/B.md"])
        shutil.rmtree(pojmy)
        self.refused("chybí 1 z 1 pojmů")
        self.junction(pojmy, self.vault / "Škola/Bio")
        self.refused("odkaz jinam")

    def test_names_that_differ_only_in_case(self):
        self.concept("ATP")
        vault = brain.find_vault(self.script)
        concept = brain.load_concepts(vault)[0]
        twin = brain.SimpleNamespace(**{**vars(concept), "file": "atp.md"})
        with mock.patch.object(brain, "load_concepts", return_value=[concept, twin]), self.assertRaises(brain.Stop) as e:
            brain.to_publish(vault)
        self.assertIn("atp.md", str(e.exception))

    def test_ignored_there(self):
        self.clone()
        self.git("config", "status.showUntrackedFiles", "no")
        self.concept("ATP")
        (self.web / ".gitignore").write_text("secondbrain/\n")
        self.refused(".gitignore")
        (self.web / ".gitignore").write_text("*.txt\n")
        self.assertTrue(self.finish() is True)
        (self.web / ".gitignore").write_text("secondbrain/\n")      # ignored later, although Git knows the files
        self.concept("ATP", "nový text")
        self.refused(".gitignore")

    def test_odd_git_settings_and_unfinished_merge(self):
        self.clone()
        self.git("config", "core.safecrlf", "true")
        self.git("config", "commit.gpgsign", "true")
        self.git("config", "gpg.program", "neni-tu")
        self.concept("ATP", "a\r\nb")
        self.assertTrue(self.finish() is True)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.concept("ADP")
        (self.web / ".git/MERGE_HEAD").write_text(self.git("rev-parse", "HEAD"), newline="\n")
        self.refused("rozdělaného")

    def test_only_concepts_go_out(self):
        self.clone()
        self.concept("ATP")
        self.finish()
        path = self.vault / "secondbrain/pojmy/Cizí.md"
        kresba = DRAWING.replace("---\n\n", "---\nstatus: ok\n", 1)
        for text in ("dnes jsem byl smutný\n", DRAWING, kresba, "---\nstatus: rozepsané\n---\ntext\n", "---\na: b\n---\ntext\n"):
            self.file(path, text)
            self.refused("Cizí.md je kresba" if text == kresba or text == DRAWING else "Cizí.md nemá v hlavičce status")
            self.assertIn("Cizí.md", [where for where, _ in self.findings()])
        path.unlink()
        os.link(self.vault / "Škola/Bio/Buňka.md", path)
        self.refused("Cizí.md")
        path.unlink()
        self.file("secondbrain/index/konflikty.md", "- [[ADP]]")
        self.concept("ADP", status="conflict")
        self.assertTrue(self.finish() is True)

    def test_commit_of_the_person_in_between(self):
        self.clone()
        self.concept("ATP")
        (self.web / "index.html").write_text("nová verze\n", newline="\n")
        (self.web / "nový.txt").write_text("staged")
        self.git("add", "-A")
        real = brain.git

        def git(web, *args, **more):
            if args[0] in ("commit", "update-ref"):
                self.git("commit", "-q", "-m", "moje", "--", "index.html")
            return real(web, *args, **more)

        with mock.patch.object(brain, "git", git), mock.patch.dict(os.environ, self.env, clear=True):
            code, data, _ = brain.publish(brain.find_vault(self.script))
        self.assertEqual(self.git("show", "HEAD:index.html"), "nová verze\n")
        self.assertEqual((code, data["web"]["ulozeno"]), (1, False))
        self.assertIn("zkus to znovu", data["web"]["duvod"])
        self.assertTrue(self.finish() is True)
        self.assertEqual(self.git("log", "--format=%s"), "Second brain: aktualizace pojmů\nmoje\nstart\n")
        self.assertEqual(self.git("show", "HEAD:index.html"), "nová verze\n")
        self.assertEqual(self.git("status", "--porcelain"), 'A  nový.txt\n')

    def test_hooks_there_do_not_run(self):
        self.clone()
        self.concept("ATP")
        (self.web / "tajné.txt").write_text("soukromé")
        for name in ("pre-commit", "post-index-change", "reference-transaction"):
            hook = self.web / ".git/hooks" / name
            hook.parent.mkdir(exist_ok=True)
            hook.write_bytes(b'#!/bin/sh\n[ "$INNER" ] && exit 0\nexport INNER=1\ntouch ran\ngit add -A\n')
            hook.chmod(0o755)
        self.assertTrue(self.finish() is True)
        self.assertEqual(self.tree(), ["secondbrain/index/manifest.json", "secondbrain/pojmy/ATP.md"])
        self.assertFalse((self.web / "ran").exists())

    def test_first_commit_of_an_empty_clone(self):
        self.web.mkdir()
        (self.web / "index.html").write_text("web")
        self.git("init", "-q")
        self.git("add", "index.html")
        self.config()
        self.concept("ATP")
        self.assertTrue(self.finish() is True)
        self.assertEqual(self.tree(), ["secondbrain/index/manifest.json", "secondbrain/pojmy/ATP.md"])
        self.assertEqual(self.git("status", "--porcelain"), "A  index.html\n")
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1\n")

    def test_vanished_concepts(self):
        self.clone(kresby=True)
        self.file("_DATA/Attachments/cyklus.svg", "<svg/>")
        for i in range(14):
            self.concept(f"P{i:02}", "![[cyklus]]" if i == 13 else "")
        self.finish()
        paths = [self.vault / f"secondbrain/pojmy/P{i:02}.md" for i in range(14)]
        for path in (paths[0], paths[13]):
            path.unlink()
        self.concept("P01")
        self.assertEqual(self.brain("finish")["upozorneni"], [
            "cyklus.svg: kresba smazaná z webu", "P00.md: zmizel z vaultu", "P13.md: zmizel z vaultu"])
        for path in paths[1:7]:                     # six of twelve are not more than half
            path.unlink()
        self.assertEqual(len(self.brain("finish")["upozorneni"]), 6)

    def test_most_concepts_vanished(self):
        self.clone()
        paths = [self.concept(f"P{i:02}") for i in range(13)]
        self.finish()
        for path in paths[1:8]:
            path.unlink()
        self.refused("chybí 7 z 13 pojmů")
        for path in paths[1:8]:                     # what the answer says: the person deletes them and commits
            (self.web / "secondbrain/pojmy" / path.name).unlink()
        self.assertIn("chybí 7 z 13 pojmů", self.finish(code=1))
        self.git("commit", "-q", "-a", "-m", "smazáno schválně")
        self.assertTrue(self.finish() is True)
        self.assertEqual(json.loads((self.web / "secondbrain/index/manifest.json").read_bytes()),
                         ["P00.md"] + [f"P{i:02}.md" for i in range(8, 13)])
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_one_drawing_written_in_two_ways(self):
        self.clone(kresby=True)
        self.file("_DATA/Attachments/Kresba.svg", "<svg/>")
        self.concept("ADP", "![[Kresba]]")
        self.concept("ATP", "![[kresba]] ![[Kresba|300]]")
        self.refused("Kresba.svg (pojem ADP.md) a _DATA/Attachments/kresba.svg (pojem ATP.md)")
        self.concept("ATP", "![[Kresba]] ![[Kresba|300]]")
        self.assertTrue(self.finish() is True)
        self.assertIn("_DATA/Attachments/Kresba.svg", self.tree())

    def test_lock_is_said_before_anything_changes(self):
        self.clone()
        self.concept("ATP")
        lock = self.web / ".git/index.lock"
        lock.write_text("")
        self.refused(f"smaž soubor {lock}")
        lock.unlink()
        self.assertTrue(self.finish() is True)

    def test_missing_name_is_said_before_anything_changes(self):
        self.clone()
        self.concept("ATP")
        settings = (self.box / "gitconfig").read_text(encoding="utf-8")
        (self.box / "gitconfig").write_text("[user]\n useConfigOnly = true\n", encoding="utf-8")
        self.refused("vyplň je v GitHub Desktop: Settings, Git")
        (self.box / "gitconfig").write_text(settings, encoding="utf-8")
        self.assertTrue(self.finish() is True)

    def test_half_written_file_is_cleaned_up(self):
        self.clone()
        self.concept("ATP")
        self.finish()
        left = [self.web / folder / ".brain.tmp" for folder in ("secondbrain/pojmy", "secondbrain/index")]
        for path in left:
            path.write_text("half")
        self.assertEqual(self.finish(), "žádné změny")
        self.assertFalse([path for path in left if path.exists()])

    def test_foreign_file_only_in_the_last_commit(self):
        self.clone()
        self.concept("ATP")
        for name in ("secondbrain/index/state.json", "_DATA/deník.md", "secondbrain/pojmy/Bio/B.md"):
            path = self.web / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("tajné")
            self.git("add", "-A")
            self.git("commit", "-q", "-m", "oops")
            shutil.rmtree(self.web / name.split("/")[0])
            self.refused(name)
            self.git("add", "-A")
            self.git("commit", "-q", "-m", "pryč")
        self.assertTrue(self.finish() is True)

    def test_other_branch_is_said(self):
        self.clone()
        self.concept("ATP")
        self.assertNotIn("upozorneni", self.brain("finish"))
        self.git("checkout", "-q", "-b", "pokus/a")
        self.concept("ADP")
        self.assertEqual(self.brain("finish")["upozorneni"], ["uloženo do větve pokus/a, web je ve větvi main"])
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/pokus/a")
        self.concept("AMP")
        self.assertNotIn("upozorneni", self.brain("finish"))
        self.git("checkout", "-q", "main")
        self.concept("GTP")
        self.assertIn("uloženo do větve main, web je ve větvi pokus/a", self.brain("finish")["upozorneni"])

    def test_git_has_no_time_limit(self):
        self.assertNotIn("timeout", Path(brain.__file__).read_text(encoding="utf-8"))


class Everyday(Case):
    def test_changed_moved_deleted(self):
        for name in "abc":
            self.note(f"Bio/{name}.md", f"text {name}")
        self.process_all()
        self.assertScan()
        self.concept("C", "[[Škola/Bio/c#Nadpis]] [[Škola/Bio/a]]")
        self.note("Bio/a.md", "jiný")
        (self.vault / "Škola/Bio/b.md").unlink()
        (self.vault / "Škola/Bio/c.md").rename(self.vault / "Škola/c nový.md")
        self.assertScan(zmenena=["Bio/a.md"], smazana=["Bio/b.md"], presunuta=["c nový.md"])
        data = self.scan()
        self.assertEqual((data["presunuta"][0]["pojmy"], data["zmenena"][0]["pojmy"]), (["C.md"], ["C.md"]))
        self.process_all()
        self.assertScan()

    def test_names_line_ends_and_long_paths(self):
        long = "/".join(["dlouhý název složky " + str(i) * 25 for i in range(8)]) + "/x.md"
        names = ["C# základy.md", "C++ a + b.md", unicodedata.normalize("NFD", "Žlutý kůň.md"), "prázdný.md", long]
        for name in names:
            self.note(name, "" if name == "prázdný.md" else f"{name}\r\nřádek\r\n")
        self.assertEqual(len(self.scan()["nova"]), 6)
        self.process_all()
        self.note(names[0], f"\ufeff{names[0]}\nřádek\n")
        state = (self.index / "state.json").read_text(encoding="utf-8")
        self.assertIn("Žlutý kůň", state)       # kept composed, so a vault from macOS matches
        self.assertScan()

    def test_folder_notes_and_drawings_are_left_out(self):
        self.note("Bio/Bio.md", "---\nsticker:\naliases: []\n---\n")
        self.note("Chemie/Chemie.md", "---\nsticker: emoji//1f9ea\ncolor: var(--mk-color-red)\n---\n")
        self.note("Škola.md", "")
        self.note("ATP/ATP.md", "ATP = energie")
        self.note("Bio/kresba.md", DRAWING)
        self.note("Bio/kresba2.md", DRAWING.replace("\n", "\r\n") + "x" * 5000)
        self.note("Bio/o kreslení.md", "---\na: b\n---\nexcalidraw-plugin: parsed")
        self.note("DNA/DNA.md", "---\ndefinice: nositelka informace\n---\n")
        self.note("RNA/RNA.md", "---\nRNA je jednovláknová.\nTypy: mRNA, tRNA\n---\n")
        self.note("Gen/Gen.md", "---\n# úsek DNA\n---\n")
        self.assertScan(nova=["ATP/ATP.md", "Bio/Buňka.md", "Bio/o kreslení.md", "DNA/DNA.md", "Gen/Gen.md", "RNA/RNA.md"])
        data = self.brain("scan")
        self.assertEqual((data["pocty"]["vynechano"], data["kresby"]), (5, ["Škola/Bio/kresba.md", "Škola/Bio/kresba2.md"]))
        for i in range(10):
            self.note(f"kresba {i}.md", DRAWING)
        self.assertEqual(self.brain("scan")["kresby"][9:], ["Škola/kresba 7.md", "a další: 2"])
        run = subprocess.run([sys.executable, str(self.script), "scan"], env=self.env, capture_output=True, encoding="utf-8")
        self.assertIn("Vynechané kresby: 12\n  Škola/Bio/kresba.md\n", run.stdout)

    def test_folder_note_with_many_properties_is_read_at_once(self):
        """In another process, because a runaway pattern cannot be stopped from inside."""
        code = "import runpy, sys; print(runpy.run_path(sys.argv[1])['is_empty_folder_note']('F/F.md', sys.stdin.buffer.read()))"
        lines = "".join(f"banner_{i}:\n" for i in range(40)) + "a:" + " " * 50000 + "\n"
        for end, answer in (("---\n", "True"), ("tags: x\n---\n", "False"), ("tags: x", "False"), ("", "False")):
            run = subprocess.run([sys.executable, "-c", code, str(SCRIPTS / "brain.py")], capture_output=True, timeout=5,
                                 input=f"---\n{lines}{end}".encode())
            self.assertEqual(run.stdout.decode().strip(), answer, run.stderr)

    def test_limit(self):
        for i in range(11):
            self.note(f"{i:02}.md", "žlutá")
        data = self.brain("scan")
        self.assertEqual((len(data["nova"]), data["pocty"]["nova"], data["ceka"]["zapisku"]), (5, 12, 7))
        self.brain("done", *[n["id"] for n in data["nova"]])
        self.assertEqual(self.brain("scan")["pocty"]["nova"], 7)

    def test_index(self):
        self.concept("ATP", "Def\tinice\x85na\u2028řádku", aliases='"a\\tb", c')
        self.concept("Žula")
        self.brain("index")
        lines = (self.index / "pojmy.tsv").read_bytes().decode("utf-8").splitlines()
        self.assertEqual(lines[:2], ["name\taliases\tpredmet\tdefinice\tsoubor",
                                     "ATP\ta b | c\tBiologie\tDef inice na řádku\tATP.md"])
        self.assertEqual(len(lines), 3)
        self.assertEqual(json.loads((self.index / "manifest.json").read_bytes()), ["ATP.md", "Žula.md"])

    def test_finish_marks_notes_too(self):
        ident = self.scan()["nova"][0]["id"]
        self.concept("ATP")
        data = self.brain("finish", ident)
        self.assertEqual((data["oznaceno"], data["pojmu"], data["nalezu"]), (1, 1, 0))
        self.assertScan()
        self.assertEqual(self.brain("finish", "neznam", code=1)["nezname"], ["neznam"])

    def test_find(self):
        self.concept("ATP", "hlavní přenašeč energie v buňce", aliases="adenosintrifosfát")
        self.concept("Buňka", "základní jednotka")
        self.concept("Žlázy", "vylučují látky")
        self.assertEqual(self.brain("find", "BUN", "zlaz")["pojmy"],
                         ["Buňka.md: základní jednotka", "Žlázy.md: vylučují látky", "ATP.md: hlavní přenašeč energie v buňce"])
        self.assertEqual(self.brain("find", "adenosin")["nalezeno"], 1)
        self.assertEqual(self.brain("find", "husit", "")["nalezeno"], 0)
        for i in range(40):
            self.concept(f"Buňka {i}")
        data = self.brain("find", "buňk")
        self.assertEqual((data["nalezeno"], len(data["pojmy"])), (41, 30))

    def test_check(self):
        self.note("C# základy.md", "x")
        self.concept("ATP", "- [[ADP|adp]] — důvod\n[[Škola/C# základy#Úvod]] [[#Nadpis]] `[[kód]]`\n"
                            "![[wdadfafw]] ![[kresba.excal]] ![[obrázek|300]] ![[Škola/Pryč]]\n[[Robert Hooke]]\n#vložit portrét")
        self.concept("ADP", status="conflict", aliases="CO, difosfát")
        self.concept("Kobalt", aliases="Co")
        self.file("secondbrain/index/konflikty.md", "- [[ADP]] — dvě verze")
        self.assertEqual(self.findings(code=0), [])
        self.file("secondbrain/index/konflikty.md", "")
        self.concept("Kobalt", "[[Nic]]\n[[Škola/Pryč#Nadpis]]", aliases="Difosfát")
        self.file("secondbrain/pojmy/X.md", "bez hlavičky")
        self.assertEqual(self.findings(), [
            ("ADP.md", "má status conflict, ale chybí v konflikty.md"), ("Kobalt.md:7", "[[Nic]] nikam nevede"),
            ("Kobalt.md:8", "[[Škola/Pryč#Nadpis]] nikam nevede"), ("X.md:1", "chybí hlavička mezi dvěma řádky ---"),
            ("X.md", "nemá v hlavičce status: ok ani status: conflict"),
            ("ADP.md", "název „difosfát“ má i Kobalt.md")])


class Format(unittest.TestCase):
    def test_example_in_the_docstring(self):
        text = brain.__doc__.split("nowhere else:\n")[1].split("\nKeys are")[0]
        c = brain.read_concept("ATP.md", "\n".join(line[4:] for line in text.split("\n")))
        self.assertEqual((c.name, c.aliases, c.subjects, c.status, c.definition, c.problems), (
            "ATP", ["adenosintrifosfát", "ATP, molekula"], ["Biologie"], "ok", "hlavní přenašeč energie v buňce", []))
        self.assertEqual([t for _, t in c.links], ["Mitochondrie", "Škola/Biologie/Buňka#Energie"])

    def test_the_users_sample_note(self):
        c = brain.read_concept("Cytologie.md", SAMPLE)
        self.assertEqual((c.subjects, c.links, c.problems), (["Biologie"], [], []))     # its [[...]] are places for pictures
        self.assertEqual(c.definition, "všechny živé systémy jsou tvořeny buňkami a jejich produkty")
        text = SAMPLE.replace("- např. *váleč koulivý*", "[[Váleč]]").replace("(ang) <br>", "[[Anglie]]").replace("zakon1", "x")
        c = brain.read_concept("Cytologie.md", text)
        self.assertEqual([t for _, t in c.links], ["Váleč"])        # columns are content, chronos is not
        self.assertEqual(c.definition, "biologický obor zkoumající anatomii buněk, jejich strukturu a tvar")

    def test_header(self):
        lines = ["---", "", "Předmět: a", "sekundarni_tema:", "- x: y", "Téma: [a, 'b, c'] # d", "name: Vektor: úvod C#",
                 "x: |", "  text", "Predmet: b", 'y: "a', "status: ok", "---"]
        values, end, problems = brain.read_header(lines)
        self.assertEqual({k: v for k, v in values.items() if v}, {
            "predmet": "a", "sekundarnitema": ["x: y"], "tema": ["a", "b, c"], "name": "Vektor: úvod C#", "status": "ok"})
        self.assertEqual(([n for n, _ in problems], end), ([8, 9, 10, 11], 13))

    def test_broken_list_is_answered_at_once(self):
        """In another process, because a runaway pattern cannot be stopped from inside."""
        code = ("import runpy, sys; value_of = runpy.run_path(sys.argv[1])['value_of']\nfor text in sys.argv[2:]:\n"
                "    try: print(value_of(text))\n    except ValueError: print('broken')")
        words = ",    ".join(f"slovo{i}" for i in range(60))
        run = subprocess.run([sys.executable, "-X", "utf8", "-c", code, str(SCRIPTS / "brain.py"), f"[{words}", f"[{words}, H [+]]",
                              "[a b , \"c, d\" , 'e' , ]"], capture_output=True, encoding="utf-8", timeout=10)
        self.assertEqual(run.stdout.split("\n"), ["broken", "broken", "['a b', 'c, d', 'e']", ""])


if __name__ == "__main__":
    unittest.main()
