# Second brain

Zápisky píšeš v Obsidianu jako dosud. AI z nich vytáhne pojmy a skript z nich udělá mapu: soubor, který otevřeš dvojklikem. Do `Škola/` ani do kreseb nikdo nezapisuje.

Ukázka s cizími daty: <https://asterdastar.github.io/Second-brain-test/>

## Co je soukromé

- **Pojmy, kresby i mapa zůstávají v tvém počítači.** Na GitHub nic neposíláš, je tam jen nástroj a ukázka.
- **Text zápisků vidí Google**, když spustíš `/ingest`, a text pojmů při `/ask`. Bez toho AI nefunguje.
- Mapa si z internetu bere jen písma, vzorce a model pro hledání. Tvůj text nikam neposílá.

## Instalace (jednou, Windows)

**Nejdřív zkopíruj celý vault jinam** (jiný disk). Zápisky a kresby jinou zálohu nemají.

1. Nainstaluj Python a Antigravity CLI. V PowerShellu spusť po jednom:
   ```powershell
   winget install 9NQ7512CXL7T -e
   ```
   ```powershell
   irm https://antigravity.google/cli/install.ps1 | iex
   ```
   Pak otevři nové okno PowerShellu. `python --version` a `agy --version` mají vypsat čísla.
2. Na GitHubu dej **Code, Download ZIP**, rozbal ho mimo vault a zkopíruj do vaultu:

   | Odkud | Kam |
   |---|---|
   | `obsidian/GEMINI.md` | hned do vaultu, vedle `Škola/` |
   | `obsidian/.agents/` | taky hned do vaultu |
   | `brain.py` a `config.json` z `obsidian/scripts/` | do `secondbrain/scripts/` (složky vytvoř) |
   | `index.html` | taky do `secondbrain/scripts/` |

3. V `secondbrain/scripts/config.json` napiš do `slozka` jeden předmět, nejlíp ten, ze kterého píšeš nejdřív, třeba `"Škola/Biologie"`. Velká a malá písmena musí sedět. Další předmět později přidej na nový řádek a ten první nech, mezi nimi je čárka:
   ```json
   {
     "zdroje": [
       { "nazev": "Biologie", "slozka": "Škola/Biologie" },
       { "nazev": "Chemie", "slozka": "Škola/Chemie" }
     ]
   }
   ```
4. Nastav, co AI smí: [obsidian/antigravity/README.md](obsidian/antigravity/README.md). Tenhle krok nevynechávej.
5. V Obsidianu v nastavení Excalidraw zapni **Auto-export SVG** a **Keep the .SVG and/or .PNG filenames in sync with the drawing file**. **Export both dark- and light-themed image** nech vypnuté a **Export image with theme** vypni, jinak by kresby z tmavého režimu nebyly v mapě čitelné. Zapni **Excalidraw preview to match Obsidian theme**, ať zůstanou čitelné i v Obsidianu. Mapa pak ukazuje celou kresbu i s tím, co do ní dokreslíš. Starší kresby otevři a něco v nich změň, jinak se neexportují.

**Máš ve vaultu starší verzi?** Udělej kroky 2 až 5 znovu a staré soubory přepiš. `config.json` se přitom přepíše, tak v něm `slozka` nastav znovu. `settings.json` nahraď celý: řádek `"ask": ["command(*)"]` v něm nesmí zůstat. Naklonovanou složku webu už nepotřebuješ. Můžou v ní být tvoje pojmy, tak z ní nic neposílej (**Push**). Nakonec v PowerShellu ve složce vaultu spusť nejdřív `python secondbrain/scripts/brain.py scan` a pak `python secondbrain/scripts/brain.py finish`. Vznikne první mapa a skript si doplní, co ze starších zápisků už je hotové.

## Když něco přidáš

1. Otevři PowerShell ve složce vaultu, napiš `agy` a v něm `/ingest`. Vezme jen to, co přibylo nebo se změnilo od posledně, i když jsi jen připsal kus do starého zápisku. Dlouhé zápisky bere po jednom. Když napíše, že něco zbývá, zavři agy, otevři ho znovu a pokračuj dalším `/ingest`.
2. V Průzkumníku otevři `secondbrain/mapa.html` (Obsidian ji neukazuje), nebo ji v prohlížeči obnov klávesou F5.
3. Nové pojmy si projdi, AI občas něco vynechá. Co skript v pojmech nenašel, je v `secondbrain/index/chybi.md`.

Změnu v kresbě, která už v mapě je, ukáže mapa sama, bez `/ingest`. AI se ale do kreseb nedívá: co je jen v kresbě, nebude v pojmech ani v odpovědích `/ask`. Když agy dlouho stojí, Google zrovna nemá volnou kapacitu, počkej. Limit šetří menší model: v agy napiš `/model` a vyber **Gemini Helium (Low)**. I s ním vzal na zkoušce jeden zápisek s 20 000 znaky (40 pojmů) asi 8 % týdenního limitu, předmět s 12 takovými tedy zabere zhruba týden. Každé spuštění `/ingest` stojí aspoň 3 % týdenního limitu, i když jde jen o krátký zápisek nebo pár připsaných řádků. Nespouštěj ho proto kvůli každé drobnosti: počkej, až bude krátkých zápisků a změn víc, a vezmi je jedním `/ingest`. Dlouhým zápiskům to nepomůže, ty bere po jednom tak jako tak. Začni těmi zápisky, ze kterých píšeš nejdřív.

| Příkaz | Co udělá |
|---|---|
| `/ingest` | z nových a změněných zápisků udělá pojmy |
| `/ask otázka` | odpoví z pojmů, nic nezapisuje |
| `/resolve` | projde s tebou rozpory mezi zápisky |

Bez AI: `python secondbrain/scripts/brain.py scan` řekne, co čeká, a `python secondbrain/scripts/brain.py finish` udělá mapu znovu, třeba když pojem opravíš sám.

## Když se něco pokazí

- **AI pojem pokazila**: v `secondbrain/zalohy/` je zip se stavem před každým `/ingest` a `/resolve` a po nich, posledních 30. Otevři ten z doby před chybou, přetáhni pojem zpátky do `secondbrain/pojmy/` a spusť `finish`. `state.json` vracej (do `secondbrain/index/`), jen když chceš, aby AI znovu prošla všechny zápisky od té doby. Stojí to limit. Je to jen krok zpět, ne záloha: když odejde disk, odejde i tohle.
- **„Mapa: neuloženo“**: důvod je napsaný hned za tím. Stará mapa zůstala.
- **Obrázek v mapě chybí nebo je starý**: `/ingest` napíše který. Otevři kresbu v Obsidianu, něco v ní změň a spusť `finish`.

Jak vypadá soubor s pojmem: [format-pojmu.md](obsidian/.agents/skills/ingest/references/format-pojmu.md). Na Linuxu piš `python3` místo `python`.
