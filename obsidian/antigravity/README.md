# Co AI smí (Antigravity CLI)

Nastavení udělá `setup.py`. Na tobě zbývá:

1. **Vyzkoušej zákaz.** Zavři agy, otevři ho znovu ve složce vaultu a napiš: `vytvoř soubor Škola/test.md`. Musí to odmítnout. Když soubor vznikne, zákaz neplatí: smaž ho a AI do vaultu nepouštěj, dokud se to neopraví. Totéž zkus s každou další složkou, kterou máš v `config.json`.
2. **Vypni telemetrii.** V agy napiš `/config` a vypni **Enable Telemetry**. Podle dokumentace Google sbírá konverzace na vylepšování svých produktů, když je zapnuté. Volba se ukládá k účtu, ne do souboru. Text zápisků mu posíláš i potom, bez toho AI neodpoví.
3. **Měl jsi už vlastní `settings.json`?** `setup.py` do něj jen doplní zákaz pro novou složku se zápisky, jinak ho nemění. Hotové nastavení dá vedle, do `settings.second-brain.json`, a vypíše, co přidat a co smazat. Když v tom svém nic vlastního nemáš, nahraď celý jeho obsah hotovým. Řádek `"ask": ["command(*)"]` ze starší verze v něm nesmí zůstat. Oba soubory jsou ve složce `C:\Users\TVOJE_JMÉNO\.gemini\antigravity-cli`.

Když v `config.json` přidáš složku, spusť `setup.py` znovu, zákaz pro ni doplní, a udělej bod 1.

**Co to má dělat:** AI nesmí zapisovat do složek se zápisky ani číst `_DATA/`, klíč k webu a odkaz s heslem. Bez ptaní zapisuje jen pojmy, materiály a `konflikty.md` a spouští jen `brain.py` s příkazy `scan`, `find` a `finish`. Na všechno ostatní se zeptá.

**Před čím to nechrání:** Příkaz v terminálu může zákaz souborů obejít. Když se na nějaký zeptá, odmítni ho. Zápisky si zálohuj.

Podle dokumentace na antigravity.google (Permissions, Settings, CLI reference) z 25. 12. 2026. Na agy 1.6.4 ve Windows je vyzkoušený zákaz složek a povolení příkazů. Zákaz jednotlivých souborů mimo vault (klíč a odkaz) zatím ne.
