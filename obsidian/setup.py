#!/usr/bin/env python3
"""setup.py - puts the second brain into an Obsidian vault; run again, it upgrades it. Python 3.10+, nothing to install.

    python obsidian/setup.py "C:/cesta/k/vaultu" [--web https://mapa.tvojedomena.cz]

Ours, replaced every time: GEMINI.md, our skills in .agents/skills, brain.py, server.py and index.html in secondbrain/scripts.
His, never changed: notes, concepts, config.json, the key file, Antigravity settings that already exist (missing bans are added).
With --web it also lets server.py start with Windows (one value in the registry under Run) and starts it.
An AI may run this and read what it prints, so the web key and the password are never printed. It asks nothing.
Exit code: 0 done, 1 done but something is left to repair, 2 nothing was changed.
"""
import sys

if sys.version_info < (3, 10):
    print("Potřebuju Python 3.10 nebo novější, tohle je %d.%d. Nic jsem nezměnil." % sys.version_info[:2])
    sys.exit(2)

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE / "scripts"))
try:
    import brain                        # its safe writing and comparing of names
except ImportError:
    print("Ve stažené složce něco chybí. Rozbal celý ZIP a zkus to znovu. Nic jsem nezměnil.")
    sys.exit(2)

Stop = brain.Stop
FINISH = "python secondbrain/scripts/brain.py finish"
OLD_GEMINI = {"f73a986e2440e5b41c65bdccdeb2befcf2e4dc445a53d373b322c6dae4a7cc31",      # versions from before setup.py
              "1149f4beefb685a339d35da3765b122e501e588cd9ef892ab1eb35475ff852a2"}
DONE, TODO = [], []                     # what is printed at the end
state = {"writing": False}


def you(text):
    TODO.append(f"Ty: {text}")


def command(text, line):
    TODO.append(f"Příkaz: {line}\n     {text}")


def find_vault(text):
    if not text.strip():
        raise Stop('Napiš cestu k vaultu, třeba: python obsidian/setup.py "C:/Users/Jan/Můj vault".')
    given = Path(os.path.abspath(os.path.expanduser(text.strip().strip('"'))))
    if not given.is_dir():
        raise Stop(f"Složka {given} neexistuje. Zkontroluj cestu k vaultu.")
    root = given.resolve()              # also the real letter case
    if HERE.parent in (root, *root.parents):
        raise Stop("Tohle je stažený nástroj, ne tvůj vault. Napiš cestu k vaultu.")
    if not (root / ".obsidian").is_dir():
        above = next((p for p in root.parents if (p / ".obsidian").is_dir()), None)
        if above:
            raise Stop(f'Tahle složka je jen kus vaultu. Spusť to znovu s cestou "{above.as_posix()}".')
        below = next((p for p in sorted(root.iterdir()) if (p / ".obsidian").is_dir()), None)
        if below:
            raise Stop(f'Vault je o složku níž. Spusť to znovu s cestou "{below.as_posix()}".')
        you(f"Zkontroluj cestu. V {root} není složka .obsidian, takže to možná není vault.")
    if root in HERE.parents:
        you(f"Přesuň staženou složku {HERE.parent} ven z vaultu.")
    same = os.path.normcase(given) == os.path.normcase(root)
    return root, [root] if same else [root, given]


def web_address(text):
    address = text.strip().rstrip("/")
    if not re.fullmatch(r"https://[\w.-]+(:\d+)?|http://(127\.0\.0\.1|localhost)(:\d+)?", address, re.A):      # as in brain.py
        raise Stop("Adresa webu má vypadat takto: https://mapa.tvojedomena.cz (začíná https a nic za ní není).")
    return address


# ---------------------------------------------------------------- our files

def fingerprint(data):
    return hashlib.sha256(brain.plain(data)).hexdigest()


