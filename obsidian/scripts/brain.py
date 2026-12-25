#!/usr/bin/env python3
"""brain.py - the part of the second brain that costs no AI tokens. Python 3.10+, nothing to install.
Lives in Vault/secondbrain/scripts/ next to config.json (the list of source folders).

    python secondbrain/scripts/brain.py scan [--limit N]   what is new or changed; N at once (5), 0 = all
    python secondbrain/scripts/brain.py done ID ...        marks notes from the last scan as processed
    python secondbrain/scripts/brain.py find WORD ...      concepts with any of the words, beginnings are enough
    python secondbrain/scripts/brain.py index              writes pojmy.tsv and manifest.json
    python secondbrain/scripts/brain.py check              reports broken concepts, repairs nothing
    python secondbrain/scripts/brain.py finish [ID ...]    done + index + check + commit in the public folder, no push

--json prints one short line with "prikaz", "kod" and these (empty lists are left out):
    scan    "pocty": {"presunuta", "smazana", "zmenena", "nova", "beze_zmeny", "vynechano"}, then for the first
            four a list of {"id", "cesta", "znaku", "puvodni", "pojmy"} (pojmy = concept files that link to it),
            "ceka": {"zapisku", "znaku"} for what did not fit under the limit, "necitelne": [path],
            "kresby": [path] of the Excalidraw drawings left out (the first 10, then "a další: N")
    done    "oznaceno": number, "nezname": [id]
    find    "nalezeno": number, "pojmy": ["ATP.md: definition"] (the first 30, those with the word in the name first)
    index   "pojmu": number
    check   "pojmu", "nalezu", "nalezy": [{"kde": "ATP.md:9", "text"}] (the first 20)
    finish  like done (with IDs) and check, and "web": {"ulozeno": true} or {"ulozeno": false, "duvod"}; "upozorneni": ["ATP.md: ubylo
            5 řádků", "ADP.md: zmizel z vaultu"]; a person should look at them, it is nothing to repair
Exit code ("kod"): 0 fine, 1 finished but something needs attention, 2 stopped, the reason is in "chyba".

In the vault it writes only into secondbrain/index/: scan.json (last scan), state.json ({note: SHA-256} of processed
notes), pojmy.tsv (header, then name, aliases, predmet, definice, soubor) and manifest.json (["ATP.md", ...]).
The source folders are only read. Hashes ignore BOM and CRLF, so moving to Linux changes nothing.

PUBLIC FOLDER: config.json "web" is the full path of the cloned website, outside the vault ("" = not used yet).
finish makes its secondbrain/pojmy/*.md and secondbrain/index/manifest.json the same as in the vault, and with
"kresby": true also _DATA/Attachments/X.svg of every ![[X]] in a concept. Nothing else goes out, nothing else over
there is touched, and when anything is odd, nothing changes there at all. The history of that clone is the undo.
A file without status ok or conflict stops it, and so does a vault that lost most of the published concepts.

CONCEPT FILE secondbrain/pojmy/<name>.md, read by read_concept() and nowhere else:
    ---
    Předmět:
      - Biologie
    aliases: [adenosintrifosfát, "ATP, molekula"]
    status: ok
    ---
    - hlavní přenašeč **energie** v buňce
    ### Souvislosti
    - [[Mitochondrie]] — tady ATP vzniká
    ### Zdroje
    - [[Škola/Biologie/Buňka#Energie]]
Keys are compared without diacritics, case, spaces and "_". The name is the file name, or a `name:` key.
Values are text or lists ([a, "b, c"] or "- a" lines); nested keys and | > blocks are reported.
The definition is the first line of the first [!zakon] callout, else the first line of ordinary text.
Links go to file names, as in Obsidian: [[DNA-polymeraza|DNA polymeráza]]. These are plain text, never opened
or reported: ![[anything]], [[file.pdf]], a line [[název]] with "#vložit ..." under it, links in code.
````col and ```col-md blocks are not code. status: conflict needs a [[link]] in secondbrain/index/konflikty.md.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path
from types import SimpleNamespace

DRAWING = re.compile(rb"\A(\xef\xbb\xbf)?---\r?\n((?!---).*\n)*?excalidraw-plugin\s*:")
LINK = re.compile(r"(!?)\[\[(.+?)\]\]")
BULLET = re.compile(r"(?:[-*+]|\d+[.)])\s+")
TEMPORARY = ".brain.tmp"
PUBLIC_FOLDERS = ("secondbrain", "secondbrain/pojmy", "secondbrain/index", "_DATA", "_DATA/Attachments")
PUBLIC_FILE = re.compile(r"secondbrain/(pojmy/(?!\.)[^/]+\.md|index/manifest\.json)|_DATA/Attachments/(?!\.)[^/]+\.svg")


class Stop(Exception):
    """The command cannot go on; the text is for the person."""


def nfc(text):
    return unicodedata.normalize("NFC", text)


def fold(text):
    return nfc(nfc(text).casefold())


def one_line(text):
    return " ".join(re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", text).split())


def plain(data):
    return data.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n")


def first_ten(names):
    return names[:10] + ([f"a další: {len(names) - 10}"] if names[10:] else [])


def full(path):
    path = os.path.abspath(path)        # the prefix lets Windows open paths over 260 characters
    return Path("\\\\?\\" + path if os.name == "nt" and not path.startswith("\\\\") else path)


def leads_away(root, path):
    """True when something between root and path is a link or junction to another place."""
    expected = os.path.join(os.path.realpath(root), path.relative_to(root))
    return os.path.normcase(os.path.realpath(path)) != os.path.normcase(expected)


def find_vault(script):
    scripts = full(script).parent
    if fold(scripts.parent.name) != "secondbrain":
        raise Stop("brain.py patří do složky secondbrain/scripts/ ve vaultu.")
    vault = SimpleNamespace(root=scripts.parent.parent, concepts=scripts.parent / "pojmy",
                            index=scripts.parent / "index", sources=[])
    try:
        config = json.loads((scripts / "config.json").read_text(encoding="utf-8-sig"))
        folders = [source["slozka"].replace("\\", "/").strip("/") for source in config["zdroje"]]
        vault.web, vault.drawings = str(config.get("web") or ""), config.get("kresby") is True
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise Stop('config.json chybí nebo je poškozený. Má vypadat takto: '
                   '{"zdroje": [{"nazev": "Škola", "slozka": "Škola"}], "web": "", "kresby": false}, v cestách s /')
    if not folders:
        raise Stop("config.json: v „zdroje“ není žádná složka se zápisky.")
    for folder in folders:
        if folder[:1] in ("", ".") or "/." in folder or ":" in folder or fold(folder).split("/")[0] == "secondbrain":
            raise Stop(f"config.json: „{folder}“ nemůže být zdrojová složka.")
        if not (vault.root / folder).is_dir():
            raise Stop(f"Zdrojová složka „{folder}“ nejde najít. Nic jsem nezměnil.")
        vault.sources.append(folder)
    return vault


def put(target, data):
    """The only place that writes a file. A crash leaves the old one."""
    temporary = target.with_name(TEMPORARY)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(temporary, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        for attempt in range(20):
            try:
                return os.replace(temporary, target)
            except PermissionError:     # OneDrive or an antivirus holds it for a moment
                if attempt == 19:
                    raise
                time.sleep(0.1)
    except OSError as e:
        raise Stop(f"{target.name} nejde zapsat ({e.strerror}). Původní soubor zůstal, zkus to znovu.")


def write(vault, name, text):
    """The only place that writes in the vault, and only into secondbrain/index/."""
    if leads_away(vault.root, vault.index):
        raise Stop("Složka secondbrain/index je jen odkaz jinam. Tam brain.py nezapisuje.")
    put(vault.index / name, text.encode("utf-8", "replace"))


def load(vault, name):
    try:
        data = json.loads((vault.index / name).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return {}
    except ValueError:
        data = None
    if isinstance(data, dict):
        return data
    raise Stop(f"secondbrain/index/{name} je poškozený, nechal jsem ho být. Vrať ho ze zálohy, "
               "nebo ho smaž (bez state.json se všechny zápisky projdou znovu).")


def source_notes(vault):
    """Paths of all .md files in the sources, from the vault root, with "/"."""
    def stop(error):
        raise Stop(f"Složka {error.filename} nejde otevřít. Zkus to znovu.")

    found = set()
    for source in vault.sources:
        for folder, folders, files in os.walk(vault.root / source, onerror=stop):
            folders[:] = [f for f in folders if not f.startswith(".")]
            found |= {(Path(folder) / f).relative_to(vault.root).as_posix() for f in files
                      if f.lower().endswith(".md") and not f.startswith(".")}
    return sorted(found)


# ---------------------------------------------------------------- concept files

def value_of(text):
    """Text or a list; ValueError when it is anything else."""
    text = text.strip()
    item = r"""\s*("(?:\\.|[^"\\])*"\s*|'(?:[^']|'')*'\s*|[^"',\[\]{}\s][^,\[\]{}]*|)"""
    if text.startswith("[") and not text.startswith("[["):
        inside = re.fullmatch(rf"\[({item}(?:,{item})*)\](\s+#.*)?", text)
        if not inside:
            raise ValueError
        return [v for v in (value_of(m[1]) for m in re.finditer(item + "(?:,|$)", inside[1])) if v]
    if quoted := re.fullmatch(r"""("(?:\\.|[^"\\])*"|'(?:[^']|'')*')(\s+#.*)?""", text):
        return json.loads(quoted[1]) if text[0] == '"' else quoted[1][1:-1].replace("''", "'")
    if text[:1] and text[0] in "\"'[]{}&*!|>%@`":
        raise ValueError
    return re.sub(r"(^|\s+)#.*", "", text)


