---
name: ingest
description: Udělá pojmy z nových a změněných zápisků. Jen když člověk napíše /ingest.
---
# /ingest

1. Spusť `python secondbrain/scripts/brain.py scan --json`. Slovo za `/ingest` přidej: `scan --jen slovo --json`. Když vypíše `chyba`, řekni to a skonči. Když nevypíše žádné zápisky, řekni to, udělej jen krok 7 bez `id` a skonči řádkem Mapa.
2. Přečti [formát](references/format-pojmu.md) a zápisky z `nova` a `zmenena`, žádné jiné. Čti po částech až do řádku `radku`. Když má zápisek `radky`, čti jen je a hlavičku, zbytek je hotový (prázdné: něco ubylo, nech to).
3. Vypiš si všechny pojmy, které zápisky opravdu vysvětlují, nadpis po nadpisu. Zmínka nestačí.
4. Zjisti, které už existují: `python secondbrain/scripts/brain.py find slovo1 slovo2 --json`, všechna slova najednou, bez koncovek, i zkratky. Otevři jen nalezené a ty z `pojmy`.
5. Zapiš pojmy do `secondbrain/pojmy/`. Co už pojem má, nepřidávej znovu. Co je v pojmu navíc, nech. U změny rozhodni podle pravidla 4 v `GEMINI.md`.
6. `presunuta`: v uvedených pojmech přepiš cestu `puvodni` na `cesta`. `smazana`: pojmy nech.
7. Spusť jeden příkaz, jen s `id` celých hotových položek: `python secondbrain/scripts/brain.py finish ID ID --json`
8. Když `finish` vypíše `chybi`, ještě nejsi hotový. Jen nadpis = chybí celá část pod ním. Látku (i rok z osy, číslo z grafu, `![[kresbu]]`) teď dopiš do pojmu i se zdrojem, i když je starší. Vynech jen pokyny.
9. Oprav i nálezy v pojmech z tohoto běhu a jednou zopakuj `finish` se stejnými `id`. Dál už jen hlas. `upozorneni` a `duvod` nikdy neopravuj.
10. Skonči pěti řádky:
   - Pojmy: počet nových a doplněných
   - Konflikty: názvy, nebo žádné
   - Chybí: kolik řádků zbylo (`index/chybi.md`)
   - Zbývá: počet z `ceka` (pokračuje další `/ingest`) a co má člověk vědět (pokyn, smazaný zápisek, `upozorneni`)
   - Mapa: je online na adrese `web`, jinak `secondbrain/mapa.html`, nebo `duvod`, proč není

Když končíš dřív, udělej krok 7 pro hotové, ostatní vrátí příští scan.