def keep_foreign(target, new, record):
    """A GEMINI.md that is not ours, or that he changed, gets a copy beside it before it is replaced."""
    if not target.is_file():
        return
    old, known = target.read_bytes(), OLD_GEMINI | {fingerprint(new)}
    if record.is_file():
        known.add(record.read_text(encoding="utf-8").strip())
    if fingerprint(old) in known:
        return
    number, copy = 1, target.with_name("GEMINI.puvodni.md")
    while copy.exists() and copy.read_bytes() != old:
        number += 1
        copy = target.with_name(f"GEMINI.puvodni {number}.md")
    if not copy.exists():
        brain.put(copy, old)
    DONE.append(f"Tvůj původní GEMINI.md je uložený jako {copy.name}")
    you(f"Projdi {copy.name}. Co z něj chceš dál používat, přidej do nového GEMINI.md.")


def install(root):
    """Copies our files and makes the folders. True when anything of ours was new."""
    base = root / "secondbrain"
    config, record = base / "scripts/config.json", base / "scripts/GEMINI.sha256"
    sources = {root / "GEMINI.md": HERE / "GEMINI.md", base / "scripts/brain.py": HERE / "scripts/brain.py",
               base / "scripts/server.py": HERE / "scripts/server.py",
               base / "scripts/index.html": HERE.parent / "index.html", config: HERE / "scripts/config.json"}
    skills = [p for p in sorted((HERE / ".agents").rglob("*")) if p.is_file()]
    sources |= {root / p.relative_to(HERE): p for p in skills}
    if not skills or not all(p.is_file() for p in [*sources.values(), HERE / "antigravity/settings.json"]):
        raise Stop("Ve stažené složce něco chybí. Rozbal celý ZIP a zkus to znovu.")
    folders = [base / name for name in ("pojmy", "index", "materialy")]
    for place in [*folders, *(target.parent for target in sources)]:
        if place != root and brain.leads_away(root, place):
            raise Stop(f"Složka {place} je jen odkaz jinam, tam nic nezapíšu.")
    files = {target: source.read_bytes() for target, source in sources.items()}
    upgrade, kept = (base / "scripts/brain.py").exists(), os.path.lexists(config)
    if kept:
        del files[config]
    else:                               # "škola" or "Skola" is his school folder too
        school = {brain.bare(p.name): brain.nfc(p.name) for p in root.iterdir() if p.is_dir()}.get("skola")
        if school:
            files[config] = files[config].replace("Škola".encode(), school.encode())
    files[record] = (fingerprint(files[root / "GEMINI.md"]) + "\n").encode()    # tells next time whether he changed it

    state["writing"] = True
    keep_foreign(root / "GEMINI.md", files[root / "GEMINI.md"], record)
    written = []
    for target, data in files.items():
        if not target.is_file() or target.read_bytes() != data:
            brain.put(target, data)
            written.append(target.relative_to(root).as_posix())
    for folder in folders:
        if not folder.is_dir():
            folder.mkdir(parents=True)
            written.append(folder.relative_to(root).as_posix() + "/")
    if written:
        DONE.append(("Aktualizováno: " if upgrade else "Nainstalováno: ") + ", ".join(written))
    else:
        DONE.append("Soubory už byly nejnovější")
    if kept:
        DONE.append("Tvůj config.json zůstal, jak byl")
    return bool(written)


