# Formát pojmu

Jeden pojem = jeden soubor `secondbrain/pojmy/Název.md`. Název je 1. pád jednotného čísla, bez znaků `# ^ [ ] | / \ : * ? " < >`. Když má stejný název kresba z `![[…]]`, přidej předmět: `Buňka (biologie)`, a krátký název dej do `aliases`.

`````markdown
---
Předmět:
  - Biologie
Obor:
  - Biochemie
Téma:
  - Metabolismus
Sekundární Téma:
  - Energie buňky
aliases: [adenosintrifosfát, adenosine triphosphate]
status: ok
---
> [!zakon1] Definice
> hlavní přenašeč **energie** v buňce

- **Zjednodušeně** *(1. ročník)*: baterie buňky
- štěpením vzniká *ADP* a fosfát

![[atp cyklus]]

## Souvislosti
- [[Mitochondrie]] — tady většina ATP vzniká

## Zdroje
- [[Škola/Biologie/Buňka#Energie]]
`````

- `Předmět` a `Obor` opiš z `predmet` a `obor` ve výpisu scanu, nikdy z cesty ani z hlavičky. Co ve výpisu není, vynech i s klíčem.
- `Téma` a `Sekundární Téma` opiš z hlavičky zápisku. Když chybí, téma je název zápisku.
- `aliases`: zkratka a anglický název. `status`: `ok`, nebo `conflict`.
- Definice má 1–2 věty. Pod ní stručné odrážky se vším, co k pojmu říká zápisek: čísla, roky, vzorce, příklady, celé výčty. Časovou osu, tabulku i data grafu přepiš jako odrážky.
- Souvislost = pojem, který existuje nebo teď vzniká, pomlčka a přesný důvod.
- Zdroj = celá `cesta` ze scanu bez `.md`, za `#` nadpis.

## Navíc jen dvě věci

Srovnání dvou věcí ve sloupcích:

`````markdown
````col
```col-md
flexGrow=1
===
#### Mitóza
- 2 buňky
```
```col-md
flexGrow=1
===
#### Meióza
- 4 buňky
```
````
`````

Skupina odrážek v rámečku (`modra` postup, `zelena` výhody, `oranzova` nevýhody, `cervena` příklady), nikdy uvnitř sloupců:

```markdown
> [!ramecek-modra] Postup
> 1. první krok
> 2. druhý krok
```

## Konflikt

Sporný údaj nech, jak je, dej `status: conflict` a pod definici vlož:

```markdown
> [!warning] Rozpor
> **A (dosud):** 38 ATP — [[Škola/Biologie/Buňka#Energie]]
> **B (nově):** 32 ATP — [[Škola/Maturita/Dýchání#Bilance]]
> **Doporučení:** B, zdroj je z maturity
```

Přednost má maturita, pak vyšší ročník, pak novější zápisek. Do `secondbrain/index/konflikty.md` přidej řádek `- [[ATP]] — 38, nebo 32 ATP z glukózy`.
