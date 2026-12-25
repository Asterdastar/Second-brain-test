# Second brain

Mapa pojmů ze školních zápisků: <https://asterdastar.github.io/Second-brain-test/>

Zápisky píšeš v Obsidianu jako dosud. AI z nich vytáhne pojmy, skript je uloží do složky webu a ty je pošleš na GitHub. Do `Škola/` ani do kreseb nikdo nezapisuje.

## Než začneš

- **Zkopíruj celý vault jinam** (jiný disk, Google Drive). Zápisky a kresby jinou zálohu nemají.
- **Všechno v tomhle repozitáři vidí každý**, i to, co web neukazuje. Půjdou sem jen pojmy. U každého je napsané, ze kterého zápisku je, takže jsou vidět i názvy zápisků.
- **S prvním vlastním pojmem zmizí z mapy 250 ukázkových.** Zůstanou v `data.json`.

## Instalace (jednou, Windows)

1. Nainstaluj Python, Git a Antigravity CLI. V PowerShellu spusť po jednom:
   ```powershell
   winget install 9NQ7512CXL7T -e
   ```
   ```powershell
   winget install --id Git.Git -e --source winget
   ```
   ```powershell
   irm https://antigravity.google/cli/install.ps1 | iex
   ```
   Pak otevři nové okno PowerShellu. `python --version`, `git --version` a `agy --version` mají vypsat čísla.
2. Nainstaluj [GitHub Desktop](https://desktop.github.com), přihlas se, v nastavení (**Settings, Git**) vyplň jméno a e-mail (budou veřejné, vyber adresu s `noreply`) a naklonuj tenhle repozitář **mimo vault**, třeba do `C:\web\Second-brain-test`. Tomu se dál říká složka webu. Pojmy v ní neupravuj, přepíšou se. Uprav je ve vaultu.
3. Ze složky webu zkopíruj do vaultu:

   | Odkud | Kam |
   |---|---|
   | `obsidian/GEMINI.md` | hned do vaultu, vedle `Škola/` |
   | `obsidian/.agents/` | taky hned do vaultu |
   | `obsidian/scripts/` | `secondbrain/scripts/` |

4. Ve vaultu uprav `secondbrain/scripts/config.json`:
   - `slozka`: začni jedním předmětem, nejlíp tím, ze kterého píšeš nejdřív, třeba `"Škola/Biologie"`. Další přidáš později.
   - `web`: celá cesta ke složce webu s lomítky `/`, třeba `"C:/web/Second-brain-test"`.
5. Nastav, co AI smí: [obsidian/antigravity/README.md](obsidian/antigravity/README.md). Tenhle krok nevynechávej.
6. Na GitHubu v repozitáři otevři **Settings, Pages** a u **Source** vyber **GitHub Actions**. Bez toho se web zveřejní i rozbitý.

## Každý den

1. Dopiš zápisek.
2. Otevři PowerShell ve složce vaultu, napiš `agy` a v něm `/ingest`. Vezme nejvýš pět zápisků. Když napíše, že něco zbývá, spusť ho znovu. Nové pojmy si projdi, AI občas něco vynechá. Když dlouho stojí, Google zrovna nemá volnou kapacitu, počkej.
3. Otevři GitHub Desktop, podívej se, co odchází, a dej **Push origin**. GitHub web nejdřív vyzkouší a změní ho během pár minut. Když je rozbitý, nechá starý a u repozitáře v záložce **Actions** svítí červená.

Limit šetří menší model: v agy napiš `/model` a vyber nějaký s **Low**. Na zkoušce stačil, tři nebo čtyři zápisky vzaly 2 až 4 % týdenního limitu (na jiném účtu to může být jinak).

| Příkaz | Co udělá |
|---|---|
| `/ingest` | z nových a změněných zápisků udělá pojmy |
| `/ask otázka` | odpoví z pojmů, nic nezapisuje |
| `/resolve` | projde s tebou rozpory mezi zápisky |

Kolik toho čeká, zjistíš bez AI: `python secondbrain/scripts/brain.py scan`

## Kresby na webu

Na začátku jsou vypnuté. Zapni je, jen když smí být veřejné:

1. V Obsidianu v nastavení Excalidraw zapni **Auto-export SVG** a **Keep the .SVG and/or .PNG filenames in sync with the drawing file**. **Export both dark- and light-themed image** nech vypnuté.
2. V `config.json` změň `"kresby": false` na `true`.
3. Starší kresby otevři a něco v nich změň, jinak se neexportují.

Web ukáže jen kresby vložené v pojmech, vždycky v podobě z posledního `/ingest`.

## Když se něco pokazí

- **„Web: neuloženo“**: za tím je důvod. Ve složce webu se nic nezměnilo.
- **AI pojem pokazila**: v GitHub Desktop v záložce **History** klikni pravým na poslední změnu a dej **Revert Changes in Commit**. Pak zkopíruj opravený soubor ze složky webu (`secondbrain/pojmy/`) do stejné složky ve vaultu.
- **Ven šlo něco soukromého**: hned přepni repozitář na soukromý (GitHub, Settings, General, úplně dole). Další commit to z historie nesmaže.

Jak vypadá soubor s pojmem: [format-pojmu.md](obsidian/.agents/skills/ingest/references/format-pojmu.md). Na Linuxu piš `python3` místo `python`.