def read_header(lines):
    """({key: text or list}, number of header lines, [(line, problem)])"""
    end = next((i for i, line in enumerate(lines) if i and line.rstrip() == "---"), 0)
    if not end or lines[0].rstrip() != "---":
        return {}, 0, [(1, "chybí hlavička mezi dvěma řádky ---")]
    values, problems, key = {}, [], None
    for number, line in enumerate(lines[1:end], 2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        item = re.match(r" *-(?:\s+(.*)|$)", line)
        pair = re.match(r"""(["']?)([^\s"'#:\[{-][^:"']*?)\1\s*:(?:\s+(.*)|$)""", line)
        try:
            if item and key and (values[key] == "" or isinstance(values[key], list)):
                values[key] = (values[key] or []) + [value_of(item[1] or "")]
            elif pair:
                key = "".join(c for c in unicodedata.normalize("NFKD", pair[2].casefold()) if c.isalnum())
                if key in values:
                    raise ValueError
                values[key] = ""
                values[key] = value_of(pair[3] or "")
            else:
                raise ValueError
        except ValueError:
            problems.append((number, f"nečitelný řádek hlavičky: {line.strip()[:60]}"))
    return values, end + 1, problems


def visible(lines):
    """The same lines, but code blocks and places for pictures (#vložit) are empty."""
    out, fences = [], []        # fences: (mark, is it code)
    for line in lines:
        fence = re.match(r"[\s>]*(`{3,}|~{3,})\s*([^`]*)$", line)
        place = re.match(r"[\s>]*#vložit\b", line, re.I)
        code = bool(fences) and fences[-1][1]
        if fence and not fence[2] and any(fence[1].startswith(mark) for mark, _ in fences):
            while not fence[1].startswith(fences.pop()[0]):
                pass
        elif fence and not code:
            fences.append((fence[1], fence[2].split()[:1] not in (["col"], ["col-md"])))
        elif place and out and re.fullmatch(r"[\s>]*\[\[[^\[\]]+\]\]\s*", out[-1]):
            out[-1] = ""
        out.append("" if fence or place or code else line)
    return out


def find_definition(lines):
    first, callout = "", ""
    for line in lines:
        text = re.sub(r"^[\s>]+", "", line).strip()
        title = re.match(r"\[!(.+?)\]", text)
        if title or not line.lstrip().startswith(">"):
            callout = title[1].lower() if title else ""
        bullet = BULLET.match(text)
        text = text[bullet.end():] if bullet else text
        if (title or bullet and text.startswith("[[") or text.startswith(("#", "|", "$$", "<div", "---", "==="))
                or re.match(r"\w+=\S*$", text) or not re.search(r"\w", LINK.sub("", text))):
            continue            # heading, table, formula, divider, connection, column mark, only links
        if callout.startswith(("zakon", "zákon")):
            first = text
            break
        if not first and not line.lstrip().startswith(">"):
            first = text
    text = LINK.sub(lambda m: "" if m[1] else re.split(r"\\?\|", m[2])[-1], first)
    text = re.sub(r"\*\*|==|`|(?<!\w)\*(?=\S)|(?<=\S)\*(?!\w)", "", re.sub(r"</?\w[^<>]*>", " ", text))
    text = one_line(text)
    return text if len(text) <= 120 else text[:119].rsplit(" ", 1)[0] + "…"


def read_concept(file, text):
    lines = nfc(text).split("\n")
    values, start, problems = read_header(lines)

    def as_list(key):
        value = values.get(key) or []
        return [v for v in ([value] if isinstance(value, str) else value) if isinstance(v, str) and v]

    body = visible(lines)
    links = [(number, re.split(r"\\?\|", m[2])[0].strip(), m[1]) for number, line in enumerate(body, 1)
             for m in LINK.finditer(re.sub(r"`[^`]*`", "", line))]
    stem, status = nfc(file[:-3]), " ".join(as_list("status")).lower()
    odd = "" if status in ("ok", "conflict") else "nemá v hlavičce status: ok ani status: conflict"
    if "excalidrawplugin" in values:
        odd = "je kresba z Excalidraw, ne pojem"
    return SimpleNamespace(file=file, stem=stem, name=" ".join(as_list("name")) or stem, aliases=as_list("aliases"),
                           subjects=as_list("predmet"), status=status, odd=odd,
                           links=[(number, target) for number, target, embed in links if not embed],
                           embeds=[target for _, target, embed in links if embed], problems=problems,
                           definition=find_definition(body[start:]), empty=not re.search(r"\w", "".join(lines[start:])))


def load_concepts(vault):
    concepts = []
    for path in sorted(vault.concepts.glob("*.md"), key=lambda p: p.name):
        try:
            data = path.read_bytes()
            if not path.name.startswith(".") and not is_empty_folder_note(f"pojmy/{path.name}", data):
                concepts.append(read_concept(path.name, plain(data).decode("utf-8")))
                concepts[-1].data = data
        except (OSError, ValueError):
            raise Stop(f"Pojem {path.name} nejde přečíst (je zamčený, nebo není v UTF-8). Zkus to znovu.")
    return concepts


# ---------------------------------------------------------------- commands: (exit code, data for --json, text)

def read_note(path):
    """Bytes of the note; of an Excalidraw drawing only the start is read and None comes back."""
    with open(path, "rb") as f:
        start = f.read(4096)
        return None if DRAWING.match(start) else start + f.read()


def is_empty_folder_note(path, data):
    """Folder/Folder.md (Make.md makes them) with no text at all; an empty property or a look (icon, colour) is not text."""
    folder, name = path.split("/")[-2:]
    lines = [line.rstrip(" \t") for line in plain(data).decode("utf-8", "replace").split("\n")]
    says_nothing = re.compile(r'((sticker|color|banner\w*|cover|icon|cssclass(es)?):.*|[^\s:#>*-][^:]*:[ \t]*(\[\]|"")?)?')
    end = next((i for i, line in enumerate(lines) if i and not says_nothing.fullmatch(line)), 0)
    has_header = end and lines[0] == lines[end] == "---"
    return fold(name[:-3]) == fold(folder) and not "".join(lines[end + 1 if has_header else 0:]).strip()


def scan(vault, limit):
    state = load(vault, "state.json")
    new, changed, seen, unread, drawings, same, skipped = {}, {}, set(), [], [], 0, 0
    for path in source_notes(vault):
        key = nfc(path)
        try:
            if key in seen:             # the same name twice, composed and decomposed
                raise OSError
            data = read_note(vault.root / path)
        except OSError:
            unread.append(path)
            continue
        finally:
            seen.add(key)
        if data is None or key not in state and is_empty_folder_note(path, data):
            skipped += 1
            drawings += [path] if data is None else []
            continue
        sha = hashlib.sha256(plain(data)).hexdigest()
        if state.get(key) == sha:
            same += 1
        else:
            size = len(data.decode("utf-8", "replace"))
            (changed if key in state else new)[key] = {"cesta": path, "znaku": size, "sha": sha}
    folders = tuple(nfc(s) + "/" for s in vault.sources)
    gone = {key: sha for key, sha in state.items() if key not in seen and key.startswith(folders)}
    moved, deleted = {}, {}
    for old, sha in gone.items():
        twins = [key for key in new if new[key]["sha"] == sha]
        if len(twins) == 1 and list(gone.values()).count(sha) == 1 and new[twins[0]]["znaku"]:
            moved[twins[0]] = {"cesta": new.pop(twins[0])["cesta"], "puvodni": old, "sha": sha}
        else:
            deleted[old] = {"cesta": old, "sha": None}

    kinds = {"presunuta": moved, "smazana": deleted, "zmenena": changed, "nova": new}
    texts = {}
    if changed or gone:
        texts = {p.name: fold(p.read_text(encoding="utf-8", errors="replace")) for p in vault.concepts.glob("*.md")}
    data = {"pocty": {**{k: len(v) for k, v in kinds.items()}, "beze_zmeny": same, "vynechano": skipped}}
    text = ["Nové: {nova}   změněné: {zmenena}   přesunuté: {presunuta}   smazané: {smazana}   "
            "beze změny: {beze_zmeny}".format(**data["pocty"])]
    saved, waiting = {}, []
    for kind, notes in kinds.items():
        for key, note in notes.items():
            sha = note.pop("sha")
            ident = hashlib.sha256(f"{kind}|{key}|{sha}".encode("utf-8", "replace")).hexdigest()[:10]
            saved[ident] = {"cesta": key, "puvodni": note.get("puvodni"), "sha": sha}
            if limit and len(saved) > limit:
                waiting.append(note.get("znaku", 0))
                continue
            if kind != "nova":
                link = "[[" + fold(note.get("puvodni") or key)[:-3]
                links = tuple(link + end for end in ("#", "|", "\\|", "]]"))
                note["pojmy"] = sorted(f for f, t in texts.items() if any(x in t for x in links))
            data.setdefault(kind, []).append({"id": ident, **note})
            text.append(f"  {ident}  {kind}  {note['cesta']}")
    write(vault, "scan.json", json.dumps(saved, ensure_ascii=False, indent=0) + "\n")
    if waiting:
        data["ceka"] = {"zapisku": len(waiting), "znaku": sum(waiting)}
        text.append(f"Na příště čeká: {len(waiting)} (asi {sum(waiting)} znaků)")
    if drawings:
        data["kresby"] = first_ten(drawings)
        text += [f"Vynechané kresby: {len(drawings)}"] + [f"  {path}" for path in first_ten(drawings)]
    if unread:
        data["necitelne"] = unread
        text += [f"Nejde přečíst, zkus scan později: {path}" for path in unread]
    return (1 if unread else 0), data, text


def done(vault, idents):
    found, state = load(vault, "scan.json"), load(vault, "state.json")
    unknown = [i for i in idents if i not in found]
    marked = [found[i] for i in idents if i in found]
    for note in marked:
        state.pop(note["puvodni"] or note["cesta"], None)
        if note["sha"]:
            state[note["cesta"]] = note["sha"]
    if marked:
        write(vault, "state.json", json.dumps(dict(sorted(state.items())), ensure_ascii=False, indent=0) + "\n")
    text = [f"Označeno jako zpracované: {len(marked)}"]
    if unknown:
        text.append(f"Poslední scan nezná: {', '.join(unknown)}. Spusť scan znovu.")
    return (1 if unknown else 0), {"oznaceno": len(marked), **({"nezname": unknown} if unknown else {})}, text


def manifest(names):
    return json.dumps(sorted(names), ensure_ascii=False, indent=0) + "\n"


def index(vault):
    concepts = load_concepts(vault)
    rows = [["name", "aliases", "predmet", "definice", "soubor"]]
    rows += [[c.name, " | ".join(c.aliases), " | ".join(c.subjects), c.definition, c.file] for c in concepts]
    write(vault, "pojmy.tsv", "".join("\t".join(map(one_line, row)) + "\n" for row in rows))
    write(vault, "manifest.json", manifest(c.file for c in concepts))
    return 0, {"pojmu": len(concepts)}, [f"Přehled pojmů: {len(concepts)}"]


def find(vault, words):
    """Antigravity CLI has no search of its own; accents and case do not matter."""
    def bare(text):
        return "".join(c for c in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(c)).strip()

    words, hits = [bare(word) for word in words if bare(word)], []
    for c in load_concepts(vault):
        places = " ".join((c.stem, c.name, *c.aliases)), c.definition
        found = [i for i, place in enumerate(places) for word in words if word in bare(place)]
        if found:
            hits.append((found[0], -len(found), f"{c.file}: {one_line(c.definition)[:150]}"))
    lines = [line for _, _, line in sorted(hits)[:30]]
    return 0, {"nalezeno": len(hits), "pojmy": lines}, [f"Nalezeno: {len(hits)}", *lines]


def check(vault):
    concepts, found, names = load_concepts(vault), [], {}
    targets = {fold(c.stem) for c in concepts}
    for path in source_notes(vault):
        targets |= {fold(path[:-3]), fold(path[:-3].split("/")[-1])}
    try:
        queue = (vault.index / "konflikty.md").read_text(encoding="utf-8-sig")
    except (OSError, ValueError):
        queue = ""
    waiting = {fold(target) for _, target in read_concept("konflikty.md", queue).links}

    def exists(target):         # a name may hold "#" itself: C# základy#Úvod
        ends = [len(target)] + [m.start() for m in re.finditer("#", target)]
        paths = [re.sub(r"^(secondbrain/)?pojmy/|\.md$", "", fold(target[:end].strip())) for end in ends]
        return target.startswith("#") or any(p in targets or re.search(r"\.[a-z0-9]{2,10}$", p) for p in paths)

    for path in sorted(vault.concepts.rglob("*.md")):
        inner = path.relative_to(vault.concepts)
        if inner.parts[1:] and not any(part.startswith(".") for part in inner.parts):
            found.append((inner.as_posix(), "pojem patří přímo do secondbrain/pojmy, ne do podsložky"))
    for c in concepts:
        found += [(f"{c.file}:{line}", problem) for line, problem in c.problems]
        found += [(f"{c.file}:{line}", f"[[{t}]] nikam nevede") for line, t in c.links if not exists(t)]
        found += [(c.file, c.odd)] if c.odd else []
        if c.status == "conflict" and fold(c.stem) not in waiting:
            found.append((c.file, "má status conflict, ale chybí v konflikty.md"))
        for name in {n if len(n) <= 3 else fold(n) for n in (c.stem, c.name, *c.aliases)}:     # CO is not Co
            names.setdefault(name, []).append(c.file)
    found += [(files[0], f"název „{name}“ má i {', '.join(files[1:])}") for name, files in names.items() if files[1:]]
    data = {"pojmu": len(concepts), "nalezu": len(found)}
    if found:
        data["nalezy"] = [{"kde": where, "text": text} for where, text in found[:20]]
    return (1 if found else 0), data, [f"Nálezů v pojmech: {len(found)}"] + [f"  {where}  {text}" for where, text in found]


# ---------------------------------------------------------------- the public folder

def git(web, *args, names=(), index=None, ok=(0,), why="Git to odmítl: {}"):
    """Output of Git run in the public folder. No time limit: a killed Git leaves its lock behind."""
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    env.update(LC_ALL="C", GIT_TERMINAL_PROMPT="0", **({"GIT_INDEX_FILE": index} if index else {}))
    command = ["git"]
    for setting in ("safecrlf=false", "autocrlf=false", "ignorecase=false", "longpaths=true", "hooksPath=/dev/null"):
        command += ["-c", "core." + setting]
    try:
        run = subprocess.run([*command, *args], cwd=str(web).removeprefix("\\\\?\\"), env=env, capture_output=True,
                             input="".join(name + "\0" for name in names).encode("utf-8"))
    except FileNotFoundError:
        raise Stop("Git není nainstalovaný")
    if run.returncode not in ok:
        raise Stop(why.format((run.stdout + run.stderr).decode("utf-8", "replace").strip()[-300:]))
    return run.stdout.decode("utf-8", "replace")


def to_publish(vault):
    """{path: bytes} of everything that goes out."""
    if leads_away(vault.root, vault.concepts):
        raise Stop("složka secondbrain/pojmy je jen odkaz jinam")
    for path in vault.concepts.glob("*"):       # names with a dot are of plugins (.space) and never go out
        fits = path.suffix == ".md" and path.is_file() and not leads_away(vault.root, path)
        if not fits and not path.name.startswith("."):
            raise Stop(f"secondbrain/pojmy/{path.name} tam nepatří, smí tam být jen soubory .md")
    concepts, drawings, exported = load_concepts(vault), [], {}
    if vault.drawings:
        folder = vault.root / "_DATA/Attachments"
        found = [p for p in folder.glob("[!.]*.svg") if p.is_file() and not leads_away(folder, p)]
        exported = {**{fold(p.name): p for p in found}, **{nfc(p.name): p for p in found}}
    for file, embed in ((c.file, e) for c in concepts for e in c.embeds if exported):
        for name in (embed, re.sub(r"#[^#]*$", "", embed).strip()):     # the website tries the same two
            name = re.sub(r"\.md$", "", name.removeprefix("_DATA/Attachments/"), flags=re.I) + ".svg"
            if source := exported.get(name) or exported.get(fold(name)):
                drawings.append((f"_DATA/Attachments/{name}", source.read_bytes(), file))
                break
    files, seen = {}, {}
    for path, data, file in [(f"secondbrain/pojmy/{nfc(c.file)}", c.data, c.file) for c in concepts] + drawings:
        path2, file2 = seen.setdefault(fold(path), (path, file))
        if path != path2 or file != file2 and path.endswith(".md"):
            raise Stop(f"{path2} (pojem {file2}) a {path} (pojem {file}) se liší jen velikostí písmen nebo zápisem "
                       "háčků, napiš to všude stejně")
        files[path] = data
    for c in concepts:
        if c.odd or c.empty:
            raise Stop(f"secondbrain/pojmy/{c.file} {c.odd or 'je prázdný'}, oprav ho nebo ho dej jinam")
    names = manifest(nfc(c.file) for c in concepts)
    return {**files, "secondbrain/index/manifest.json": names.encode("utf-8")}


def check_web(vault, web, files):
    """Stops when the public folder is not what it should be; otherwise our files that Git knows there."""
    def inside(path, folder):
        path = Path(os.path.realpath(path))
        return any(os.path.samefile(p, folder) for p in (path, *path.parents))

    if not os.path.isabs(vault.web) or not web.is_dir():
        raise Stop(f"složka „{vault.web}“ neexistuje, napiš do config.json celou cestu")
    private = [p for p in (vault.root, vault.root / "_DATA", *(vault.root / s for s in vault.sources)) if p.exists()]
    if any(inside(web, p) or inside(p, web) for p in private):
        raise Stop("veřejná složka nesmí ležet ve vaultu ani vault v ní")
    if not (web / "index.html").is_file():
        raise Stop("ve veřejné složce chybí index.html, je to opravdu složka webu?")
    if git(web, "rev-parse", "--is-inside-work-tree", "--show-prefix", ok=(0, 128)).split() != ["true"]:
        raise Stop("veřejná složka není klon repozitáře, nebo ji Git odmítá otevřít")
    heads = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD")
    if (any(git(web, "rev-parse", "-q", "--verify", head, ok=(0, 1)) for head in heads)
            or not git(web, "symbolic-ref", "-q", "HEAD", ok=(0, 1)) or git(web, "ls-files", "--unmerged")):
        raise Stop("ve veřejné složce je něco rozdělaného (merge, rebase, stará verze), nejdřív to dokonči")
    git(web, "var", "GIT_COMMITTER_IDENT", why="Git nezná tvé jméno a e-mail, vyplň je v GitHub Desktop: Settings, Git")
    lock = web / git(web, "rev-parse", "--git-path", "index.lock").rstrip("\n")
    if lock.exists():
        raise Stop("ve veřejné složce právě pracuje jiný Git. Zavři GitHub Desktop a zkus to znovu; když to nepomůže, "
                   "smaž soubor " + str(lock).removeprefix("\\\\?\\"))
    listed = git(web, "ls-files", "-z") + git(web, "ls-tree", "-r", "-z", "--name-only", "HEAD", ok=(0, 128))
    ours = {name for name in listed.split("\0") if fold(name).startswith(("secondbrain/", "_data/"))}
    if foreign := sorted(name for name in ours if not PUBLIC_FILE.fullmatch(name)):
        raise Stop(f"{foreign[0]} je uložený v repozitáři webu a nepatří tam, smaž ho tam a ulož to (Commit)")
    kept = {fold(name) for name in files}
    known = kept | {fold(name) for name in ours}
    for folder in filter(lambda f: os.path.lexists(web / f), PUBLIC_FOLDERS):
        if leads_away(web, web / folder) or not (web / folder).is_dir():
            raise Stop(f"{folder} ve veřejné složce má být obyčejná složka")
        for path in (web / folder).iterdir():
            name = f"{folder}/{path.name}"
            fits = PUBLIC_FILE.fullmatch(name) and fold(name) in known and path.is_file() and not leads_away(web, path)
            if not fits and name not in PUBLIC_FOLDERS and path.name != TEMPORARY:
                raise Stop(f"{name} do veřejné složky nepatří, dej ho pryč")
    published = [fold(name) for name in ours if name.endswith(".md")]
    lost = len([name for name in published if name not in kept])
    if lost and len(files) == 1 or lost > 5 and lost * 2 > len(published):
        raise Stop(f"ve vaultu chybí {lost} z {len(published)} pojmů, které jsou na webu. Vrať je do secondbrain/pojmy ze "
                   f"zálohy. Jestli mají zmizet, smaž je sám i v {vault.web} a ulož to tam (Commit), pak zkus finish znovu")
    if ignored := git(web, "check-ignore", "-z", "--no-index", "--stdin", names=files, ok=(0, 1)):
        first = ignored.split("\0")[0]
        raise Stop(f"soubor .gitignore ve veřejné složce zakazuje uložit {first}")
    return ours


def publish(vault):
    """Makes the public folder match the vault and commits exactly our files there."""
    def no(reason, code=1):
        return code, {"web": {"ulozeno": False, "duvod": reason}}, [f"Web: neuloženo, {reason}"]

    if not vault.web:
        return no("veřejná složka není nastavená („web“ v config.json)", 0)
    try:
        web, files = full(vault.web), to_publish(vault)
        gone = check_web(vault, web, files) - set(files)
        branch, default = (git(web, "symbolic-ref", "-q", ref, ok=(0, 1)).strip().split("/", cut)[-1]
                           for ref, cut in (("HEAD", 2), ("refs/remotes/origin/HEAD", 3)))
        for name in (*gone, *(f"{folder}/{TEMPORARY}" for folder in PUBLIC_FOLDERS)):
            (web / name).unlink(missing_ok=True)
        for name, data in files.items():
            if not (web / name).is_file() or (web / name).read_bytes() != data:
                put(web / name, data)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            # Committed from an own index (the last commit + our files), so what the person has staged stays out.
            own = os.path.join(folder, "index")
            old = git(web, "rev-parse", "-q", "--verify", "HEAD", ok=(0, 1)).strip()     # "" before the first commit
            if old:
                git(web, "read-tree", old, index=own)
            for index in (None, own):
                git(web, "update-index", "-z", "--force-remove", "--stdin", names=gone, index=index)
                git(web, "update-index", "-z", "--add", "--stdin", names=files, index=index)
            changes = git(web, "diff", "--cached", "--numstat", "-z", "--no-renames", index=own).split("\0")[:-1]
            if not changes:
                return no("žádné změny", 0)
            new = git(web, "commit-tree", git(web, "write-tree", index=own).strip(), *(["-p", old] if old else []),
                      "-m", "Second brain: aktualizace pojmů").strip()
            git(web, "update-ref", "-m", "brain.py finish", "HEAD", new, old,       # refuses when HEAD is not old
                why="ve veřejné složce mezitím přibyl jiný commit, zkus to znovu ({})")
    except (Stop, OSError, ValueError) as e:
        return no(str(e))
    kept, notices = {fold(name) for name in files}, []
    if branch not in ([default] if default else ["main", "master"]):
        notices.append(f"uloženo do větve {branch}, web je ve větvi {default or 'main'}")
    notices += [f"{name.split('/')[-1]}: {'zmizel z vaultu' if name.endswith('.md') else 'kresba smazaná z webu'}"
                for name in sorted(gone) if fold(name) not in kept]
    counts = [line.split("\t") for line in changes if line.endswith(".md") and line[0] != "-"]
    notices += [f"{name.split('/')[-1]}: ubylo {int(lost) - int(added)} řádků" for added, lost, name in counts
                if int(lost) > int(added) and name not in gone]
    return 0, {"web": {"ulozeno": True}, **({"upozorneni": first_ten(notices)} if notices else {})}, [
        "Web: uloženo, zatím jen v tomto počítači"] + [f"Upozornění, zkontroluj: {text}" for text in first_ten(notices)]


def finish(vault, idents):
    steps = [done(vault, idents)] if idents else []
    steps += [index(vault), check(vault), publish(vault)]
    return max(s[0] for s in steps), {k: v for s in steps for k, v in s[1].items()}, [t for s in steps for t in s[2]]


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace", newline="\n")
    parser = argparse.ArgumentParser(prog="brain.py", description="Second brain: počítání a kontroly bez AI.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, run, text in (("scan", scan, "vypíše nové a změněné zápisky"), ("done", done, "označí je jako zpracované"),
                            ("find", find, "najde pojmy podle slov"), ("index", index, "obnoví přehled pojmů"),
                            ("check", check, "najde rozbité pojmy"),
                            ("finish", finish, "done + index + check + uložení do veřejné složky")):
        command = commands.add_parser(name, help=text)
        command.set_defaults(run=run, given=None)
        command.add_argument("--json", action="store_true", help="krátký výstup pro AI")
        if run is scan:
            command.add_argument("--limit", dest="given", type=int, default=5, help="kolik jich teď vypsat, 0 = všechny")
        if run in (done, finish):
            command.add_argument("given", nargs="+" if run is done else "*", metavar="ID", help="id ze scanu")
        if run is find:
            command.add_argument("given", nargs="+", metavar="SLOVO", help="stačí začátek slova")
    args = parser.parse_args()
    try:
        vault = find_vault(__file__)
        code, data, text = args.run(vault) if args.given is None else args.run(vault, args.given)
    except (Stop, OSError) as e:
        code, data, text = 2, {"chyba": str(e)}, [str(e)]
    if args.json:
        print(json.dumps({"prikaz": args.command, "kod": code, **data}, ensure_ascii=False, separators=(",", ":")))
    else:
        print("\n".join(text))
    return code


if __name__ == "__main__":
    sys.exit(main())
