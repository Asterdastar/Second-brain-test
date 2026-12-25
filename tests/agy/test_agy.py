"""python tests/agy/test_agy.py - the texts for Antigravity CLI fit brain.py and stay short.
BRAIN_DIR may point to another folder with brain.py and config.json."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OBSIDIAN = ROOT / "obsidian"
SKILLS = OBSIDIAN / ".agents" / "skills"
FORMAT = SKILLS / "ingest" / "references" / "format-pojmu.md"
BRAIN = Path(os.environ.get("BRAIN_DIR", OBSIDIAN / "scripts"))
LIMITS = {OBSIDIAN / "GEMINI.md": 1500, FORMAT: 2200, **{SKILLS / n / "SKILL.md": 2000 for n in ("ingest", "ask", "resolve")}}


def read(path):
    return path.read_text(encoding="utf-8")


def brain(script, *args):
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8")


class Texts(unittest.TestCase):
    def test_sizes(self):
        for path, limit in LIMITS.items():
            self.assertLessEqual(len(read(path)), limit, path)

    @unittest.skipUnless((BRAIN / "brain.py").exists(), "no brain.py here yet, set BRAIN_DIR")
    def test_commands_exist(self):
        used = {m for path in LIMITS for m in re.findall(r"brain\.py ([a-z]+)([^`;\n]*)", read(path))}
        self.assertEqual({"scan", "done", "finish"}, {name for name, _ in used})
        for name, rest in used:
            run = brain(BRAIN / "brain.py", name, "--help")
            self.assertEqual(0, run.returncode, run.stderr)
            for flag in re.findall(r"--[a-z]+", rest):
                self.assertIn(flag, run.stdout)

    @unittest.skipUnless((BRAIN / "brain.py").exists(), "no brain.py here yet, set BRAIN_DIR")
    def test_examples_pass_check(self):
        atp, columns = re.findall(r"^`{5}markdown\n(.*?)^`{5}$", read(FORMAT), re.S | re.M)
        box, conflict = re.findall(r"^```markdown\n(.*?)^```$", read(FORMAT), re.S | re.M)
        queue = re.search(r"`(- \[\[ATP\]\] — [^`]+)`", read(FORMAT))[1]
        head = "---\nPředmět: [Biologie]\naliases: []\nstatus: ok\n---\n> [!zakon1] Definice\n> věta\n\n"
        source = "\n## Zdroje\n- [[Škola/Biologie/Buňka#Energie]]\n"
        concepts = {"ATP": atp.replace("status: ok", "status: conflict").replace("\n- **Zjed", f"\n{conflict}\n- **Zjed"),
                    "Mitochondrie": head + box + source, "Mitóza": head + columns + source}
        notes = {"Biologie/Buňka": "# Energie\n", "Maturita/Dýchání": "# Bilance\n"}
        with tempfile.TemporaryDirectory() as folder:
            vault = Path(folder)
            for sub in ("Škola/Biologie", "Škola/Maturita", "secondbrain/pojmy", "secondbrain/index", "secondbrain/scripts"):
                (vault / sub).mkdir(parents=True)
            for name in ("brain.py", "config.json"):
                shutil.copy(BRAIN / name, vault / "secondbrain/scripts")
            for name, text in notes.items():
                (vault / "Škola" / f"{name}.md").write_text(text, encoding="utf-8")
            for name, text in concepts.items():
                (vault / "secondbrain/pojmy" / f"{name}.md").write_text(text, encoding="utf-8")
            (vault / "secondbrain/index/konflikty.md").write_text(queue + "\n", encoding="utf-8")
            script = vault / "secondbrain/scripts/brain.py"
            self.assertEqual(0, brain(script, "index").returncode)
            result = json.loads(brain(script, "check", "--json").stdout)
            self.assertEqual((3, 0), (result["pojmu"], result["nalezu"]), result)
            self.assertIn("\tBiologie\thlavní přenašeč energie v buňce\tATP.md", read(vault / "secondbrain/index/pojmy.tsv"))


if __name__ == "__main__":
    unittest.main()