def run_brain(root, *args):
    run = subprocess.run([sys.executable, str(root / "secondbrain/scripts/brain.py"), *args, "--json"], cwd=root,
                         stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace")
    try:
        return {"kod": run.returncode, **json.loads(run.stdout)}
    except (ValueError, TypeError):
        return {"kod": 2, "chyba": (run.stderr.strip().splitlines() or ["brain.py nic neodpověděl"])[-1]}


# ---------------------------------------------------------------- source folders and Antigravity

def suggest_folders(root):
    """For a source that is not there: which folders are, in the place where the path stops being right."""
    try:
        config = json.loads((root / "secondbrain/scripts/config.json").read_text(encoding="utf-8-sig"))
        sources = [re.sub(r"[\\/]+", "/", s["slozka"]).strip("/") for s in config["zdroje"] if s.get("mapa", True)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""                       # scan has said what is wrong
    for source in filter(None, sources):
        place, right = root, []
        for part in source.split("/"):
            names = sorted(brain.nfc(p.name) for p in place.iterdir() if p.is_dir() and not p.name.startswith("."))
            if not right:
                names = [n for n in names if brain.fold(n) not in ("secondbrain", "_data")]
            if brain.nfc(part) not in names:
                example = "/".join([*right, names[0] if names else "Moje zápisky"])
                return (f"{'Ve složce ' + '/'.join(right) if right else 'Ve vaultu'} jsou složky: {', '.join(names) or 'žádné'}. "
                        f'V secondbrain/scripts/config.json oprav "slozka": "{source}" na tu se zápisky, třeba "slozka": "{example}".')
            place, right = place / part, [*right, part]
    return ""


def fill_settings(places, sources, key_file):
    """antigravity/settings.json with real paths; the rule for Škola once for the top folder of every source."""
    settings = json.loads((HERE / "antigravity/settings.json").read_text(encoding="utf-8"))
    tops = list(dict.fromkeys(source.split("/")[0] for source in sources))
    for kind, rules in settings["permissions"].items():
        out = []
        for rule in rules:
            rule = rule.replace("C:/CESTA/KE/KLICI/.secondbrain.json", key_file.as_posix())
            rule = rule.replace("C:/CESTA/KE/KLICI", key_file.parent.as_posix())
            for one in [rule.replace("/Škola)", f"/{top})") for top in tops] if "/VAULTU/Škola)" in rule else [rule]:
                out += [one.replace("C:/CESTA/K/VAULTU", place.as_posix().rstrip("/")) for place in places]
        settings["permissions"][kind] = list(dict.fromkeys(out))
    return settings


def differences(his, ours):
    """What to add to his settings and what to delete there, as lines for a person."""
    rules = {kind: his.get("permissions", {}).get(kind, []) for kind in ("allow", "deny", "ask")}
    lines = [f'přidej do "{kind}": {json.dumps(rule, ensure_ascii=False)}'
             for kind, wanted in ours["permissions"].items() for rule in wanted if rule not in rules[kind]]
    if his.get("toolPermission") != ours["toolPermission"]:
        lines.append(f'nastav "toolPermission": "{ours["toolPermission"]}"')
    lines += [f'smaž z "allow": {json.dumps(rule, ensure_ascii=False)}' for rule in rules["allow"]
              if rule.startswith("command(") and "brain" in rule and rule not in ours["permissions"]["allow"]]
    return lines + ['smaž z "ask": "command(*)"'] * ("command(*)" in rules["ask"])


def write_settings(places, sources, key_file):
    """True when Antigravity has our rules. In settings that exist it only adds missing bans; the rest is for him."""
    target = Path.home() / ".gemini/antigravity-cli/settings.json"
    ours = fill_settings(places, sources, key_file)
    text = (json.dumps(ours, ensure_ascii=False, indent=2) + "\n").encode()
    test = (f"Vyzkoušej zákaz. Zavři agy, otevři ho znovu ve složce vaultu a napiš: vytvoř soubor {sources[-1]}/test.md. "
            "Musí to odmítnout. Když soubor vznikne, zákaz neplatí a AI dál nepouštěj.")
    if not os.path.lexists(target):
        brain.put(target, text)
        DONE.append(f"Co AI smí, je nastavené v {target}")
        you(test)
        you("V agy napiš /config a vypni Enable Telemetry.")
        return True
    try:
        his = json.loads(target.read_text(encoding="utf-8-sig"))
        missing = [rule for rule in ours["permissions"]["deny"] if rule not in his.get("permissions", {}).get("deny", [])]
        lines = differences(his, ours)
        if missing and len(lines) == len(missing):      # only bans are missing (a new source): they can only make it stricter
            his["permissions"]["deny"] = his["permissions"].get("deny", []) + missing
            brain.put(target.with_name("settings.puvodni.json"), target.read_bytes())
            brain.put(target, (json.dumps(his, ensure_ascii=False, indent=2) + "\n").encode())
            DONE.append(f"Do nastavení Antigravity přibyly zákazy: {', '.join(missing)}. Zbytek zůstal, jak byl")
            you(test)
            return True
        if not lines:
            DONE.append("Nastavení Antigravity už je správně, zůstalo, jak bylo")
            return True
    except (OSError, ValueError, TypeError, AttributeError):
        lines = ["soubor nejde přečíst, oprav ho a přidej do něj všechno z hotového"]
    ready = target.with_name("settings.second-brain.json")
    brain.put(ready, text)
    DONE.append(f"Nastavení Antigravity už máš, zůstalo, jak bylo. Hotové pro tenhle vault je v {ready}")
    you("\n     ".join([f"Uprav {target}. Když v něm nemáš nic svého, nahraď celý obsah obsahem {ready.name}. Jinak jen:", *lines]))
    you(test)
    return False


# ---------------------------------------------------------------- the web

def start_with_windows(line):
    """What Windows runs after he signs in; he can switch it off in Task Manager, Startup apps. It needs no admin."""
    if os.name != "nt" or len(line) > 260:          # Windows runs no longer line from there
        return False
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as run:
        winreg.SetValueEx(run, "Second brain", 0, winreg.REG_SZ, line)
    return True


def start(program):
    """On its own, so that it stays when the window with setup.py closes."""
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    subprocess.Popen(program, cwd=Path.home(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=flags, start_new_session=os.name != "nt")


def connect_web(key_file, address):
    """'new', 'kept' or 'bad'. A key file that exists is never changed; neither the key nor the password is printed."""
    result = "kept"
    if not os.path.lexists(key_file):
        result = "new"
        key_file.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
            f.write(json.dumps({"adresa": address, "klic": secrets.token_urlsafe(32)}, indent=2) + "\n")
    try:
        saved = json.loads(key_file.read_text(encoding="utf-8-sig"))
        key, known = saved["klic"].strip(), saved["adresa"].strip().rstrip("/")
        if not re.fullmatch(r"[\w-]{32,}", key, re.A):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        you(f"Soubor s klíčem {key_file} je poškozený. Smaž ho a spusť setup.py s --web znovu. Heslo k mapě pak bude nové.")
        return "bad"
    if known != address:
        you(f'V souboru {key_file} je jiná adresa webu. Přepiš v něm "adresa" na "{address}", klíč nech, a spusť setup.py s --web znovu.')
        return "bad"
    link = key_file.with_name("secondbrain-odkaz.txt")
    text = f"{address}/#{hashlib.sha256(f'heslo {key}'.encode()).hexdigest()[:24]}\n".encode()
    if not link.is_file() or link.read_bytes() != text:
        brain.put(link, text)
        os.chmod(link, 0o600)
    DONE.append(f"{'Nový klíč pro web je' if result == 'new' else 'Klíč pro web už máš, zůstal stejný'}: {key_file}")
    DONE.append(f"Přímý odkaz na mapu je v souboru {link}")
    you(f"Odkaz ze souboru {link.name} otevři jednou v každém svém prohlížeči, pak už stačí adresa webu. Klíč ani odkaz nikomu neposílej, ani AI.")
    return result


def serve(root):
    """server.py starts now and at every sign-in, without a window. True when it runs."""
    server, port = root / "secondbrain/scripts/server.py", brain.web_settings()["port"]
    quiet = Path(sys.executable).with_name("pythonw.exe")
    program = [str(quiet if quiet.is_file() else sys.executable), str(server)]
    if os.name == "nt" and not quiet.is_file():
        you("V Pythonu chybí pythonw.exe, web proto poběží v černém okně. Nech ho otevřené, stačí ho zmenšit na lištu.")
    if not start_with_windows(subprocess.list2cmdline(program)):
        you(f"Nastav si, ať se po přihlášení spustí: {subprocess.list2cmdline(program)}")
    if not brain.web_runs(port):
        start(program)
    if any(brain.web_runs(port) or time.sleep(0.3) for _ in range(20)):
        DONE.append(f"Web běží na tomhle počítači (http://127.0.0.1:{port}) a spustí se sám po každém přihlášení do Windows")
        you(f"V Cloudflare nasměruj {brain.web_settings()['adresa']} na http://127.0.0.1:{port} (postup je v obsidian/web/README.md). Když už to máš, nic nedělej.")
        return True
    you("Web se nespustil. Zkus ve složce vaultu: python secondbrain/scripts/server.py a pošli, co vypíše.")
    return False


# ---------------------------------------------------------------- all of it

def set_up(args):
    address = web_address(args.web) if args.web is not None else ""
    root, places = find_vault(" ".join(args.vault))
    first = not (root / "secondbrain").exists()
    key_file = Path(os.path.abspath(os.environ.get("SECONDBRAIN_WEB") or Path.home() / ".secondbrain.json"))
    changed = install(root)
    web = connect_web(key_file, address) if address else ""
    fine = web != "bad"
    if web in ("new", "kept"):
        fine = serve(root) and fine
    if not shutil.which("agy"):
        you("Příkaz agy tu nejde najít. Nainstaluj Antigravity CLI podle README a otevři nové okno PowerShellu.")
    if first:
        you("V Obsidianu nastav Excalidraw podle README, jinak v mapě nebudou kresby.")

    result = run_brain(root, "scan", "--limit", "0")        # 0 = all notes, so that it shows every subject
    if result["kod"] == 2:              # without the right source folder the rules would protect nothing
        you(" ".join([result.get("chyba", "scan se nepovedl.").replace(" Nic jsem nezměnil.", ""), suggest_folders(root)]).strip())
        command("Až to opravíš. Nastaví, co AI smí. Do té doby agy nepouštěj.",
                f'python "{(HERE / "setup.py").as_posix()}" "{root.as_posix()}"')
        return 1
    sources = [source.folder for source in brain.find_vault(root / "secondbrain/scripts/brain.py").sources]
    fine = write_settings(places, sources, key_file) and fine

    if any((root / "secondbrain/pojmy").glob("[!.]*.md")):
        if not (root / "secondbrain/mapa.html").exists():
            made = run_brain(root, "finish")        # an older version made no map in the vault
            page = made.get("mapa", {})
            if page.get("ulozeno"):
                DONE.append("Mapa z tvých pojmů je v secondbrain/mapa.html")
            else:
                command(f"Ve složce vaultu, až opravíš tohle: {page.get('duvod') or made.get('chyba')}", FINISH)
                fine = False
        elif changed:
            command("Ve složce vaultu, obnoví mapu. Udělá to i příští /ingest.", FINISH)

    counts = result.get("pocty", {})
    DONE.append(f"Zkouška: nové zápisky {counts.get('nova', 0)}, změněné {counts.get('zmenena', 0)}, hotové {counts.get('beze_zmeny', 0)}")
    notes = [note for kind in ("nova", "zmenena") for note in result.get(kind, [])]
    subjects = Counter(note["predmet"] for note in notes if note.get("predmet"))
    if subjects:
        DONE.append("Předměty nových a změněných zápisků: " + ", ".join(f"{name} ({count})" for name, count in sorted(subjects.items())))
    if result.get("necitelne"):
        you("Tyhle zápisky nejdou přečíst, otevři je a zkontroluj: " + ", ".join(result["necitelne"][:10]))
        fine = False
    you("Otevři PowerShell ve složce vaultu, napiš agy a v něm /ingest.")
    return 0 if fine else 1


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(prog="setup.py", description="Nainstaluje nebo aktualizuje second brain ve vaultu.")
    parser.add_argument("vault", nargs="*", help="cesta k vaultu")
    parser.add_argument("--web", metavar="ADRESA", help="adresa tvého webu, třeba https://mapa.tvojedomena.cz")
    args, error = parser.parse_args(), ""
    try:
        code = set_up(args)
    except (Stop, OSError) as e:
        code = 1 if state["writing"] else 2
        error = f"Zastaveno: {e} " + ("Část je hotová. Oprav to a spusť setup.py znovu." if code == 1 else "Nic jsem nezměnil.")
    if DONE:
        print("Hotovo:", *(f"  - {line}" for line in DONE), sep="\n")
    if TODO and code < 2:
        print("Zbývá:", *(f"  {number}. {line}" for number, line in enumerate(TODO, 1)), sep="\n")
    if error:
        print(error)
    return code


if __name__ == "__main__":
    sys.exit(main())
