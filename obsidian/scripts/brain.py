#!/usr/bin/env python3
"""brain.py - the part of the second brain that costs no AI tokens. Python 3.10+, nothing to install.
Lives in Vault/secondbrain/scripts/ next to config.json (the list of source folders).

    python secondbrain/scripts/brain.py scan [--limit N]   what is new or changed; N at once (5, about 25,000 characters), 0 = all
    python secondbrain/scripts/brain.py done ID ...        marks notes from the last scan as processed
    python secondbrain/scripts/brain.py find WORD ...      concepts with any of the words, beginnings are enough
    python secondbrain/scripts/brain.py index              writes pojmy.tsv
    python secondbrain/scripts/brain.py check              reports broken concepts, repairs nothing
    python secondbrain/scripts/brain.py finish [ID ...]    done + index + check + the map

--json prints one short line with "prikaz", "kod" and these (empty lists are left out):
    scan    "pocty": {"presunuta", "smazana", "zmenena", "nova", "beze_zmeny", "vynechano"}, then for the first
            four a list of {"id", "cesta", "znaku", "radku", "radky", "puvodni", "pojmy"} (radky = only these lines
            are new, [] = something was only deleted; pojmy = concept files that link to it, or to these parts),
            "ceka": {"zapisku", "znaku"} for what did not fit under the limit, "necitelne": [path],
            "kresby": [path] of the Excalidraw drawings left out (the first 10, then "a další: N")
    done    "oznaceno": number, "nezname": [id]
    find    "nalezeno": number, "pojmy": ["ATP.md: definition"] (the first 30, those with the word in the name first)
    index   "pojmu": number
    check   "pojmu", "nalezu", "nalezy": [{"kde": "ATP.md:9", "text"}] (the first 20)
    finish  like done (with IDs) and check, "chybi": ["Buňka.md: Korek"] = headings, lines and pictures of the
            notes that did not get into any concept ("dal" = what to do about it),
            "mapa": {"ulozeno": true} or {"ulozeno": false, "duvod"}; "upozorneni":
            ["ATP.md: ubylo 5 řádků"]; a person should look at them, it is nothing for the AI to repair
Exit code ("kod"): 0 fine, 1 finished but something needs attention, 2 stopped, the reason is in "chyba".

It writes only into secondbrain/: index/scan.json (last scan), index/state.json (processed notes: hash of the note and of its parts),
index/pojmy.tsv (header, then name, aliases, predmet, definice, soubor), index/chybi.md, mapa.html and zalohy/. Everything else in the
vault is only read. Hashes ignore BOM and CRLF, so moving to Linux changes nothing. Nothing goes to the internet.

mapa.html is scripts/index.html with the text of all concepts inside. Pictures are linked, not copied: ![[X]] shows
X.svg (or X.png), which Excalidraw exports beside the drawing, wherever it lies in the vault.
zalohy/DATE TIME.zip is the undo: the concepts before and after each run when they changed, the last 30.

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
import io
import json
import os
import re
import sys
import time
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote

DRAWING = re.compile(rb"\A(\xef\xbb\xbf)?---\r?\n((?!---).*\n)*?excalidraw-plugin\s*:")
LINK = re.compile(r"(!?)\[\[(.+?)\]\]")
BULLET = re.compile(r"(?:[-*+]|\d+[.)])\s+")
TEMPORARY = ".brain.tmp"
COPY = re.compile(r"\d{4}-\d\d-\d\d \d\d\.\d\d\.\d\d\.zip")
AT_ONCE = 25000         # characters of notes in one scan; a longer note goes alone
PICTURES = (".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".bmp")
LOOK = re.compile(r'\s*(#{1,6}\s|#vložit\b|```|===|---\s*(~.*)?$|flexGrow=|type:\s*\w+\s*$|\[\[[^\]]*\]\]\s*$|"(?!label|value|title)\w+"\s*:)', re.I)
PLACE = '<script type="application/json" id="vaultData"></script>'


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
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise Stop('config.json chybí nebo je poškozený. Má vypadat takto: '
                   '{"zdroje": [{"nazev": "Škola", "slozka": "Škola"}]}, v cestách s /')
    if not folders:
        raise Stop("config.json: v „zdroje“ není žádná složka se zápisky.")
    for folder in folders:
        if folder[:1] in ("", ".") or "/." in folder or ":" in folder or fold(folder).split("/")[0] == "secondbrain":
            raise Stop(f"config.json: „{folder}“ nemůže být zdrojová složka.")
        place = vault.root
        for part in folder.split("/"):      # Windows would open "škola" too, but links and processed notes say "Škola"
            if not (place / part).is_dir() or nfc(part) not in map(nfc, os.listdir(place)):
                raise Stop(f"Zdrojová složka „{folder}“ nejde najít, zkontroluj i velká a malá písmena. Nic jsem nezměnil.")
            place /= part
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


def write(vault, name, data):
    """The only place that writes in the vault: name is mapa.html, zalohy/... or index/... in secondbrain/."""
    target = vault.index.parent / name
    if leads_away(vault.root, target.parent):
        raise Stop(f"Složka {target.parent.name} v secondbrain je jen odkaz jinam. Tam brain.py nezapisuje.")
    put(target, data if isinstance(data, bytes) else data.encode("utf-8", "replace"))


def load(vault, name):
    try:
        data = json.loads((vault.index / name).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return {}
    except ValueError:
        data = None
    if isinstance(data, dict) and (name != "state.json" or all(isinstance(sha, str) for sha in data.values())):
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


def bare(text):
    """A heading as a link may write it: letters and digits only, without accents."""
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold()) if c.isalnum())


def sections(data):
    """The note cut at its headings: [(first line, last line, headings from the top one down, hash, does it say anything)]."""
    lines = nfc(plain(data).decode("utf-8", "replace")).rstrip("\n").split("\n")
    body, start = visible(lines), 0
    if lines[0].strip() == "---":
        start = next((i + 1 for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), 0)
    marks = {i: m for i in range(start, len(lines)) if (m := re.match(r"(#{1,6})\s+(.*?)[\s#]*$", body[i]))}
    out, path, cuts = [], [], sorted({0, *marks, len(lines)})
    for first, end in zip(cuts, cuts[1:]):
        if first in marks:
            level = len(marks[first][1])
            path = [(n, title) for n, title in path if n < level] + [(level, marks[first][2])]
        text = "\n".join(line.rstrip() for line in lines[first:end]).strip()
        own = "\n".join([*(title for _, title in path[:-1]), text])      # the same text under another heading is new
        says = re.search(r"\w", re.sub(r"!?\[\[.*?\]\]|<[^>]*>|(?m:^\w+=\S*$)|#vložit.*|`{3,}.*", "", "\n".join(lines[max(first + (first in marks), start):end])))
        out.append((first + 1, end, [title for _, title in path], hashlib.sha256(own.encode()).hexdigest()[:8], bool(says)))
    return out


def scan(vault, limit):
    load_concepts(vault)        # stops here when one cannot be read
    backup(vault)       # as it was before the AI starts
    state = load(vault, "state.json")
    new, changed, seen, unread, drawings, same, skipped, older = {}, {}, set(), [], [], 0, 0, False
    paths = source_notes(vault)
    here, written = {nfc(path) for path in paths}, {fold(key): key for key in state}
    for key in here - state.keys():         # the same note, only the letter case of a folder or name is other
        if fold(key) in written and written[fold(key)] not in here:
            state[key], older = state.pop(written.pop(fold(key))), True
    for path in paths:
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
        if state.get(key, "").split(" ")[0] == sha:
            same += 1
            if state[key] == sha:       # processed by the first version, which did not know parts
                state[key], older = " ".join([sha, *(part[3] for part in sections(data))]), True
        else:
            parts, known = sections(data), state.get(key, "").split(" ")[1:]
            fresh = [part for part in parts if part[3] not in known]
            note = {"cesta": path, "znaku": len(data.decode("utf-8", "replace")), "radku": parts[-1][1], "sha": sha,
                    "casti": " ".join([sha, *(part[3] for part in parts)]), "nadpisy": [p[2] for p in fresh if p[4]],
                    "useky": [p[:2] for p in fresh]}
            if len(fresh) < len(parts):         # an old note: only what is new in it
                lines, spans = plain(data).decode("utf-8", "replace").split("\n"), []
                for first, last, *_ in fresh:
                    spans[-1:] = [(spans[-1][0], last)] if spans and spans[-1][1] + 1 == first else [*spans[-1:], (first, last)]
                note["radky"] = [f"{first}-{last}" for first, last in spans]
                note["znaku"] = sum(len("\n".join(lines[first - 1:last])) for first, last in spans)
            (changed if key in state else new)[key] = note
    folders = tuple(nfc(s) + "/" for s in vault.sources)
    gone = {key: sha for key, sha in state.items() if key not in seen and key.startswith(folders)}
    moved, deleted = {}, {}
    for old, sha in ((old, sha.split(" ")[0]) for old, sha in gone.items()):
        twins = [key for key in new if new[key]["sha"] == sha]
        if len(twins) == 1 and [s.split(" ")[0] for s in gone.values()].count(sha) == 1 and new[twins[0]]["znaku"]:
            twin = new.pop(twins[0])
            moved[twins[0]] = {"cesta": twin["cesta"], "puvodni": old, "sha": sha, "casti": twin["casti"]}
        else:
            deleted[old] = {"cesta": old, "sha": None}

    kinds = {"presunuta": moved, "smazana": deleted, "zmenena": changed, "nova": new}
    texts = {}
    if changed or gone:
        texts = {p.name: fold(p.read_text(encoding="utf-8", errors="replace")) for p in vault.concepts.glob("*.md")}
    data = {"pocty": {**{k: len(v) for k, v in kinds.items()}, "beze_zmeny": same, "vynechano": skipped}}
    text = ["Nové: {nova}   změněné: {zmenena}   přesunuté: {presunuta}   smazané: {smazana}   "
            "beze změny: {beze_zmeny}".format(**data["pocty"])]
    saved, waiting, total = {}, [], 0
    for kind, notes in kinds.items():
        for key, note in notes.items():
            sha = note.pop("sha")
            ident = hashlib.sha256(f"{kind}|{key}|{sha}".encode("utf-8", "replace")).hexdigest()[:10]
            headings, parts, size = note.pop("nadpisy", []), note.pop("useky", []), note.get("znaku", 0)
            saved[ident] = {"cesta": key, "puvodni": note.get("puvodni"), "sha": note.pop("casti", None), "useky": parts}
            if limit and (len(saved) - len(waiting) > limit or total and total + size > AT_ONCE):
                waiting.append(size)
                continue
            total += size
            if kind != "nova":
                link = "[[" + fold(note.get("puvodni") or key)[:-3]
                links = tuple(link + end for end in ("#", "|", "\\|", "]]"))
                if "radky" in note:             # only concepts from the changed parts, "" = a link to the whole note
                    links = tuple(link + "#" * bool(t) + t + end for t in {fold(t) for p in headings for t in p} | {""}
                                  for end in ("|", "\\|", "]]"))
                note["pojmy"] = sorted(f for f, t in texts.items() if any(x in t for x in links))
            data.setdefault(kind, []).append({"id": ident, **note})
            text.append(f"  {ident}  {kind}  {note['cesta']}")
    if older:
        write(vault, "index/state.json", json.dumps(dict(sorted(state.items())), ensure_ascii=False, indent=0) + "\n")
    write(vault, "index/scan.json", json.dumps(saved, ensure_ascii=False, indent=0) + "\n")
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
        write(vault, "index/state.json", json.dumps(dict(sorted(state.items())), ensure_ascii=False, indent=0) + "\n")
    text = [f"Označeno jako zpracované: {len(marked)}"]
    if unknown:
        text.append(f"Poslední scan nezná: {', '.join(unknown)}. Spusť scan znovu.")
    return (1 if unknown else 0), {"oznaceno": len(marked), **({"nezname": unknown} if unknown else {})}, text


def index(vault):
    concepts = load_concepts(vault)
    rows = [["name", "aliases", "predmet", "definice", "soubor"]]
    rows += [[c.name, " | ".join(c.aliases), " | ".join(c.subjects), c.definition, c.file] for c in concepts]
    write(vault, "index/pojmy.tsv", "".join("\t".join(map(one_line, row)) + "\n" for row in rows))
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
        if "/" in target and any((vault.root / f"{re.sub(r'[.]md$', '', target[:end].strip())}.md").is_file() for end in ends):
            return True             # a note of a subject that is not in config.json now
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


# ---------------------------------------------------------------- the copies and the map

def backup(vault):
    """The undo: a new zip of the concepts whenever they differ from the last one, 30 are kept. Returns what the last one held."""
    folder = vault.index.parent / "zalohy"
    now = {f"pojmy/{p.name}": p.read_bytes() for p in vault.concepts.glob("[!.]*.md") if p.is_file()}
    now |= {f"index/{name}": (vault.index / name).read_bytes() for name in ("konflikty.md", "state.json")
            if now and (vault.index / name).is_file()}
    copies, last = sorted(p for p in folder.glob("*.zip") if COPY.fullmatch(p.name)), {}
    if copies:
        try:
            with zipfile.ZipFile(copies[-1]) as z:
                last = {name: z.read(name) for name in z.namelist()}
        except Exception:                           # zipfile knows many ways to say that a file is damaged
            pass                                    # a damaged copy stays and a good one is made
    if now and now != last:
        memory = io.BytesIO()
        with zipfile.ZipFile(memory, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in now.items():
                z.writestr(name, data)
        while (folder / f"{time.strftime('%Y-%m-%d %H.%M.%S')}.zip").exists():
            time.sleep(0.1)
        write(vault, f"zalohy/{time.strftime('%Y-%m-%d %H.%M.%S')}.zip", memory.getvalue())
        for old in copies[:-29]:
            old.unlink(missing_ok=True)
    return last


def find_pictures(vault, concepts):
    """({embed as it is written: path in the vault}, notices). Looks at names only, as Obsidian does, in the whole vault."""
    there, pictures, notices = {}, {}, []       # there: {file name: [paths]}
    for folder, folders, files in os.walk(vault.root):
        folders[:] = sorted(f for f in folders if not f.startswith(".") and Path(folder, f) != vault.index.parent)
        for name in files:
            if name.lower().endswith((*PICTURES, ".md")):
                there.setdefault(fold(name), []).append(Path(folder, name).relative_to(vault.root).as_posix())
    for c in concepts:
        beside = (p[:-3] + ext for p in there.get(fold(c.file), []) for ext in (".svg", ".png"))
        if any(p in there.get(fold(p.split("/")[-1]), []) for p in beside):
            notices.append(f"{c.file}: stejně se jmenuje kresba, Obsidian je může zaměnit. Přejmenuj pojem v Obsidianu")
    for c, embed in ((c, embed) for c in concepts for embed in c.embeds):
        forms = [re.sub(r"\.md$", "", e.strip().strip("/"), flags=re.I) for e in (embed, re.sub(r"#[^#]*$", "", embed))]
        found, exact = [], []
        for name in (n for f in forms for n in ([f] if f.lower().endswith(PICTURES) else [f + ".svg", f + ".png"])):
            name = fold(name)                   # "Bio/x.svg" is only an x.svg in a folder Bio
            found = found or [p for p in there.get(name.split("/")[-1], []) if ("/" + fold(p)).endswith("/" + name)]
            exact = exact or [p for p in found if fold(p) == name]
        if not found:
            notices.append(f"{c.file}: ![[{embed}]] v mapě chybí, nemá obrázek")
            continue
        path = min(exact or found, key=lambda p: (not p.startswith("_DATA/"), p.count("/"), p))
        pictures[nfc(embed)] = path
        if len(found) > 1 and not exact:
            notices.append(f"{c.file}: obrázků ![[{embed}]] je ve vaultu víc, v mapě je {path}")
        drawing = path.rsplit(".", 1)[0] + ".md"
        if drawing in there.get(fold(drawing.split("/")[-1]), []):
            if (vault.root / drawing).stat().st_mtime > (vault.root / path).stat().st_mtime + 60:
                notices.append(f"{c.file}: ![[{embed}]] je v mapě ve starší podobě, než je kresba")
    return pictures, notices


def make_map(vault, last):
    """secondbrain/mapa.html = the website with all concepts inside, opened by a double click. Pictures stay where they are."""
    concepts = load_concepts(vault)
    kept = {f"pojmy/{c.file}": c.data for c in concepts}
    old = {name: data for name, data in last.items() if name.startswith("pojmy/")}
    notices = [f"{name[6:]}: zmizel, je v poslední záloze" for name in old if name not in kept]
    notices += [f"{name[6:]}: ubylo {fewer} řádků" for name, data in old.items()
                if name in kept and (fewer := data.count(b"\n") - kept[name].count(b"\n")) > 0]
    pictures, more = find_pictures(vault, concepts)
    notices = {"upozorneni": first_ten(notices + more)} if notices or more else {}
    text = [f"Upozornění, zkontroluj: {n}" for n in notices.get("upozorneni", [])]
    try:
        if not concepts:
            raise Stop("zatím nejsou žádné pojmy")
        try:
            page = (vault.index.parent / "scripts/index.html").read_text(encoding="utf-8")
        except (OSError, ValueError):
            raise Stop("chybí secondbrain/scripts/index.html, zkopíruj ho tam z repozitáře")
        if page.count(PLACE) != 1:
            raise Stop("secondbrain/scripts/index.html je z jiné verze než brain.py, zkopíruj tam oba znovu")
        data = {"pojmy": {nfc(c.file): plain(c.data).decode("utf-8") for c in concepts},
                "obrazky": {embed: "../" + quote(path) for embed, path in pictures.items()}}
        data = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")       # </script> in a note stays a text
        write(vault, "mapa.html", page.replace(PLACE, PLACE.replace("></", f">{data}</")))
    except Stop as e:
        return 1 if concepts else 0, {"mapa": {"ulozeno": False, "duvod": str(e)}, **notices}, [f"Mapa: neuloženo, {e}"] + text
    return 0, {"mapa": {"ulozeno": True}, **notices}, ["Mapa: secondbrain/mapa.html"] + text


def words(text):
    """The first five letters of longer words, and numbers: enough to see whether a sentence is there in other words."""
    plain_text = "".join(c for c in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(c))
    return {w[:5] for w in re.findall(r"[^\W_]+", plain_text) if len(w) > 3 or w.isdigit()}


def drawing_name(target):
    return re.sub(r"(\.md|\.svg|\.png)$", "", fold(re.split(r"\\?\||#", target)[0].strip())).split("/")[-1]


def left_out(vault, note, data):
    """[(first line of the part, text)] of what a note says and no concept has: headings that no concept links to, and under
    the others lines whose words are mostly, or whose numbers are, not in the concepts of that note, and pictures."""
    stem, parts = fold(note["cesta"])[:-3], sections(data)
    own = (stem, stem.split("/")[-1], stem + ".md")
    starts = tuple(o + "#" for o in own[:2])
    concepts = [(c, [fold(target).replace(".md#", "#") for _, target in c.links]) for c in load_concepts(vault)]
    concepts = [(c, links) for c, links in concepts if any(link in own or link.startswith(starts) for link in links)]
    names = {bare(part) for _, links in concepts for link in links for s in starts if link.startswith(s)
             for part in link[len(s):].split("#")}
    if not concepts:
        return [(part[0], "") for part in parts if part[4]]         # nothing at all
    twice, ok = {t for t, n in Counter(bare(p[2][-1]) for p in parts if p[2]).items() if n > 1}, set()
    for path in (part[2] for part in parts if part[4]):
        keys = [bare(title) for title in path]
        ok |= {tuple(path[:i + 1]) for i in range(len(path)) if any(k in names and k not in twice for k in keys[i:])}
        if keys and keys[-1] in twice and keys[-1] in names and (not keys[:-1] or names & set(keys[:-1])):
            ok.add(tuple(path))         # "Průběh" is there twice: it counts with its own parent only
    there = words("\n".join(c.stem + "\n" + c.data.decode("utf-8") for c, _ in concepts))
    pictures = {drawing_name(embed) for c, _ in concepts for embed in c.embeds}
    lines, start, out = data.decode("utf-8", "replace").split("\n"), 0, []
    if lines[0].strip() == "---":
        start = next((i + 1 for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), 0)
    body = visible(lines)
    for first, last, path, _, says in parts:
        if says and path and tuple(path) not in ok:
            out.append((first, " > ".join(path[-2:] if bare(path[-1]) in twice else path[-1:])))
            continue
        for i in range(max(first - 1, start), last):
            asked = words(re.sub(r"\[![^\]]*\]|!\[\[.*?\]\]|</?\w[^<>]*>", " ", lines[i]))
            lost = asked - there        # most of the words, or a year or another number
            if (len(asked) > 1 and not LOOK.match(lines[i])
                    and (len(lost) * 2 > len(asked) or any(w.isdigit() and len(w) > 1 for w in lost))
                    or any(m[1] and drawing_name(m[2]) not in pictures for m in LINK.finditer(body[i]))):
                out.append((first, lines[i].strip()[:120]))
    return out


def uncovered(vault, idents):
    """Says what the finished notes have and the concepts don't: to the AI only from the new parts, so that it looks once
    more, and to the person all of it in index/chybi.md, which stays there when the AI doesn't get to it."""
    found, told = load(vault, "scan.json"), []
    try:
        text = (vault.index / "chybi.md").read_text(encoding="utf-8-sig")
    except (OSError, ValueError):
        text = ""
    before = {part.split("\n")[0]: part for part in re.split(r"(?m)^## ", text)[1:]}
    after = dict(before)
    for note in (found[i] for i in idents if i in found and "useky" in found[i]):
        after.pop(note["puvodni"] or note["cesta"], None)
        try:
            data = plain((vault.root / note["cesta"]).read_bytes()) if note["sha"] else b""
        except OSError:
            continue
        if not note["sha"] or hashlib.sha256(data).hexdigest() != note["sha"].split(" ")[0]:
            continue                    # deleted, or changed meanwhile and the next scan brings it again
        out, fresh, name = left_out(vault, note, data), {part[0] for part in note["useky"]}, note["cesta"].split("/")[-1]
        told += dict.fromkeys(f"{name}: {text}" if text else name for first, text in out if first in fresh)
        if out:
            rows = dict.fromkeys("- " + re.sub(r"^[-*+]\s+", "", text or "celý zápisek") for _, text in out)
            after[note["cesta"]] = "\n".join([note["cesta"], *rows, ""])
    if after != before:
        write(vault, "index/chybi.md", "# Co není v pojmech\n\nPíše skript po každém /ingest. Něco jsou jen pokyny a názvy, "
              "zbytek v pojmech opravdu chybí. Co sis do pojmu dopsal sám, tady smaž.\n\n" + "\n".join("## " + after[path].rstrip("\n") + "\n" for path in sorted(after)))
    told = told[:40] + [f"a další: {len(told) - 40}"] * (len(told) > 40)
    told, text = {"chybi": told, "dal": "Dopiš látku z chybi do pojmů a finish se stejnými id zopakuj jen jednou, zbytek zůstane v chybi.md."}, told
    return 0, told if text else {}, [f"Není v pojmech: {m}" for m in text]


def finish(vault, idents):
    load_concepts(vault)        # stops here when one cannot be read, before any note counts as finished
    steps = [done(vault, idents), uncovered(vault, idents)] if idents else []
    steps += [index(vault), check(vault), make_map(vault, backup(vault))]
    return max(s[0] for s in steps), {k: v for s in steps for k, v in s[1].items()}, [t for s in steps for t in s[2]]


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace", newline="\n")
    parser = argparse.ArgumentParser(prog="brain.py", description="Second brain: počítání a kontroly bez AI.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, run, text in (("scan", scan, "vypíše nové a změněné zápisky"), ("done", done, "označí je jako zpracované"),
                            ("find", find, "najde pojmy podle slov"), ("index", index, "obnoví přehled pojmů"),
                            ("check", check, "najde rozbité pojmy"),
                            ("finish", finish, "done + index + check + mapa")):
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
