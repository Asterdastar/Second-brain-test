"""python tests/setup/test_setup.py - setup.py on made-up vaults in a temporary folder with a made-up home folder.
The real ~/.gemini, ~/.secondbrain.json and clipboard are never touched: the clipboard is replaced in RUN below."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
OBSIDIAN = ROOT / "obsidian"
WEB = "https://mapa.jan.workers.dev"
RUN = """
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv.pop(1))
import setup
def clipboard(text):
    with open(os.environ["TEST_CLIP"], "a", encoding="utf-8") as f:
        f.write(text + "\\n")
    return os.environ["TEST_CLIP_WORKS"] == "1"
setup.to_clipboard = clipboard
sys.exit(setup.main())
"""
sys.dont_write_bytecode = True
sys.path.insert(0, str(OBSIDIAN))
import setup  # noqa: E402


class Case(unittest.TestCase):
    def setUp(self):
        self.box = Path(tempfile.mkdtemp(prefix="setup-test-")).resolve()
        self.addCleanup(shutil.rmtree, self.box, ignore_errors=True)
        self.vault, self.home = self.box / "OneDrive - Škola č. 1" / "Můj vault", self.box / "Uživatel Žluťoučký"
        self.home.mkdir()
        self.settings = self.home / ".gemini/antigravity-cli/settings.json"
        self.ready = self.settings.with_name("settings.second-brain.json")
        self.key, self.link, self.clip = self.home / ".secondbrain.json", self.home / "secondbrain-odkaz.txt", self.box / "clip.txt"
        self.file(".obsidian/app.json", "{}")
        self.file("Škola/Podzimní semestr/Předměty/Biochemie/Voda.md", "# Voda\nVoda je rozpouštědlo.\n")
        self.file("Škola/Podzimní semestr/Předměty/Zoologie/Žába.md", "# Žába\nŽába je obojživelník.\n")
        self.file("_DATA/Attachments/kresba.svg", "<svg/>")

    def file(self, path, text):
        path = self.vault / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return path

    def tree(self, *folders):
        return {p.relative_to(self.box).as_posix(): (p.stat().st_mtime_ns, p.is_dir() or p.read_bytes())
                for folder in folders if folder.exists() for p in [folder, *folder.rglob("*")]}

    def setup(self, *args, code=0, clip=True, vault=None):
        """Runs it without a terminal; the notes must stay as they were and no secret may be printed."""
        before = self.tree(self.vault / "Škola", self.vault / "_DATA", self.vault / ".obsidian")
        env = {k: v for k, v in os.environ.items() if k not in ("SECONDBRAIN_WEB", "HOMEDRIVE", "HOMEPATH")}
        env |= {"USERPROFILE": str(self.home), "HOME": str(self.home), "TEST_CLIP": str(self.clip), "TEST_CLIP_WORKS": str(int(clip))}
        run = subprocess.run([sys.executable, "-c", RUN, str(OBSIDIAN), str(vault or self.vault), *args], cwd=self.box, env=env,
                             stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=120)
        out = run.stdout + run.stderr
        self.assertEqual(before, self.tree(self.vault / "Škola", self.vault / "_DATA", self.vault / ".obsidian"))
        self.assertEqual(code, run.returncode, out)
        self.assertEqual("", run.stderr)
        if self.key.exists() and (key := re.search(r'"klic": "([^"]+)"', self.key.read_text(encoding="utf-8"))):
            self.assertNotIn(key[1], out)
            self.assertNotIn(self.password(key[1]), out)
        self.assertFalse(list(self.box.rglob(".brain.tmp")))
        return out

    @staticmethod
    def password(key):
        return hashlib.sha256(f"heslo {key}".encode()).hexdigest()[:24]

    def read(self, path):
        return json.loads(path.read_text(encoding="utf-8"))


class Install(Case):
    def test_fresh(self):
        out = self.setup()
        base = self.vault / "secondbrain"
        for ours, source in {self.vault / "GEMINI.md": OBSIDIAN / "GEMINI.md", base / "scripts/brain.py": OBSIDIAN / "scripts/brain.py",
                             base / "scripts/config.json": OBSIDIAN / "scripts/config.json", base / "scripts/index.html": ROOT / "index.html",
                             **{self.vault / p.relative_to(OBSIDIAN): p for p in (OBSIDIAN / ".agents").rglob("*") if p.is_file()}}.items():
            self.assertEqual(source.read_bytes(), ours.read_bytes(), ours)
        for folder in ("pojmy", "index", "materialy"):
            self.assertTrue((base / folder).is_dir())
        for text in ("Nainstalováno: GEMINI.md", "Biochemie (1), Zoologie (1)", "Škola/test.md", "Enable Telemetry", "/ingest", "Excalidraw"):
            self.assertIn(text, out)
        steps = re.findall(r"(?m)^  (\d+)\. (.*)$", out.split("Zbývá:")[1])
        self.assertEqual([str(n) for n in range(1, len(steps) + 1)], [n for n, _ in steps])
        self.assertTrue(all(text.startswith(("Ty: ", "Příkaz: ")) for _, text in steps), steps)
        self.assertFalse(self.key.exists() or self.clip.exists() or self.ready.exists())

    def test_settings_have_real_paths(self):
        self.file("Laboratorní deník/2026-12-01.md", "# Titrace\n")
        self.file("secondbrain/scripts/config.json", json.dumps({"zdroje": [
            {"nazev": "Biochemie", "slozka": "Škola/Podzimní semestr/Předměty/Biochemie"}, {"nazev": "Zoologie", "slozka": "Škola\\Podzimní semestr/"},
            {"nazev": "Deník", "slozka": "Laboratorní deník", "mapa": False}, {"nazev": "Jindy", "slozka": "Není tu", "mapa": False}]}))
        self.setup()
        text, vault, home = self.settings.read_text(encoding="utf-8"), self.vault.as_posix(), self.home.as_posix()
        self.assertNotIn("CESTA", text)
        rules = json.loads(text)["permissions"]
        self.assertEqual([f"write_file({vault}/Škola)", f"write_file({vault}/Laboratorní deník)", f"write_file({vault}/Není tu)",
                          f"read_file({vault}/_DATA)", f"read_file({home}/.secondbrain.json)", f"read_file({home}/secondbrain-odkaz.txt)"], rules["deny"])
        self.assertEqual([f"write_file({vault}/secondbrain/{p})" for p in ("pojmy", "materialy", "index/konflikty.md")],
                         [r for r in rules["allow"] if r.startswith("write_file")])
        self.assertEqual({"allow", "deny"}, set(rules))

    def test_only_three_commands_are_allowed(self):
        rules = [r[len("command(regex:"):-1].replace(r"\p{L}\p{N}_", r"\w")
                 for r in self.read(OBSIDIAN / "antigravity/settings.json")["permissions"]["allow"] if r.startswith("command(")]

        def allowed(command):
            return any(re.fullmatch(rule, command) for rule in rules)
        start = "python secondbrain/scripts/brain.py "
        for good in ("scan --json", "scan --jen biochemie --json", "find žáb vod --zapisky --json", "finish --json", "finish 12ab 34cd --json"):
            self.assertTrue(allowed(start + good), good)
        for bad in ("done 12ab", "index --json", "scan --json; del x", "finish --json && dir", "find a > b", "scanner --json"):
            self.assertFalse(allowed(start + bad), bad)
        self.assertFalse(allowed("python obsidian/setup.py x"))

    def test_second_run_changes_nothing(self):
        self.setup()
        self.file("secondbrain/pojmy/Voda.md", "moje")
        self.file("secondbrain/mapa.html", "mapa")
        self.file("secondbrain/scripts/config.json", '{"zdroje": [{"nazev": "B", "slozka": "Škola/Podzimní semestr"}]}')
        base = self.vault / "secondbrain"
        places = [base / "pojmy", base / "materialy", base / "scripts", base / "mapa.html", self.vault / "GEMINI.md", self.vault / ".agents", self.home]
        before = self.tree(*places)
        out = self.setup()
        self.assertEqual(before, self.tree(*places))
        for text in ("už byly nejnovější", "config.json zůstal", "už je správně"):
            self.assertIn(text, out)

    def test_wrong_path(self):
        for vault, text in ((self.box / "není", "neexistuje"), (self.vault / "Škola", "jen kus vaultu"), (ROOT, "stažený nástroj")):
            before = self.tree(self.box)
            out = self.setup(vault=vault, code=2)
            self.assertIn(text, out)
            self.assertIn("Nic jsem nezměnil", out)
            self.assertEqual(before, self.tree(self.box))

    def test_not_a_vault_is_a_warning(self):
        other = self.box / "Jiný"
        (other / "Škola").mkdir(parents=True)
        self.assertIn("není složka .obsidian", self.setup(vault=other))

    def test_path_without_quotes(self):
        first, *rest = str(self.vault).split(" ")
        self.setup(*rest, vault=first)
        self.assertTrue((self.vault / "GEMINI.md").exists())

    def test_link_elsewhere_is_refused(self):
        away = self.box / "jinde"
        away.mkdir()
        try:
            if os.name == "nt":
                import _winapi
                _winapi.CreateJunction(str(away), str(self.vault / ".agents"))
            else:
                (self.vault / ".agents").symlink_to(away)
        except OSError as e:
            self.skipTest(str(e))
        self.assertIn("jen odkaz jinam", self.setup(code=2))
        self.assertFalse(any(away.iterdir()) or (self.vault / "secondbrain").exists() or (self.vault / "GEMINI.md").exists())

    def test_stopped_in_the_middle(self):
        self.file("secondbrain/pojmy", "soubor místo složky")
        out = self.setup(code=1)
        self.assertIn("Část je hotová", out)
        self.assertNotIn("Nic jsem nezměnil", out)
        self.assertFalse(self.settings.exists())

    def test_no_skola(self):
        (self.vault / "Škola").rename(self.vault / "Zápisky")
        out = self.setup(code=1)
        self.assertIn('Ve vaultu jsou složky: Zápisky. V secondbrain/scripts/config.json oprav "slozka": "Škola"', out)
        self.assertIn('"slozka": "Zápisky"', out)
        self.assertIn("agy nepouštěj", out)
        self.assertNotIn("Nic jsem nezměnil", out)
        self.assertFalse(self.settings.exists())

    def test_school_folder_in_his_spelling(self):
        for name in ("škola", "Skola"):
            shutil.rmtree(self.vault / "secondbrain", ignore_errors=True)
            shutil.rmtree(self.home / ".gemini", ignore_errors=True)
            there = next(p for p in self.vault.iterdir() if p.name.lower() in ("škola", "skola"))
            there.rename(self.vault / "stranou").rename(self.vault / name)
            self.assertIn("Biochemie", self.setup())
            config = json.loads((self.vault / "secondbrain/scripts/config.json").read_text(encoding="utf-8"))
            self.assertEqual(name, config["zdroje"][0]["slozka"])
            self.assertIn(f"/{name})", self.settings.read_text(encoding="utf-8"))

    def test_folder_above_the_vault(self):
        out = self.setup(vault=self.vault.parent, code=2)
        self.assertIn(f'Vault je o složku níž. Spusť to znovu s cestou "{self.vault.as_posix()}"', out)
        self.assertEqual([self.vault], list(self.vault.parent.iterdir()))

    def test_new_source_adds_only_its_ban(self):
        self.setup()
        his = json.loads(self.settings.read_text(encoding="utf-8"))
        his["model"] = "Neon"
        his["permissions"]["allow"].append("command(git status)")
        self.settings.write_text(json.dumps(his), encoding="utf-8")
        self.file("Deník/1.md", "# Den\n")
        self.file("secondbrain/scripts/config.json",
                  '{"zdroje": [{"nazev": "Š", "slozka": "Škola"}, {"nazev": "D", "slozka": "Deník", "mapa": false}]}')
        self.assertIn("vytvoř soubor Deník/test.md", self.setup())
        new = json.loads(self.settings.read_text(encoding="utf-8"))
        added = new["permissions"]["deny"].pop()
        self.assertTrue(added.startswith("write_file(") and added.endswith("/Deník)"), added)
        self.assertEqual(his, new)

    def test_wrong_letter_case(self):
        self.file("secondbrain/scripts/config.json", '{"zdroje": [{"nazev": "B", "slozka": "Škola/podzimní semestr"}]}')
        self.assertIn("Ve složce Škola jsou složky: Podzimní semestr.", self.setup(code=1))
        self.assertFalse(self.settings.exists())


class Upgrade(Case):
    def git(self, path):
        run = subprocess.run(["git", "-C", str(ROOT), "show", f"5f9fa25:{path}"], capture_output=True)
        if run.returncode:
            self.skipTest("no history here")
        return run.stdout.decode("utf-8")

    def old_version(self):
        for name in ("GEMINI.md", ".agents/skills/ingest/SKILL.md"):
            self.file(name, self.git(f"obsidian/{name}"))
        for name in ("brain.py", "config.json"):
            self.file(f"secondbrain/scripts/{name}", self.git(f"obsidian/scripts/{name}"))
        self.file(".agents/skills/moje/SKILL.md", "moje")

    def test_old_version(self):
        self.old_version()
        self.file("secondbrain/scripts/config.json", '{"zdroje": [{"nazev": "B", "slozka": "Škola/Podzimní semestr/Předměty/Biochemie"}]}')
        concept = self.file("secondbrain/pojmy/Voda.md", "---\nPředmět: [Biochemie]\nstatus: ok\n---\n- rozpouštědlo\n")
        data = (self.vault / "Škola/Podzimní semestr/Předměty/Biochemie/Voda.md").read_bytes()
        self.file("secondbrain/index/state.json", json.dumps(
            {"Škola/Podzimní semestr/Předměty/Biochemie/Voda.md": hashlib.sha256(data).hexdigest()}, ensure_ascii=False))
        before = concept.read_bytes(), (self.vault / "secondbrain/scripts/config.json").read_bytes()
        out = self.setup()
        self.assertEqual(before, (concept.read_bytes(), (self.vault / "secondbrain/scripts/config.json").read_bytes()))
        self.assertIn("Aktualizováno: ", out)
        self.assertIn("hotové 1", out)
        self.assertIn("rozpouštědlo", (self.vault / "secondbrain/mapa.html").read_text(encoding="utf-8"))
        self.assertEqual((OBSIDIAN / "scripts/brain.py").read_bytes(), (self.vault / "secondbrain/scripts/brain.py").read_bytes())
        self.assertEqual("moje", (self.vault / ".agents/skills/moje/SKILL.md").read_text(encoding="utf-8"))
        self.assertFalse(list(self.vault.glob("GEMINI.puvodni*")))
        self.assertNotIn("brain.py finish", out)

    def test_foreign_gemini(self):
        mine = self.file("GEMINI.md", "Mluv jako pirát.\n")
        self.assertIn("GEMINI.puvodni.md", self.setup())
        self.assertEqual("Mluv jako pirát.\n", (self.vault / "GEMINI.puvodni.md").read_text(encoding="utf-8"))
        self.assertEqual((OBSIDIAN / "GEMINI.md").read_bytes(), mine.read_bytes())
        self.assertNotIn("puvodni", self.setup())
        mine.write_bytes(mine.read_bytes() + "Moje pravidlo.\n".encode())       # ours, but he added something
        self.assertIn("GEMINI.puvodni 2.md", self.setup())
        self.assertIn("Moje pravidlo.", (self.vault / "GEMINI.puvodni 2.md").read_text(encoding="utf-8"))
        self.assertEqual("Mluv jako pirát.\n", (self.vault / "GEMINI.puvodni.md").read_text(encoding="utf-8"))

    def test_existing_settings(self):
        self.settings.parent.mkdir(parents=True)
        old = self.git("obsidian/antigravity/settings.json").replace("C:/CESTA/K/VAULTU", self.vault.as_posix())
        for text, code, said in ((old, 1, 'smaž z "allow": "command(regex:'), ('{"theme": "dark", "permissions": {"ask": ["command(*)"]}}', 1, 'smaž z "ask": "command(*)"'),
                                 ("{", 1, "nejde přečíst"), ("[]", 1, "nejde přečíst")):
            self.settings.write_text(text, encoding="utf-8")
            out = self.setup(code=code)
            self.assertIn(said, out)
            self.assertIn("settings.second-brain.json", out)
            self.assertEqual(text, self.settings.read_text(encoding="utf-8"))
        ready = self.read(self.ready)
        self.assertNotIn("CESTA", json.dumps(ready))
        self.settings.write_text(json.dumps({"theme": "dark", **ready}), encoding="utf-8")      # merged by hand
        self.assertIn("už je správně", self.setup())


class Web(Case):
    def test_key_once(self):
        out = self.setup("--web", WEB + "/")
        saved = self.read(self.key)
        self.assertEqual({"adresa": WEB, "klic": mock.ANY}, saved)
        self.assertRegex(saved["klic"], r"\A[\w-]{43}\Z")
        self.assertEqual(f"{WEB}/#{self.password(saved['klic'])}\n", self.link.read_text(encoding="utf-8"))
        self.assertEqual(saved["klic"] + "\n", self.clip.read_text(encoding="utf-8"))
        self.assertIn("Klíč je ve schránce, vlož ho do Cloudflare jako KLIC", out)
        self.assertIn(str(self.link), out)
        before = self.tree(self.key, self.link)
        self.assertIn("zůstal stejný", self.setup("--web", WEB))
        self.assertEqual(before, self.tree(self.key, self.link))
        self.assertEqual([saved["klic"]] * 2, self.clip.read_text(encoding="utf-8").split())
        self.setup()            # an upgrade without --web leaves the clipboard alone
        self.assertEqual(before, self.tree(self.key, self.link))
        self.assertEqual(2, len(self.clip.read_text(encoding="utf-8").split()))

    def test_no_clipboard(self):
        out = self.setup("--web", WEB, clip=False)
        self.assertNotIn("ve schránce", out)
        self.assertIn(f"Otevři {self.key}", out)

    def test_wrong_address(self):
        for address in ("http://mapa.jan.workers.dev", "mapa.jan.workers.dev", "https://", f"{WEB}/#heslo", "https://ja:x@mapa.dev", "http://localhost.evil.cz", ""):
            before = self.tree(self.box)
            self.assertIn("Nic jsem nezměnil", self.setup("--web", address, code=2))
            self.assertEqual(before, self.tree(self.box), address)
        for address in ("http://127.0.0.1:8787", "http://localhost"):
            self.assertEqual(address, setup.web_address(address))

    def test_other_or_broken_key_file(self):
        for text, said in ((json.dumps({"adresa": "https://jina.workers.dev", "klic": "k" * 43}), "jiná adresa"), ("{", "poškozený"),
                           (json.dumps({"adresa": WEB, "klic": "krátký"}), "poškozený")):
            self.key.write_text(text, encoding="utf-8")
            self.assertIn(said, self.setup("--web", WEB, code=1))
            self.assertEqual(text, self.key.read_text(encoding="utf-8"))
        self.assertFalse(self.clip.exists() or self.link.exists())

    def test_with_a_key_nothing_is_sent(self):
        self.file("secondbrain/pojmy/Voda.md", "---\nstatus: ok\n---\n- voda\n")
        out = self.setup("--web", "http://127.0.0.1:9")         # finish would fail here
        self.assertIn("Příkaz: python secondbrain/scripts/brain.py finish", out)
        self.assertFalse((self.vault / "secondbrain/mapa.html").exists())

    def test_clip_gets_the_key_through_stdin(self):
        with mock.patch.object(setup.os, "name", "nt"), \
                mock.patch.object(setup.subprocess, "run", return_value=mock.Mock(returncode=0)) as run:
            self.assertTrue(setup.to_clipboard("tajny-klic"))
        self.assertEqual(b"tajny-klic", run.call_args.kwargs["input"])
        self.assertNotIn("tajny-klic", str(run.call_args.args))
        with mock.patch.object(setup.subprocess, "run", side_effect=OSError):
            self.assertFalse(setup.to_clipboard("tajny-klic"))


if __name__ == "__main__":
    unittest.main()
