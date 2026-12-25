# Handoff specifikace: AI Second Brain v Obsidianu + Web Viewer

Tento dokument slouží jako kompletní zadání a architektonický blueprint pro další generaci / AI agenta. Obsahuje všechna schválená rozhodnutí, přísná omezení i seznam slepých uliček, které se nesmí opakovat.

## 1. Cíl projektu, rozsah a nástroje

* **Jádro systému:** Cost-effective Second Brain složený z **atomických pojmů, definic a pojmenovaných souvislostí** (inspirovaný pojmovým grafem, nikoliv generováním studijních zápisků ani kartiček).

* **Role uživatele vs. AI:** Uživatel si školní materiály zpracovává sám do `.md` souborů. AI z nich při ingestu extrahuje definice/pojmy a při dotazování (`/ask`) dokáže tyto pojmy a jejich vazby seskládat do přesné odpovědi s odkazem na zdroje.

* **Rozsah (Fáze 1):** Zatím výhradně školní Second Brain (`Škola/`), ale architektura musí být modulární pro snadné pozdější připnutí Fáze 2 (`Labky`, `Osobní/Lidé`, `Úkoly/Projekty` apod.) bez přepisování jádra.

* **AI nástroj:** Primárně **Gemini CLI** (Google alternativa ke Claude Code). Uživatel zmínil i alternativu typu *„moonshine“* (pravděpodobně myšlen jiný CLI agent/model, např. Moonshot/Kimi CLI či obdobný lokální/terminálový nástroj). Veškerou logiku proto navrhni **agnosticky** v čistém Markdownu a Pythonu, s konkrétními soubory pro Gemini CLI.

* **Operační systém:** Aktuálně **Windows**, výhledově migrace na **Linux**. Ve skriptech používej výhradně `pathlib`, UTF-8, relativní cesty a technické názvy bez diakritiky a mezer.

* **Proaktivní řešení chyb (DŮLEŽITÉ):** Pokud při návrhu, analýze repozitáře nebo implementaci narazíš na jakoukoliv chybu, nekonzistenci nebo potenciální problém (technický, výkonnostní, s cestami, formátováním či okrajem možností nástroje), **neimplementuj ji naslepo ani se jen neptej**. Okamžitě navrhni nejlepší, nejčistší řešení a rovnou ho použij (včetně krátkého zdůvodnění v dokumentaci/výstupu). *Jedinou výjimkou je tvrdý zákaz měnit vizuální stránku `index.html`, upravovat zdrojovou složku `Škola/` nebo tiše přepisovat faktické konflikty v definicích.*

## 2. Cílová struktura Vaultu a GitHub repozitáře

### A) Struktura Obsidian Vaultu

Všechny soubory Second Brainu musí být pohromadě ve složce `secondbrain/` **na stejné kořenové úrovni** jako `Škola/` a `attachments/`:

```
Vault/
├── Škola/                      # ZDROJOVÉ ZÁPISKY (.md) — pro AI 100% READ-ONLY
├── attachments/                # OBRÁZKY, EXCALIDRAW — tvrdý zákaz v .geminiignore
├── secondbrain/                # CELÝ SECOND BRAIN NA JEDNOM MÍSTĚ
│   ├── pojmy/                  # Plochá složka: 1 pojem = 1 .md soubor (žádné podsložky dle předmětů)
│   ├── index/                  # Generováno lokálním skriptem za 0 tokenů
│   │   ├── pojmy.tsv           # Tenký 1řádkový přehled pojmů pro rychlé vyhledávání AI
│   │   ├── state.json          # SHA-256 hashe již zpracovaných souborů ze Škola/
│   │   └── konflikty.md        # Fronta zjištěných rozporů k rozhodnutí uživatele
│   └── scripts/
│       └── brain.py            # Lokální deterministický skript (0 tokenů)
├── .gemini/
│   └── commands/               # Custom slash příkazy: ingest.toml, ask.toml, resolve.toml
├── .geminiignore               # Blokuje attachments/, .obsidian/, .git/, binární soubory
└── GEMINI.md                   # Stručná a pevná pravidla pro agenta

```

