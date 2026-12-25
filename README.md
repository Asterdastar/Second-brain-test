# Second brain

Zápisky píšeš v Obsidianu jako dosud. Napíšeš `/ingest`, AI z nich vytáhne pojmy a mapa na tvém soukromém webu se sama obnoví. Pak se jen ptáš přes `/ask`. Do tvých zápisků ani kreseb nikdo nezapisuje.

Ukázka s cizími daty: <https://asterdastar.github.io/Second-brain-test/>

## Kdo co vidí

- **Google** vidí text zápisků při `/ingest` a text pojmů a deníku při `/ask` a `/make`. Bez toho AI nefunguje.
- **Cloudflare** dá mapě adresu na internetu a nic neukládá. Web běží na tvém notebooku a bez hesla ho nikdo neotevře, data ale přes Cloudflare cestou projdou. Nechceš to? Web nezapínej a mapu otevírej ze souboru `secondbrain/mapa.html`.
- **GitHub** nemá nic tvého, je tam jen nástroj a ukázka.
- Mapa si při otevření bere z internetu písma, vzorce a model pro hledání. Tvůj text nikam neposílá.

## Instalace (jednou, Windows)

Může tě jí provést AI: po kroku 2 otevři PowerShell v rozbalené složce, napiš `agy` a v něm: `Přečti README.md a proveď mě instalací od kroku 3.`

1. **Ty:** zkopíruj celý vault jinam (jiný disk). Zápisky a kresby jinou zálohu nemají.
2. **Ty:** nainstaluj Python a Antigravity CLI. V PowerShellu spusť po jednom:
   ```powershell
   winget install 9NQ7512CXL7T -e
   ```
   ```powershell
   irm https://antigravity.google/cli/install.ps1 | iex
   ```
   Otevři nové okno PowerShellu, `python --version` a `agy --version` mají vypsat čísla. Pak na GitHubu dej **Code, Download ZIP** a rozbal ho mimo vault.
3. **Příkaz**, v rozbalené složce, s cestou ke tvému vaultu:
   ```powershell
   python obsidian/setup.py "C:/cesta/k/vaultu"
   ```
   Zkopíruje všechno na místo, nastaví, co AI smí, a vypíše předměty, které našel, a co ještě zbývá. Zkontroluj, že předměty sedí.
4. **Ty:** v Obsidianu v nastavení Excalidraw zapni **Auto-export SVG**, **Keep the .SVG and/or .PNG filenames in sync with the drawing file** a **Excalidraw preview to match Obsidian theme**. Vypni **Export both dark- and light-themed image** a **Export image with theme**. Starší kresby otevři a něco v nich změň, jinak v mapě nebudou.
5. **Ty, s nápovědou:** zapni web podle [obsidian/web/README.md](obsidian/web/README.md). Potřebuješ na to vlastní doménu. Všechno ostatní funguje i bez webu.
6. **Ty:** podle [obsidian/antigravity/README.md](obsidian/antigravity/README.md) ověř, že AI nesmí do zápisků. Nevynechávej to.

**Nová verze nástroje:** stáhni ZIP a spusť krok 3 znovu. Když máš zapnutý web, notebook pak restartuj. Pojmy, `config.json` ani klíč se nezmění.

### Pro AI, která instalací provází

- Jdi po jednom kroku a počkej, až člověk potvrdí, že sedí. Kroky označené **Ty** dělá člověk, ty mu jen řekni, kam kliknout.
- Neotvírej `.secondbrain.json` ani `secondbrain-odkaz.txt` v uživatelské složce a nikdy si neříkej o klíč, heslo, odkaz s heslem ani kód tunelu. Příkaz s kódem tunelu spouští člověk sám, mimo agy.
- Ve vaultu nic neměň ručně. Zapisuje tam jen `setup.py`. Do složek se zápisky nezapisuj nikdy.
- Soubor `settings.json` ve složce `.gemini/antigravity-cli` neupravuj ani nenahrazuj, to dělá `setup.py` nebo člověk.
- Když něco vypadá jinak než v návodu, řekni to a nehádej.

## Každý den

Ve složce vaultu otevři PowerShell, napiš `agy` a pak:

