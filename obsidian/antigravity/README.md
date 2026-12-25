# Nastavení Antigravity CLI

1. Otevři `~/.gemini/antigravity-cli/settings.json` (na Windows `C:\Users\TVOJE_JMÉNO\.gemini\antigravity-cli\settings.json`).
2. Vlož do něj obsah [settings.json](settings.json). Když už v něm máš něco svého, přidej tyto klíče. Řádek `"ask": ["command(*)"]` ze starší verze smaž i s čárkou na konci řádku nad ním, jinak příkazy nepoběží.
3. Na všech čtyřech místech napiš místo `C:/CESTA/K/VAULTU` skutečnou cestu k vaultu, s lomítky `/`.
4. Vyzkoušej to: řekni agy, ať vytvoří `Škola/test.md`. Musí to být odmítnuto. Pokud soubor vznikne, je v cestě chyba.

**Co to má dělat:** AI nesmí zapisovat do `Škola/` ani otevírat `_DATA/`. Bez ptaní zapisuje jen pojmy (`secondbrain/pojmy/`) a `konflikty.md`. Bez ptaní spouští i `brain.py`. Před změnou jinde ve vaultu a před každým jiným příkazem v terminálu se zeptá.

**Před čím to nechrání:** Příkaz v terminálu může zákaz souborů obejít. Když se na nějaký zeptá, odmítni ho. Školní zápisky si zálohuj.

**Soukromí:** V agy napiš `/config` a vypni **Enable Telemetry**. Podle dokumentace Google sbírá konverzace na vylepšování svých produktů, když je zapnuté. Text zápisků mu posíláš i potom, bez toho AI neodpoví. Volba se ukládá k účtu, ne do tohoto souboru.

Podle dokumentace na antigravity.google (Permissions, Settings, CLI reference) z 25. 12. 2026. Vyzkoušeno na agy 1.6.4 ve Windows s vymyšleným vaultem: zákazy platily a všechny tři příkazy prošly.