**Proč plochá složka `secondbrain/pojmy/`:** Pojmy jako `ATP` nebo `Difúze` patří do více předmětů současně. Jeden soubor s polem `predmet: [biologie, chemie]` zabrání duplicitám, propojí obory a udrží stabilní `[[wikilinky]]` i cesty pro web.

### B) Struktura GitHub repozitáře (co musí další generace vytvořit)

V repozitáři už existují soubory `index.html` a `data.json` (simulace cílového UI). Repozitář má být organizován následovně:

```
Repo/
├── index.html                  # Existující UI (viz přísná pravidla úprav v sekci 4)
├── data.json                   # Původní referenční data (cílem je nahradit čtením z .md)
├── README.md                   # Jasný, krokový návod jak celý systém nainstalovat a spouštět (execute)
├── obsidian/                   # Hotové soubory k vložení do Obsidian vaultu
│   ├── GEMINI.md
│   ├── .geminiignore
│   ├── .gemini/commands/       # ingest.toml, ask.toml, resolve.toml
│   └── scripts/brain.py        # + config.json pro snadné přidávání dalších složek ve Fázi 2
└── informace/                  # Kompletní dokumentace, pravidla formátování, šablona MD od uživatele,
                                # metodika řešení konfliktů a poznámky pro budoucí Fázi 2

```

## 3. Jak má systém fungovat (Workflow & Klíčová pravidla)

### Oddělení skriptu (0 tokenů) od AI (cost-effective)

1. **Lokální Python skript (`brain.py`):**

   * Porovnává SHA-256 hashe `.md` souborů ve `Škola/` proti `secondbrain/index/state.json` a najde jen nové nebo změněné soubory.

   * Deterministicky odfiltruje prázdné složkové soubory pluginu `Make.md` (`Složka/Složka.md` s minimální velikostí) – AI je nikdy neuvidí.

   * Po každém běhu AI automaticky přegeneruje `pojmy.tsv` (případně tenký seznam `.md` souborů pro `index.html`) a udělá automatický **Git commit** (náhrada za ruční logy a pojistka pro okamžitý rollback).

2. **Routing modelů v Gemini CLI:**

   * `/ingest` (extrakce pojmů a vazeb) běží na levném/rychlém modelu (**Flash**).

   * `/ask` (skládání odpovědí z pojmů) běží na silnějším modelu (**Pro**), který ale čte jen tenký index `pojmy.tsv` + 5–15 vybraných souborů ze `secondbrain/pojmy/`, ne celé školní zápisky.

### Vlastní MD formátování při `/ingest` (DŮLEŽITÉ)

* Uživatel má **bokem připravený vlastní specifický `.md` formátovací soubor/šablonu** (obsahující konkrétní vizuální prvky v Obsidianu, jako jsou vícesloupcová rozložení / columns, obrázky, callouty apod.).

* Příkaz `/ingest` i `GEMINI.md` **musí striktně přebírat a respektovat toto uživatelovo formátování** (další generace si tento vzorový `.md` soubor musí od uživatele na začátku vyžádat a uložit ho do `informace/`).

* Každý pojem musí kromě uživatelova formátu obsahovat kanonický název (1. pád j. č.), `aliases` (zkratky, anglický ekvivalent), odkaz na zdroj (`[[Škola/...#Nadpis]]`) a **pojmenované souvislosti** (`- [[Jiný pojem]] — přesný důvod vztahu`), bez kterých AI nedokáže logicky skládat odpovědi.

### Obrázky a Excalidraw bez otevírání `attachments/`

* Složka `attachments/` je tvrdě blokovaná v `.geminiignore` (0 multimodálních tokenů).

* Skript `brain.py` **nesmí** ze zdrojových poznámek odstraňovat textové embedy obrázků a kreseb (např. `![[smhsmt.excal]]`, `.excalidraw`, `.png`, `.svg`).

* AI čte jen okolní text/nadpisy kolem embedu, přiřadí odkaz podle kontextu ke správnému pojmu a **znak po znaku** zkopíruje přesný text odkazu do pojmu.

* `GEMINI.md` musí obsahovat tvrdý zákaz: AI se **nesmí pokoušet linkované obrázky vyhledávat ani otvírat**. Pokud obrázek v poznámce nemá jednoznačný textový kontext, AI ho nikam nepřipisuje naslepo.