| Příkaz | Co udělá |
|---|---|
| `/ingest` | vezme všechno, co přibylo nebo se změnilo, a obnoví mapu na webu |
| `/ingest biochemie` | totéž, ale jen zápisky, které mají to slovo v cestě |
| `/ask otázka` | odpoví z pojmů a z deníku, nic nezapisuje |
| `/make co chci` | udělá materiál (souhrn, příklady, kartičky) do `secondbrain/materialy/` |
| `/resolve` | projde s tebou rozpory mezi zápisky |

- Dlouhé zápisky bere po jednom. Když napíše, že něco zbývá, zavři agy, otevři ho znovu a pokračuj dalším `/ingest`.
- Kresby AI nečte, v mapě ale jsou celé. Když jen něco dokreslíš, stačí mapu v prohlížeči obnovit.
- Po `/ingest` mapu v prohlížeči obnov (F5).
- AI občas něco vynechá. Co skript v pojmech nenašel, je v `secondbrain/index/chybi.md`.
- Materiály jsou dočasné: maž je, jak chceš. Do mapy ani do odpovědí nejdou.

## Předměty, obory a deník

- **Předmět** pozná skript ze složky: `Škola/Podzimní semestr/Předměty/Biochemie/Přednáška 3/zápisek.md` je Biochemie. Složky jako semestr, ročník a předměty přeskočí.
- **Obor** bere z hlavičky zápisku, z `Obor:`, a když chybí, z `Předmět:`. Do pojmů obojí doplní AI sama, do zápisků nic nepíše.
- **Laboratorní deník** nebo jiná složka, která nemá být v mapě, ale `/ask` z ní má umět odpovědět: přidej řádek s `"mapa": false` do `secondbrain/scripts/config.json` (ten první nech, jak ho máš, mezi řádky je čárka) a spusť znovu krok 3 instalace, ať do ní AI nesmí psát. `/ingest` pro ni nepotřebuješ.
  ```json
  {
    "zdroje": [
      { "nazev": "Škola", "slozka": "Škola" },
      { "nazev": "Deník", "slozka": "Laboratorní deník", "mapa": false }
    ]
  }
  ```

## Limit

Na zkoušce s modelem **Gemini Helium (Low)** vzal zápisek s 20 000 znaky (40 pojmů) asi 8 % týdenního limitu a každé spuštění `/ingest` aspoň 3 %, i kvůli pár řádkům. Jedno `/ask` nebo `/make` stálo 1 až 2 %. Silnější modely, třeba Neon, jsme neměřili, počítej s větší spotřebou. Proto:

- Na `/ingest` dej v agy `/model` a vyber **Gemini Helium (Low)**, silnější si nech na těžší `/ask` a `/make`.
- Drobnosti nech nasbírat a vezmi je jedním `/ingest`. Začni předmětem, ze kterého píšeš nejdřív.
- Když agy dlouho stojí, Google zrovna nemá volnou kapacitu, počkej.

## Když se něco pokazí

- **AI pojem pokazila**: v `secondbrain/zalohy/` je zip se stavem před každým `/ingest` a `/resolve` a po nich, posledních 30. Otevři ten z doby před chybou, přetáhni pojem zpátky do `secondbrain/pojmy/` a spusť `finish` (dole). `state.json` vracej (do `secondbrain/index/`), jen když chceš, aby AI znovu prošla všechny zápisky od té doby. Stojí to limit. Je to jen krok zpět, ne záloha: když odejde disk, odejde i tohle.
- **„Mapa: neuloženo“**: důvod je napsaný hned za tím. Zůstala minulá mapa a další `finish` nebo `/ingest` ji udělá znovu.
- **Web nejde otevřít**: běží, jen když je notebook zapnutý a připojený. Další postup je v [obsidian/web/README.md](obsidian/web/README.md).
- **Obrázek v mapě chybí nebo je starý**: `/ingest` napíše který. Otevři kresbu v Obsidianu, něco v ní změň a spusť `finish`.
- **Špatný předmět**: přidej ke zdroji v `config.json` `"uroven": 2`, tedy kolikátá složka pod `slozka` je předmět.

Bez AI a bez limitu, ve složce vaultu: `python secondbrain/scripts/brain.py scan` řekne, co čeká, a `python secondbrain/scripts/brain.py finish` udělá mapu znovu, třeba když pojem opravíš sám. Jak vypadá pojem: [format-pojmu.md](obsidian/.agents/skills/ingest/references/format-pojmu.md). Na Linuxu piš `python3` místo `python`.
