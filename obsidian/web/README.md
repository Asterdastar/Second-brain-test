# Mapa na internetu (jednou, asi 10 minut)

Web běží na Cloudflare: zdarma, bez platební karty a pořád online. Mapu otevře jen ten, kdo má heslo. `/ingest` ji pak posílá sám.

**Co je kde:** pojmy a kresby z mapy leží na serverech Cloudflare. Nikdo cizí je neotevře, ale firma sama by je technicky přečíst mohla. Celé zápisky tam nejdou.

1. Založ si účet na <https://dash.cloudflare.com/sign-up> a potvrď e-mail.
2. **Workers & Pages**, **Create application**, **Start with Hello World!**, **Get started**. Pojmenuj ho třeba `mapa` a dej **Deploy**. Zkopíruj si jeho adresu, končí na `.workers.dev`.
3. V PowerShellu v rozbalené složce spusť (cestu a adresu napiš svoje):
   ```powershell
   python obsidian/setup.py "C:/cesta/k/vaultu" --web https://mapa.TVOJE.workers.dev
   ```
   Klíč ti dá do schránky (`Ctrl+V`). Odkaz na mapu i s heslem uloží do `secondbrain-odkaz.txt` ve tvé uživatelské složce. Když schránku mezitím přepíšeš, spusť příkaz znovu, klíč zůstane stejný.
4. V Cloudflare **Storage & databases**, **Workers KV**, **Create instance**, jméno `mapa`, **Create**.
5. Zpátky ve svém Workeru:
   - **Bindings**, **Add binding**, **KV namespace**: jméno `MAPA`, úložiště `mapa`.
   - **Settings**, **Variables and Secrets**, **Add**: typ **Secret**, jméno `KLIC`, hodnotu vlož ze schránky. Dej **Deploy**.
   - **Edit code**: v PowerShellu v rozbalené složce napiš `notepad obsidian/web/worker.js`, zkopíruj všechno (`Ctrl+A`, `Ctrl+C`), v editoru Cloudflare všechno smaž, vlož (`Ctrl+V`) a dej **Deploy**.
6. Otevři odkaz ze souboru `secondbrain-odkaz.txt`, klidně i v mobilu. V každém prohlížeči stačí jednou, pak už jen adresa webu. Dokud nemáš žádné pojmy, napíše „Mapa tu ještě není“. To je správně, mapu pošle první `/ingest`. Když už pojmy máš, spusť ve složce vaultu `python secondbrain/scripts/brain.py finish`, má vypsat `Mapa:` a adresu webu. Změna se na webu ukáže asi do minuty.

Na cizím nebo školním počítači otevírej odkaz jen v anonymním okně. Jinak tam mapa zůstane otevřená rok.

**Klíč nikam neposílej, ani AI.** Kdo ho má, může mapu přepsat i číst. Kdo má jen odkaz, může ji jen číst. Když ti uteče, smaž soubor `.secondbrain.json` ve své uživatelské složce a udělej znovu krok 3 a v kroku 5 jen `KLIC`. Staré heslo tím přestane platit.

Vlastní server později: stačí, aby uměl totéž co [worker.js](worker.js), a jeho adresu napsat do `.secondbrain.json`.

Názvy tlačítek jsou podle dokumentace Cloudflare z 25. 12. 2026. Vyzkoušené je to jen na počítači s náhradním serverem, na Cloudflare ještě ne. Kdyby něco nesedělo, pošli screenshot.