### Řešení konfliktů při novějších informacích

AI **nikdy nesmí potichu přepsat** existující fakt novým, pokud si tvrzení protiřečí. Musí rozlišovat 4 stavy:

| Situace | Chování AI při `/ingest` | 
| ----- | ----- | 
| **1. Čisté rozšíření** (nový příklad, vzorec, vazba) | **Auto-merge:** rovnou doplní pojem, přidá zdroj a aktualizuje datum. | 
| **2. Prohloubení učiva** (zjednodušený vs. pokročilý model) | **Vrstvení:** přesnější definice je hlavní, jednodušší se ponechá s poznámkou o kontextu/ročníku. | 
| **3. Homonymum** (stejné slovo v jiném oboru, např. *vektor*) | **Disambiguace:** rozdělí na `Vektor (matematika).md` a `Vektor (biologie).md`. | 
| **4. Skutečný rozpor / oprava chyby** | **Karanténa:** nepřepisuje definici; přepne `status: conflict`, vloží warning callout s oběma verzemi + zdroji + doporučením (hierarchie: `Maturita` > vyšší ročník > nižší ročník; novější > starší) a zapíše položku do `secondbrain/index/konflikty.md`. Uživatel rozhodne přes `/resolve`. | 

## 4. Kritická pravidla pro `index.html` a přechod z `data.json` na `.md`

Uživatel má v repozitáři hotové `index.html` a `data.json`, jejichž **vizuální podoba mu plně vyhovuje**. Pro jakoukoliv práci na `index.html` platí absolutní zákaz redesignu:

### Co je v `index.html` PŘÍSNĚ ZAKÁZÁNO

* **Žádné vizuální změny** – neměnit barvy, typografii, rozvržení, vzhled uzlů, styl karet ani vizuální charakter animací.

### Jediné 3 povolené zásahy do `index.html`

1. **Optimalizace vyhledávání:** Vylepšit vyhledávání podle kontextu, aliasů a klíčových slov (včetně normalizace diakritiky).

2. **Optimalizace plynulosti mapy:** Technická optimalizace výkonu animací a vykreslování (např. `requestAnimationFrame`, GPU transformace, ořez překreslování), aby se mapa nesekala – při **100% zachování původního vzhledu**.

3. **Přímá kompatibilita se složkou `.md` souborů (náhrada za `data.json`):**

   * Cílem je **nekonvertovat ručně ani duplicitně každý nový pojem do JSON formátu**, ale umožnit `index.html` číst přímo z `.md` souborů vytvořených přes `/ingest` v `secondbrain/pojmy/`.

   * `index.html` musí umět parsovat YAML frontmatter + tělo Markdownu a **věrně v HTML vykreslit Obsidian formátování** používané uživatelem (sloupce / multi-column syntaxe, obrázky, callouty, wikilinky, seznamy, zvýraznění) tak, aby výsledek odpovídal zobrazení v Obsidianu.

### Technická poznámka pro další generaci (aby neudělala chybu)

* **Prohlížeč neumí číst seznam souborů v lokální složce přes `file://`:** Klientský JavaScript z bezpečnostních důvodů nemůže sám procházet obsah složky na disku. Aby `index.html` bralo obsah *přímo z `.md` souborů* bez převádění jejich obsahu do `data.json`, použij čistý dvoukrokový vzor: `brain.py` jen udrží minimalistický seznam názvů souborů (např. `manifest.json` s polem `["ATP.md", "DNA-polymeraza.md"]`) a `index.html` si přes `fetch()` (na lokálním dev serveru nebo hostingu) stáhne a v prohlížeči naparsuje přímo samotné `.md` soubory.

* **Excalidraw v prohlížeči:** Webový prohlížeč neumí nativně vykreslit formát `.excal` / `.excalidraw`. V `informace/` a `README.md` proto doporuč zapnout v Obsidian pluginu Excalidraw automatický export do `.svg`/`.png` – parser v `index.html` pak při zobrazení odkazu `![[nazev.excal]]` automaticky zkusí načíst odpovídající `.svg`/`.png` ze složky `attachments/`.

