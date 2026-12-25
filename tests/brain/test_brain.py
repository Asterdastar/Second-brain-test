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
import time
import unittest
import unicodedata
import zipfile
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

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
        self.file("secondbrain/scripts/index.html", f"<body>\n{brain.PLACE}\n<script>1</script></body></html>\n")
        self.note("Bio/Buňka.md", "# Buňka\n\n## Energie\nATP ![[smhsmt.excal]]\n")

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
        run = subprocess.run([sys.executable, str(self.script), *args, "--json"], cwd=self.box,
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

    def junction(self, link, target):
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, check=True)
            self.addCleanup(lambda: os.path.lexists(link) and os.rmdir(link))
        else:
            link.symlink_to(target)


class Safety(Case):
    def test_source_folder_cannot_be_written(self):
        """All writing goes through write() into secondbrain/, and only old copies of ours are deleted."""
        code = Path(brain.__file__).read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'.*(?:"[wax]b?"|\.write_|os\.(?:remove|rename|unlink|rmdir)|\.rename|shutil).*', code), [
            '        with open(temporary, "wb") as f:', '        with zipfile.ZipFile(memory, "w", zipfile.ZIP_DEFLATED) as z:'])
        self.assertEqual(re.findall(r".*\bput\(.*|.*\.unlink\(.*", code), [
            "def put(target, data):", '    put(target, data if isinstance(data, bytes) else data.encode("utf-8", "replace"))',
            "            old.unlink(missing_ok=True)"])
        self.assertEqual(set(re.findall(r'\bwrite\(vault, f?"(.*?)[".{]', code)), {"index/scan", "index/state", "index/pojmy", "index/chybi", "mapa", "zalohy/"})

    def test_index_is_no_way_out(self):
        for target in ("Škola/Bio", "Osobní"):
            (self.vault / target).mkdir(exist_ok=True)
            self.junction(self.index, self.vault / target)
            self.assertIn("nezapisuje", self.brain("scan", code=2)["chyba"])
            self.assertFalse(list((self.vault / target).glob("*.json")))
            (os.rmdir if os.name == "nt" else os.unlink)(self.index)

    def test_school_and_data_stay_byte_identical(self):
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
                brain.write(brain.find_vault(self.script), "index/state.json", "{}")
            self.assertEqual((self.index / "state.json").read_bytes(), old)
        self.assertScan()

    def test_damaged_state_is_said_and_kept(self):
        self.process_all()
        for bad in (b'{"a": "b', b'{"a": 1}', b"", b"[]", b"\xff\xfe"):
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