## 5. Čemu se vyhnout (Zavržené chyby a slepé uličky)

Následující přístupy z původního návrhu byly vědomě **vyhozeny** a další generace je nesmí znovu zavádět:

* **Zákaz editace zdrojové složky `Škola/`:** AI do školních poznámek nevpisuje YAML frontmatter ani `[!related]` callouty — hrozí zničení uživatelských textů a pálí to tokeny. `Škola/` je striktně read-only.

* **Žádné `Materiály → Wiki`, žádné kartičky, žádné vytváření zápisků:** AI pouze extrahuje atomické pojmy a skládá odpovědi z již existujících pojmů.

* **Žádný filtr „posledních 24 hodin“ u `/ingest`:** Při víkendu nebo nemoci soubory propadnou a nikdy se nezaindexují. Vždy sledovat změny přes hashe v `state.json`.

* **Nespoléhat na automatický YAML z `Make.md`:** CLI agent zapisuje přímo na disk mimo Obsidian, takže `Make.md` buď nereaguje, nebo soubory rozbije. Kompletní YAML generuje vždy šablona/AI.

* **Žádná AI rotace `Logs/` (`latest-log.md`) ani `Skill queue`:** LLM je na datumové výpočty, mazání 7 dní starých souborů a správu fronty drahé a nespolehlivé. Historii a rollback řeší **Git**.

* **Žádné pomocné složky `Témata/` a `Subtémata/` s Dataview dotazy:** Pro AI je raw text Dataview dotazu bezcenný a udržování desítek souborů zbytečně komplikuje systém.

* **Žádný monolitický „Ultimate prompt“:** Pravidla musí být krátká a rozdělená do `GEMINI.md` + jednotlivých `.toml` příkazů, jinak agent přestane dodržovat detaily a rostou náklady.

* **Žádné zrcadlové složky `E-Škola` v `_ Data/Excalidraw`:** Při prvním přejmenování se rozpadnou; linkování z textu přes `![[...]]` je bezúdržbové.

* **Žádná AI integrace na IMDB a odklad Fáze 2:** Filmy/knihy patří v budoucnu do bezplatného Obsidian pluginu *Media DB*; `Lidé`, `Labky`, `Úkoly` a `Daily/Weekly` se teď neimplementují, jen se v `config.json` nechá připravený prostor pro rozšíření.

## 6. První kroky pro další generaci (Akční checklist)

Než začneš v repozitáři cokoliv generovat nebo přepisovat, postupuj v tomto pořadí:

1. **Vyžádej si chybějící vstupy od uživatele (pokud ještě nejsou v repozitáři):**

   * Specifický **formátovací `.md` soubor** uživatele (pro pravidla `/ingest` i pro Markdown parser v `index.html`).

   * Přesnou příponu jeho Excalidraw souborů (`.excal` vs. `.excalidraw` vs. `.excalidraw.md`) a preferenci přihlášení do Gemini CLI (osobní bezplatný Google účet vs. API klíč).

2. **Prostuduj existující `index.html` a `data.json`** v repozitáři, zmapuj přesný datový kontrakt, který UI očekává, a navrhni čistý MD → in-memory adapter bez jediného vizuálního zásahu. **Během auditu aktivně hledej jakékoliv chyby, edge cases nebo potenciální problémy (např. bugy ve vyhledávání, sekání animací, kolize formátování, kódování cest Windows/Linux), vyber nejlepší řešení a rovnou ho implementuj.**

3. **Vytvoř složku `obsidian/`** s připravenými soubory (`GEMINI.md`, `.geminiignore`, `.gemini/commands/*.toml`, `scripts/brain.py`, `config.json`).

4. **Vytvoř složku `informace/`** s dokumentací architektury, uloženým formátovacím vzorem, pravidly konfliktů, **seznamem všech nalezených a rovnou opravených problémů** a návodem pro budoucí zapojení Fáze 2.

5. **Napiš `README.md`** s přesným návodem krok za krokem pro Windows (instalace Gemini CLI, Pythonu, Gitu, zapojení `obsidian/` do vaultu a spuštění lokálního webu pro `index.html`).