class Map(Case):
    def inside(self):
        page = (self.vault / "secondbrain/mapa.html").read_text(encoding="utf-8")
        self.assertTrue(page.endswith("</script>\n<script>1</script></body></html>\n"))
        self.assertEqual(page.count("</script>"), 2)
        return json.loads(page.split('id="vaultData">')[1].split("</script>")[0])

    def copies(self):
        out = []
        for path in sorted((self.vault / "secondbrain/zalohy").glob("*")):
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                out.append(sorted(z.namelist()))
        return out

    def test_the_map_holds_every_concept_word_for_word(self):
        text = "a</script><script>alert(1)</script><!-- \\1 \\g<0> \u2028 $& ěšč"
        self.concept("ATP", text)
        self.concept(unicodedata.normalize("NFD", "Žlutý kůň"), "\r\nb")
        self.assertEqual(self.brain("finish")["mapa"], {"ulozeno": True})
        data = self.inside()
        self.assertEqual(list(data["pojmy"]), ["ATP.md", "Žlutý kůň.md"])
        self.assertIn(text, data["pojmy"]["ATP.md"])
        self.assertEqual(data["obrazky"], {})

    def test_only_concepts_get_in(self):
        for name in ("Osobní/deník.md", "secondbrain/index/konflikty.md", "secondbrain/pojmy/.skrytý.md", "_DATA/x.md"):
            self.file(name, "tajné")
        self.note("Bio/tajné.md", "tajné")
        self.concept("ATP")
        self.brain("finish")
        self.assertNotIn("tajné", json.dumps(self.inside(), ensure_ascii=False))

    def test_pictures_are_found_like_in_obsidian(self):
        for name in ("_DATA/Attachments/kresba 1.svg", "Škola/Bio/vazba.excalidraw.svg", "_DATA/foto.PNG", "Jinde/graf.svg",
                     "_DATA/Attachments/graf.svg", "secondbrain/web/ne.svg", ".obsidian/ne.svg"):
            self.file(name, "<svg/>")
        self.file("_DATA/Attachments/stará.md", DRAWING)
        os.utime(self.file("_DATA/Attachments/stará.svg", "<svg/>"), (1, 1))
        self.concept("ATP", "![[Kresba 1|300]] ![[Škola/Bio/vazba.excalidraw.md#část]] ![[foto.png]] ![[graf]] ![[stará]] ![[ne]]")
        data = self.brain("finish")
        self.assertEqual(data["upozorneni"], ["ATP.md: obrázků ![[graf]] je ve vaultu víc, v mapě je _DATA/Attachments/graf.svg",
                                              "ATP.md: ![[stará]] je v mapě ve starší podobě, než je kresba",
                                              "ATP.md: ![[ne]] v mapě chybí, nemá obrázek"])
        self.assertEqual({k: unquote(v) for k, v in self.inside()["obrazky"].items()}, {
            "Kresba 1": "../_DATA/Attachments/kresba 1.svg", "Škola/Bio/vazba.excalidraw.md#část": "../Škola/Bio/vazba.excalidraw.svg",
            "foto.png": "../_DATA/foto.PNG", "graf": "../_DATA/Attachments/graf.svg", "stará": "../_DATA/Attachments/stará.svg"})
        self.assertIn("kresba%201.svg", self.inside()["obrazky"]["Kresba 1"])

    def test_a_drawing_named_with_its_folder(self):
        for name in ("_DATA/Bio/x.svg", "Bio/x.svg", "Stare/Bio/x.svg"):
            self.file(name, "<svg/>")
        self.concept("ATP", "![[Bio/x]]")
        self.assertNotIn("upozorneni", self.brain("finish"))
        self.assertEqual(self.inside()["obrazky"], {"Bio/x": "../Bio/x.svg"})

    def test_a_picture_of_the_same_name_is_not_taken_instead(self):
        for name in ("Osobní/Deník/image.svg", "Škola/Bio/image.svg", "Škola/Fyzika/image.svg"):
            self.file(name, "<svg/>")
        self.concept("ATP", "![[Škola/Bio/image.svg]] ![[Fyzika/image.svg]] ![[Škola/Chemie/image.svg]] ![[io/image.svg]]")
        self.assertEqual(self.brain("finish")["upozorneni"], [
            "ATP.md: ![[Škola/Chemie/image.svg]] v mapě chybí, nemá obrázek", "ATP.md: ![[io/image.svg]] v mapě chybí, nemá obrázek"])
        self.assertEqual({k: unquote(v) for k, v in self.inside()["obrazky"].items()}, {
            "Škola/Bio/image.svg": "../Škola/Bio/image.svg", "Fyzika/image.svg": "../Škola/Fyzika/image.svg"})
        self.concept("ATP", "![[image.svg]]")
        self.assertIn("je ve vaultu víc", self.brain("finish")["upozorneni"][-1])

    def test_the_copy_is_from_before_the_ai(self):
        self.brain("scan")
        self.assertEqual(self.copies(), [])
        path = self.concept("ATP", "řádek\n" * 9)
        self.concept("ADP")
        self.file("secondbrain/index/konflikty.md", "x")
        self.brain("scan")
        self.brain("scan")                          # nothing changed, no other copy
        self.assertEqual(self.copies(), [["index/konflikty.md", "pojmy/ADP.md", "pojmy/ATP.md"]])
        good = path.read_bytes()
        self.concept("ATP", "řádek\n" * 4)
        (self.vault / "secondbrain/pojmy/ADP.md").unlink()
        time.sleep(1.1)
        self.assertEqual(self.brain("finish")["upozorneni"], ["ADP.md: zmizel, je v poslední záloze", "ATP.md: ubylo 5 řádků"])
        first = sorted((self.vault / "secondbrain/zalohy").glob("*"))[0]
        with zipfile.ZipFile(first) as z:
            self.assertEqual(z.read("pojmy/ATP.md"), good)
        self.assertNotIn("upozorneni", self.brain("finish"))
        self.assertEqual(len(self.copies()), 2)

    def test_thirty_copies_and_nothing_foreign_deleted(self):
        for i in range(35):
            self.file(f"secondbrain/zalohy/2020-01-01 00.00.{i:02}.zip", b"broken")
        self.file("secondbrain/zalohy/moje.zip", b"x")
        self.concept("ATP")
        self.brain("finish")
        names = sorted(p.name for p in (self.vault / "secondbrain/zalohy").glob("*"))
        self.assertEqual((len(names), names[0], names[-1]), (31, "2020-01-01 00.00.06.zip", "moje.zip"))

    def test_the_copy_brings_the_notes_back_too(self):
        self.process_all()
        path = self.concept("ATP", "dobré")
        self.brain("scan")
        self.note("Bio/Buňka.md", "# Buňka\nnový fakt\n")
        ident = self.brain("scan")["zmenena"][0]["id"]
        self.concept("ATP", "zkažené")
        self.brain("finish", ident)
        self.assertScan()
        with zipfile.ZipFile(sorted((self.vault / "secondbrain/zalohy").glob("*"))[0]) as z:
            path.write_bytes(z.read("pojmy/ATP.md"))
            (self.index / "state.json").write_bytes(z.read("index/state.json"))
        self.assertScan(zmenena=["Bio/Buňka.md"])

    def test_damaged_copy_does_not_stop_anything(self):
        self.concept("ATP", "řádek\n" * 50)
        self.brain("scan")
        good = next((self.vault / "secondbrain/zalohy").glob("*"))
        data = good.read_bytes()
        good.unlink()
        for at in range(0, len(data), max(1, len(data) // 60)):
            bad = self.file("secondbrain/zalohy/2020-01-01 00.00.00.zip", data[:at] + bytes([data[at] ^ 255]) + data[at + 1:])
            brain.backup(brain.find_vault(self.script))
            bad.unlink()
            for p in (self.vault / "secondbrain/zalohy").glob("*"):
                p.unlink()

    def test_unreadable_concept_stops_before_notes_are_marked(self):
        ident = self.scan()["nova"][0]["id"]
        path = self.file("secondbrain/pojmy/X.md", b"\xff\xfe")
        self.brain("finish", ident, code=2)
        self.assertIn("X.md", self.brain("scan", code=2)["chyba"])
        path.unlink()
        self.assertScan(nova=["Bio/Buňka.md"])

    def test_why_there_is_no_map(self):
        self.assertIn("žádné pojmy", self.brain("finish")["mapa"]["duvod"])
        self.concept("ATP")
        self.brain("finish")
        old = (self.vault / "secondbrain/mapa.html").read_bytes()
        self.file("secondbrain/scripts/index.html", "<html>stará verze</html>")
        self.assertIn("jiné verze", self.brain("finish", code=1)["mapa"]["duvod"])
        (self.vault / "secondbrain/scripts/index.html").unlink()
        self.assertIn("chybí", self.brain("finish", code=1)["mapa"]["duvod"])
        self.assertEqual((self.vault / "secondbrain/mapa.html").read_bytes(), old)

    def test_copies_do_not_leave_the_vault(self):
        (self.vault / "Osobní").mkdir()
        self.junction(self.vault / "secondbrain/zalohy", self.vault / "Osobní")
        self.concept("ATP")
        self.assertIn("nezapisuje", self.brain("scan", code=2)["chyba"])
        self.assertEqual(list((self.vault / "Osobní").iterdir()), [])

    def test_the_real_page_has_the_place(self):
        page = (SCRIPTS.parents[1] / "index.html").read_text(encoding="utf-8")
        self.assertEqual(page.count(brain.PLACE), 1)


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
        run = subprocess.run([sys.executable, str(self.script), "scan"], capture_output=True, encoding="utf-8")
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

    LONG = "---\nPředmět: Bio\n---\n# Dýchání\n" + "".join(
        f"## Děj {i}\n" + f"- věta číslo {i} o tom, co se v buňce děje\n" * 25 + "\n" for i in range(20))

    def test_long_notes_go_by_size(self):
        self.process_all()
        self.assertGreater(len(self.LONG), 20000)
        self.note("a.md", self.LONG * 2)            # alone, although it is over the limit
        for name in ("b.md", "c.md", "d.md"):
            self.note(name, self.LONG[:12000] + name)
        seen = []
        for expected in (["Škola/a.md"], ["Škola/b.md", "Škola/c.md"], ["Škola/d.md"]):
            data = self.brain("scan")
            seen += expected
            self.assertEqual([n["cesta"] for n in data["nova"]], expected)
            self.assertEqual(data.get("ceka", {}).get("zapisku", 0), 4 - len(seen))
            self.brain("done", *[n["id"] for n in data["nova"]])
        self.assertScan()

    def test_only_what_was_added_to_an_old_note(self):
        self.note("d.md", self.LONG)
        data = self.brain("scan", "--limit", "0")["nova"]
        self.assertEqual([n["radku"] for n in data if n["cesta"] == "Škola/d.md"], [self.LONG.count("\n") - 1])
        self.process_all()
        self.concept("A", "[[Škola/d#Děj 3]]")
        self.concept("B", "[[Škola/d#Děj 4|x]]")
        self.concept("C", "[[Škola/d]]")
        text = self.LONG.replace("## Děj 4\n", "## Děj 4\n- novinka\n").replace("## Děj 5\n", "### Úplně nové\nabc\n## Děj 5\n")
        self.note("d.md", text)
        note = self.brain("scan")["zmenena"][0]
        lines = text.split("\n")
        first, last = map(int, note["radky"][0].split("-"))
        self.assertEqual((len(note["radky"]), lines[first - 1], lines[last - 2:last + 1]), (1, "## Děj 4", ["### Úplně nové", "abc", "## Děj 5"]))
        self.assertLess(note["znaku"], 1500)
        self.assertEqual(note["pojmy"], ["B.md", "C.md"])
        self.brain("done", note["id"])
        self.assertScan()
        self.note("d.md", self.LONG.replace(self.LONG[self.LONG.index("## Děj 7"):self.LONG.index("## Děj 8")], ""))
        self.brain("done", self.brain("scan")["zmenena"][0]["id"])      # Děj 4 is as it was at first, which is a change too
        self.note("d.md", self.LONG[:self.LONG.index("## Děj 7")])
        self.assertEqual(self.brain("scan")["zmenena"][0]["radky"], [])

    def test_the_same_words_under_another_heading_are_new(self):
        self.process_all()
        old = "# Mitóza\n### Počet\n- 46\n"
        self.note("a.md", old)
        self.process_all()
        self.note("a.md", old + "# Meióza\n- jiné\n### Počet\n- 46\n")
        self.assertEqual(self.brain("scan")["zmenena"][0]["radky"], ["4-7"])
        self.note("a.md", "# Výhody\n### Diesel\na\n# Nevýhody\n### Benzín\nb\n")
        self.process_all()
        self.note("a.md", "# Výhody\n### Benzín\nb\n# Nevýhody\n### Diesel\na\n")
        self.assertEqual(self.brain("scan")["zmenena"][0]["radky"], ["2-3", "5-6"])

    def test_notes_that_gave_nothing_are_said(self):
        self.process_all()
        self.note("bez.md", "jen text\n")
        self.note("m.md", "# Mitóza\na\n### Průběh\nb\n# Meióza\nc\n### Průběh\nd\n# Vzorec\n$E=mc^2$\n")
        self.note("prázdný.md", "")
        idents = [n["id"] for n in self.scan()["nova"]]
        self.concept("Mitóza", "[[Škola/m#Mitóza]] [[Škola/m#Průběh]]")
        self.assertEqual(self.brain("finish", *idents)["chybi"], ["bez.md", "m.md: Meióza", "m.md: Meióza > Průběh", "m.md: Vzorec"])
        self.concept("Meióza", "[[Škola/m#Meióza#Průběh]] [[Škola/m#Vzorec]] [[Škola/bez]] $E=mc^2$ jen text")
        self.assertNotIn("chybi", self.brain("finish", *idents))

    def test_lines_that_were_left_out_are_said(self):
        self.process_all()
        self.note("DNA.md", "---\nPředmět: Biologie molekulární\n---\n# DNA\n- dvoušroubovice ze dvou řetězců\n```chronos\n"
                            "- [1869] Friedrich Miescher izoloval nuklein\n```\n- souvisí\n- Chargaffovo pravidlo\n[[Robert Hooke]]\n#vložit portrét badatele\n")
        ident = self.scan()["nova"][0]["id"]
        path = self.concept("DNA", "ve dvoušroubovici jsou dva řetězce\n[[Škola/DNA#DNA]]")
        self.concept("Chargaffovo pravidlo", "x [[Škola/DNA#DNA]]")
        self.concept("Jiné", "1869 Friedrich Miescher nuklein")          # of another note, does not count
        self.assertEqual(self.brain("finish", ident)["chybi"], ["DNA.md: - [1869] Friedrich Miescher izoloval nuklein"])
        path.write_bytes(path.read_bytes() + "- 1869: Miescher izoloval nuklein\n".encode())
        self.assertNotIn("chybi", self.brain("finish", ident))
        self.note("DNA.md", "# DNA\n- dvoušroubovice, řetězce, 1953\n- dvoušroubovice, 2 řetězce\n")
        self.assertEqual(self.brain("finish", self.scan()["zmenena"][0]["id"])["chybi"],
                         ["DNA.md: - dvoušroubovice, řetězce, 1953"])     # known words, but the year is nowhere
        style = '```sheet\n{\n"color": "#d6a4ff",\n"fontWeight": "bold",\n"value": 28\n}\n---\n| DNA |\n--- ~ { class: \'tabulkaPozadi\' }\n```\n'
        self.note("DNA.md", f"# DNA\n{style}> [!ramecek-zelena] Dvoušroubovice\n- ![[preparát cibule|300]]\n")
        self.assertEqual(self.brain("finish", self.scan()["zmenena"][0]["id"])["chybi"], ['DNA.md: "value": 28', "DNA.md: - ![[preparát cibule|300]]"])     # no styling
        self.note("DNA.md", "# DNA\n" + "".join(f"- úplně neznámá věta {i}\n" for i in range(60)))
        chybi = self.brain("finish", self.scan()["zmenena"][0]["id"])["chybi"]
        self.assertEqual((len(chybi), chybi[-1]), (41, "a další: 20"))

    def test_sentences_that_look_like_styling_are_not_hidden(self):
        self.process_all()
        lines = ['"Slunce je středem vesmíru" tvrdil Koperník v díle z roku 1543', "- ![[mapa]] bitva u Slavkova 1805",
                 "<u>Vestfálský mír</u> ukončil válku 1648", "pH=7,35 až 7,45 v lidské krvi", "[[Karel IV.]] založil univerzitu 1348",
                 "#důležité Přemyslovci vymřeli 1306", "---- rozdělení říše 395"]
        self.note("Dějiny.md", "# Dějiny\n" + "\n".join(lines) + "\n---\nflexGrow=1\n<div style=\"width: 300px\">\n[[Robert Hooke]]\n#vložit portrét 1665\n")
        self.concept("Dějiny", "![[mapa]] [[Škola/Dějiny#Dějiny]]")
        self.assertEqual(self.brain("finish", self.scan()["nova"][0]["id"])["chybi"], [f"Dějiny.md: {line}" for line in lines])

    def test_a_drawing_that_was_left_out_is_said(self):
        self.process_all()
        self.note("m.md", "# Mitóza\ndělení buňky\n![[Schémata/mitóza|400]]\n- ![[kresba.excalidraw]]\n## Obrázek\n![[průběh]]\n")
        ident = self.scan()["nova"][0]["id"]
        self.concept("Mitóza", "dělení buňky ![[mitóza]] [[Škola/m#Mitóza]]")
        self.assertEqual(self.brain("finish", ident)["chybi"], ["m.md: - ![[kresba.excalidraw]]", "m.md: ![[průběh]]"])

    def test_what_is_missing_stays_written_down(self):
        self.process_all()
        file = self.index / "chybi.md"
        self.assertFalse(file.exists())
        self.note("a.md", "# Husité\n- bitva u Lipan 1434\n- upálení Husa 1415\n**Tábor** 30. května 1420\n")
        self.note("b.md", "nic z toho\n")
        self.concept("Husité", "[[Škola/a#Husité]]")
        first, second = [n["id"] for n in self.scan()["nova"]]
        self.brain("finish", first, second)
        self.brain("finish")
        self.assertIn("## Škola/a.md\n- bitva u Lipan 1434\n- upálení Husa 1415\n- **Tábor** 30. května 1420\n\n## Škola/b.md\n- celý zápisek\n", file.read_text(encoding="utf-8"))
        self.concept("Husité", "bitva u Lipan 1434, Tábor 30. května 1420 [[Škola/a#Husité]]")
        self.assertEqual(self.brain("finish", first)["chybi"], ["a.md: - upálení Husa 1415"])      # the same id once more
        self.assertScan()
        self.note("a.md", "# Husité\n- bitva u Lipan 1434\n- upálení Husa 1415\n**Tábor** 30. května 1420\n# Vladislav\nkrál z Polska\n")
        told = self.brain("finish", self.scan()["zmenena"][0]["id"])["chybi"]
        self.assertEqual(told, ["a.md: Vladislav"])                         # to the AI only what is new
        text = file.read_text(encoding="utf-8")
        self.assertIn("- upálení Husa 1415\n- Vladislav\n", text)          # to the person everything
        self.assertNotIn("Lipan", text)
        os.remove(self.long(self.vault / "Škola" / "b.md"))
        self.brain("finish", self.scan()["smazana"][0]["id"], code=0)
        self.assertNotIn("b.md", file.read_text(encoding="utf-8"))

    def test_other_letter_case_is_the_same_note(self):
        self.process_all()
        path = self.index / "state.json"
        path.write_text(path.read_text(encoding="utf-8").replace("Škola/Bio/", "Škola/BIO/"), encoding="utf-8")
        self.assertScan()
        self.assertIn('"Škola/Bio/Buňka.md"', path.read_text(encoding="utf-8"))

    def test_another_subject_in_the_config(self):
        self.note("Chemie/Vazba.md", "# Vazba\n")
        self.concept("ATP")
        config = self.script.with_name("config.json")
        for folder in ("Škola/Bio", "Škola/Chemie"):
            config.write_text(json.dumps({"zdroje": [{"nazev": "x", "slozka": folder}]}), encoding="utf-8")
            self.assertNotIn("nalezy", self.brain("finish"))
        self.concept("Chyba", "[[Škola/Bio/Nic#a]]")
        self.assertEqual(len(self.brain("finish", code=1)["nalezy"]), 1)
        config.write_text(json.dumps({"zdroje": [{"nazev": "x", "slozka": "škola/bio"}]}), encoding="utf-8")
        self.assertIn("malá písmena", self.brain("scan", code=2)["chyba"])

    def test_concept_named_like_a_drawing(self):
        self.file("Škola/Bio/Mitóza.md", DRAWING)
        self.file("Škola/Bio/Mitóza.svg", "<svg/>")
        self.concept("Mitóza")
        self.concept("Buňka")                                               # a note of that name is fine
        self.assertEqual([n.split(":")[0] for n in self.brain("finish")["upozorneni"]], ["Mitóza.md"])

    def test_state_of_the_first_version_still_works(self):
        self.process_all()
        state = json.loads((self.index / "state.json").read_text(encoding="utf-8"))
        self.file("secondbrain/index/state.json", json.dumps({k: v.split(" ")[0] for k, v in state.items()}))
        self.assertScan()
        self.note("Bio/Buňka.md", "# Buňka\n\n## Energie\nATP ![[smhsmt.excal]]\n## Nové\nabc\n")
        self.assertEqual(self.brain("scan")["zmenena"][0]["radky"], ["5-6"])      # only what was added

    def test_headings_without_a_concept_are_said(self):
        self.process_all()
        self.note("C# a.md", "# Hlavní\n## Energie *v* buňce\ntext\n### Děj\ntext\n## Zapomenutý\ntext\n```python\n# kód\n```\n"
                             "## Prázdný\n[[x]]\n#vložit y\n## Sloupce\n````col\n```col-md\nflexGrow=1\n===\n#### Uvnitř\ntext\n```\n````\n")
        ident = self.scan()["nova"][0]["id"]
        self.concept("ATP", "[[Škola/C# a#Energie v buňce]] [[C# a#Uvnitř|x]]")
        self.assertEqual(self.brain("finish", ident)["chybi"], ["C# a.md: Děj", "C# a.md: Zapomenutý"])
        self.assertNotIn("chybi", self.brain("finish"))
        self.note("C# a.md", "# Hlavní\n## Zapomenutý\nnové\n")
        ident = self.scan()["zmenena"][0]["id"]
        self.concept("ATP", "[[Škola/C# a#Zapomenutý]]")
        self.assertNotIn("chybi", self.brain("finish", ident))

    def test_index(self):
        self.concept("ATP", "Def\tinice\x85na\u2028řádku", aliases='"a\\tb", c')
        self.concept("Žula")
        self.brain("index")
        lines = (self.index / "pojmy.tsv").read_bytes().decode("utf-8").splitlines()
        self.assertEqual(lines[:2], ["name\taliases\tpredmet\tdefinice\tsoubor",
                                     "ATP\ta b | c\tBiologie\tDef inice na řádku\tATP.md"])
        self.assertEqual(len(lines), 3)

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
