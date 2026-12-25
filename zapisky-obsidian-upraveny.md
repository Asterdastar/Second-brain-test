---
name: zapisky-obsidian
description: Vytváří detailní studijní zápisky do Obsidianu (markdown s callouty, sloupci (bloky col / col-md), barevnými rámečky, tabulkami sheet, časovou osou chronos, LaTeX, zástupci obrázků) z prezentací, PDF a textových materiálů. Použij vždy, když uživatel pošle materiál (prezentaci, slidy, skripta, poznámky) a chce z něj zápis, zápisky, výpisky nebo poznámky do Obsidianu, i když to neřekne výslovně. Zachovává všechny textové informace, definice slovo od slova, používá vyvážený počet nadpisů (max 6 úrovní), na místa obrázků vkládá jen zástupce `[[název]]` + `#vložit …` a kopíruje styl uživatelových vzorových zápisků.
---

# SKILL: Tvorba zápisků z prezentací a materiálů pro Obsidian

## 0. Účel a spuštění

- Skill se použije vždy, když uživatel pošle materiál (prezentaci, PDF, text, poznámky) a řekne, že chce **zápis / zápisky**.
- Výstup je **markdown zápis pro Obsidian** (pluginy pro sloupce, callouty, tabulky `sheet`, časovou osu `chronos` a CSS snippet barevných rámečků (callouty `ramecek-barva`)).
- **Zápis musí obsahovat všechny informace z materiálu (sekce 2). To má přednost před vším ostatním.**
- Zápis musí přesně kopírovat styl uživatelových vzorových zápisků a být **vizuálně pestrý** (různé úrovně nadpisů, sloupce, rámečky, kurzíva a účelně používané callouty), **vyváženě členěný pomocí nadpisů** (sekce 4.6) a obsahovat zástupce pouze pro důležité, tematicky relevantní obrázky (sekce 8).
- Jazyk zápisu: **čeština**, správná diakritika a pravopis (píšeme „lze", nikdy „Ize").
- Úroveň obsahu: seminarista 4. ročníku střední školy. Žádná omáčka o důležitosti tématu, žádné úvody typu „v dnešní době…".
- Komunikace s uživatelem: přímá, věcná, bez balastu, **bez řečnických otázek**.

---

## 1. Postup práce (vždy v tomto pořadí)

1. **Projdi materiál slide po slidu** (nebo stránku po stránce). Nic nepřeskakuj. **Cílem je, aby v zápisu byly všechny informace z materiálu (sekce 2).**
2. U každého slidu zachyť:
   - veškerý text,
   - **text uvnitř obrázků, schémat, grafů, tabulek a diagramů** (počítá se jako text),
   - číselné hodnoty, jednotky, teploty, délky, názvy, zkratky,
   - příklady, analogie, poznámky pod čarou, popisky.
3. **U každého slidu zvlášť zkontroluj, zda obsahuje obrázek, schéma, graf, fotografii, diagram nebo screenshot.** Každý nalezený vizuál vyhodnoť podle jeho učební důležitosti a u každého důležitého, tematicky relevantního vizuálu vlož přímo do zápisu jeho zástupce přesně ve formátu `[[název]]` + `#vložit specifikum, slide xx` (sekce 8). Není dostatečné obrázek pouze popsat nebo text z něj přepsat: zástupce musí být ve výsledném Markdownu. Nepřeskakuj tuto kontrolu ani tehdy, když z prezentace vytažený text neobsahuje obrázky; zkontroluj zdrojové slidy nebo jejich náhledy. Dekorativní a nerelevantní vizuály vynech.
4. **Zpracuj i doplňkové slidy za koncem prezentace** (Supplementary / Additional / Appendix / Backup materials).
5. U každého slidu rozhodni o **formě**: nadpis, odrážky, callout, rámeček, sloupce, tabulka, vzorec (sekce 6–12). Každé samostatné téma dostane **vlastní nadpis** (sekce 4.6).
6. Před odesláním proveď **audit úplnosti (sekce 2.6)** a kontrolu (sekce 14).

---

## 2. Úplnost obsahu (absolutní priorita)

**Nejdůležitější požadavek celého skillu: v zápisu musí být VŠECHNY informace z poslaného materiálu.** Úplnost má přednost před stručností, estetikou, délkou odpovědi i všemi stylovými pravidly níže (callouty, sloupce, rámečky, obrázky). Chybějící informace je horší chyba než jakákoli stylová chyba.

### 2.1 Co musí v zápisu být

- **Každá věta, odrážka, údaj a pojem** z každého slidu (včetně úvodních, závěrečných, souhrnných a doplňkových slidů).
- **Text uvnitř obrázků, schémat, grafů, tabulek, diagramů a screenshotů** (popisky os, legendy, názvy, hodnoty, popisky šipek).
- **Všechna čísla, jednotky, rozmezí, procenta, roky, teploty, délky, názvy, zkratky, vzorce a příklady.**
- **Všechny seznamy celé** (např. všech 36 typů PCR, všechny příznaky, všechny položky tabulky). Nikdy „např. …, a další".
- **Všechny příklady, analogie, mnemotechniky, úlohy a jejich zadání** (příklady k procvičení přepiš celé, včetně všech podotázek A, B, C…).
- **Poznámky pod čarou, zdroje, citace, názvy článků a autorů, odkazy, poznámky řečníka**, pokud jsou v materiálu.
- **Anglické a latinské originály** termínů a zkratky tak, jak jsou ve slidu.
- **Tabulky** přepiš celé, všechny řádky a sloupce.
- **Doplňkové slidy** za koncem prezentace (Supplementary / Additional / Appendix / Backup).
- Otázky, retorické otázky a úlohy ve slidech zachovej jako otázky.

### 2.2 Co se smí měnit

- Mění se **pouze forma**: heslovitý styl, členění do odrážek, calloutů, rámečků, sloupců, tabulek. **Obsah se nemění ani nezkracuje.**
- Informaci smíš přesunout do calloutu, rámečku nebo sloupce, ale **musí tam být právě jednou** a **celá**.
- Smíš odstranit pouze **čistě formální opakování** (číslo slidu, logo, copyright, zápatí, opakovaný nadpis slidu, automatické číslování stránek) a dekorativní obrázky.
- Pokud nevíš, zda je informace důležitá, **zařaď ji**.

### 2.3 Definice

- **Definice se přepisují slovo od slova, beze změn** (definice, znění zákonů, teorií, principů). Neparafrázuj, nezkracuj, nepřeskládávej slovosled.

### 2.4 Zákaz ztrát při úpravách

- Při zkracování calloutů, rozdělování do sloupců, tvorbě tabulek nebo rámečků **nikdy nemaž obsah**. Co se nevejde do calloutu (max. 5 řádků), přesuň do odrážek pod něj.
- Když je materiál dlouhý, **nezkracuj zápis kvůli délce**. Rozděl ho na části (sekce 13).
- Při opravách zápisu na žádost uživatele **nikdy nevypouštěj** dříve zapsaný obsah.

### 2.5 Ostatní pravidla obsahu

- Nevymýšlej informace, zadání ani čísla, které v materiálu nejsou. Příklad nebo výpočet můžeš doplnit jen tehdy, když vychází z údajů a pravidel v materiálu, lze jej jednoznačně odvodit a je potřebný pro pochopení; označ jej jako „(doplněno)“. Přednost mají příklady přímo z prezentace.
- Zvýrazňovací značky ze slidů (`!!!`, `!`, `???` na konci řádků) nepřepisuj doslova. Nahraď je tučným písmem nebo podtržením klíčových slov. **Nikdy je nedávej do nadpisů ani do titulků calloutů.**
- Pokud se čísla v materiálu liší (např. 26 vs. 27 exonů), uveď obě a upozorni na to v calloutu `pozor`.
- Zjevné překlepy ve zdroji nech beze změny u definic a citací, jinak oprav pravopis.

### 2.6 Povinný audit úplnosti (proveď před odesláním)

1. Pro **každý slid** (1 až poslední) projdi jeho text znovu a ověř, že **každá jeho informace** je v zápisu. U slidů bez textové vrstvy (obrázky, skeny) text přečti z obrázku. Současně si pro každý slid poznamenej, zda obsahuje vizuál a zda každý jeho důležitý, tematicky relevantní vizuál má zástupce přímo v zápisu.
2. Zjisti, zda nějaký slid nebyl **přeskočen** (zápis má pokrýt čísla slidů průběžně bez mezer).
3. Porovnej **počty položek** ve výčtech a tabulkách se zdrojem (36 položek ve zdroji = 36 v zápisu).
4. Zkontroluj **všechna čísla a jednotky** oproti zdroji.
5. Pokud cokoli chybí, **doplň to**, než zápis odešleš.
6. Před odesláním ověř v celém výsledném Markdownu výskyt `#vložit`. Pokud zdroj obsahuje alespoň jeden důležitý, tematicky relevantní vizuál, výsledek bez zástupce `#vložit` je neúplný: vrať se ke slidům, zástupce doplň a kontrolu zopakuj. Nulový počet je přípustný pouze tehdy, když kontrola zdroje potvrdí, že neobsahuje žádný takový vizuál.
7. Na konci odpovědi uveď **jednu větu** o pokrytí a **počtu zástupců obrázků** (např. „Pokryty slidy 1–106, žádný nevynechán, vloženo 31 zástupců obrázků.").

---

## 3. Styl psaní

- **Heslovitý styl** do odrážek, text začíná malým písmenem.
- **Střídej** kratší souvislé věty (1–2 věty), odrážky s krátkými informacemi, callouty a rámečky. Žádné dlouhé bloky textu.
- **Žádné vycpávky.** Nepřidávej přídavná jména typu „revoluční", „masivní", „absolutně", pokud nejsou v materiálu.
- Nejasné pojmy vysvětli stručně **v závorce** (kurzívou) nebo v calloutu `slovnik`.
- Důsledek / odvození zapisuj šipkou `=>` v běžném textu (nepoužívej k tomu LaTeX).
- Typické prvky vzorů: *Pros:* / *Cons:*, **zvětšení:**, páry **Pojem:** vysvětlení.
- **Nikdy nevkládej** značky zdrojů ani citací typu `[cite: 11]`, `[cite: 7]`, `[source]`, `[1]`. Odstraň je z každého řádku, i když je do odpovědi doplňuje nástroj pro čtení souborů. Zápis obsahuje čistý text.
- **Každá odrážka a každý řádek je na vlastním řádku.** Nikdy nespojuj více odrážek (`- a - b - c`) do jednoho řádku.

---

## 4. Struktura zápisu

### 4.1 Frontmatter (vždy na začátku)

```
---
Předmět:
  - Biologie
Téma:
  - Název hlavního tématu
Sekundární Téma:
  - Podtéma 1
  - Podtéma 2
  - Podtéma 3
---
```

- `Předmět` = školní předmět, `Téma` = hlavní téma, `Sekundární Téma` = 3–6 klíčových podtémat.

### 4.2 Nadpisy: krátké a čisté

- Nadpis je **krátký (max. cca 6 slov)** a obsahuje **jedno téma**. Název odpovídá materiálu, ale zkrať ho.
- **Nikdy nespojuj více nadpisů do jednoho** (např. „Určení genotypu jedince z genealogické logiky – AD dědičnost" => nadpis „Genotyp – AD dědičnost").
- Žádné vysvětlení v závorkách, žádné podtituly za pomlčkou nebo dvojtečkou, žádné `!!!`, `?`. Doplňující část nadpisu přesuň do první odrážky nebo calloutu.

### 4.3 Nadpisy: úrovně a barevná pestrost

- Maximálně **6 úrovní** (`#` až `######`). Používej je **vyváženě** (sekce 4.6).
- Úroveň nadpisu **nemusí striktně následovat strukturu** (H1 => H2 => H3). Zápis se má vizuálně střídat, protože každá úroveň má v Obsidianu jinou barvu.
- Pravidla:
  1. Podnadpis je vždy **hlubší** (vyšší číslo) než jeho nadřazený nadpis.
  2. **Úrovně smíš přeskakovat.** Pokud pod `#` není další vnoření, použij klidně `###` nebo `#####`.
  3. Nadpisy na stejné logické úrovni můžeš **střídat** mezi různými čísly pro barevnou pestrost.
  4. Nepoužívej pořád jen `#` a `##`. Využívej celou škálu `#`–`######`.
- Příklad hierarchie: `#` (hlavní kapitola) => `###` => `###` => `#####` => `###` => `#`.

```
# Mikroskopie
### Světelný mikroskop
### Elektronový mikroskop
##### Zvětšení
### Druhy preparátů
```

### 4.4 Oddělovače (doplněk k nadpisům, ne jejich náhrada)

- `---` = vodorovná čára mezi velkými celky.
- `<div class="chapter-divider">Název</div>` = **větší tematický předěl** uvnitř kapitoly (bez nové úrovně nadpisu). **Nahrazuje nadpis jen tam, kde by nový nadpis byl zbytečný**: mezi skupinami odrážek uvnitř jednoho tématu nebo při menším přechodu k jinému podtématu. Samostatné téma má vždy **nadpis** (sekce 4.6), ne jen oddělovač.
- `<div class="text-divider">Název</div>` = menší tematický předěl uvnitř podkapitoly.
- Oddělovač je krátký (1–4 slova).

### 4.5 Časová osa (historie, vývoj)

```chronos
- [1665] Robert Hooke (ang) <br> - objevil buňku
- [1674] Antonie van Leeuwenhoek (hol) <br> - zdokonalil mikroskop
```

- Formát řádku: `- [rok] Jméno (zkratka země) <br> - stručný popis`.

### 4.6 Vyvážený počet nadpisů

Zápis má být **přehledně členěný nadpisy**, ale ne přetížený. Cílem je rovnováha:

- **Každé samostatné téma, pojem, typ, metoda, fáze, osoba nebo slid s vlastním nadpisem v materiálu dostane vlastní nadpis.** Tučný řádek ani oddělovač ho nenahradí.
- **Orientačně 1 nadpis na 3–8 odrážek nebo na 1 slid.** Pokud je v zápisu delší úsek (cca 10 a více řádků) bez nadpisu, doplň nadpis nebo rozděl téma.
- **Každá kapitola (`#`) má pod sebou aspoň 2–3 podnadpisy**, pokud o ní materiál říká víc než jednu věc.
- **Nedělej to opačně:** nadpis pro každou jednu odrážku nebo pro 1–2 řádky je příliš. Související drobné informace (např. 2–3 odrážky o jednom pojmu) patří pod jeden nadpis nebo pod tučný vedoucí řádek (sekce 6).
- **Vyvaž hloubku:** nejsou jen `#` a `##` (jednotvárné), ani jedna dlouhá větev `######` (nepřehledné). Střídej úrovně podle pravidel 4.3.
- **Vyvaž délku částí:** pod sousedními nadpisy má být zhruba srovnatelné množství obsahu. Příliš dlouhý oddíl rozděl, příliš krátké sousedící oddíly (1 odrážka) sluč.
- Nadpisy zůstávají krátké a bez podtitulků (sekce 4.2).

---

### 4.7 Závěrečná kapitola

- Na úplný konec zápisu vlož `<div class="chapter-divider">Příklady a výpočty</div>` a za něj závěrečnou část s příklady, úlohami a výpočty, které jsou v prezentaci.
- Přednostně přepiš příklady na počítání z prezentace včetně zadání, všech hodnot a jednotek. Pokud podklady obsahují postup nebo výsledek, zachovej jej; pokud je řešení z podkladů jednoznačně odvoditelné, ukaž stručné kroky a vysvětli, proč se provádějí.
- Nevymýšlej zadání, čísla, výsledky ani postupy, které nelze doložit prezentací. Pokud prezentace žádné početní příklady neobsahuje, použij v závěru její konkrétní aplikační příklady nebo ukázky a vysvětli je jen v rozsahu podloženém materiálem.
- Každý příklad uveď pouze jednou: v hlavní části ponech podle potřeby krátký odkaz na závěrečnou sekci, celý příklad a jeho výpočet soustřeď za oddělovač.
- Zachovej původní znění zadání a definic; vlastní vysvětlení řešení jasně odděl od textu převzatého z prezentace.

## 5. Vizuální úprava textu

- `***text***` = tučná kurzíva (výjimečně).
- `**text**` = tučně (klíčové pojmy, názvy, začátky odrážek **Pojem:**).
- `<u>text</u>` = podtržení (výčty, důležité části vět, položky ve výčtech).
- `*text*` = **kurzíva. Používej hodně:** cizí a latinské názvy, druhová jména, anglické originály, synonyma, vysvětlující závorky, příklady v textu, vedlejší upřesnění, názvy zkratek, citace.
- Nepoužívej emoji.

---

## 6. Odrážky a „vedoucí“ tučný text

Když se několik odrážek vztahuje k jednomu pojmu, nadpisku nebo příkladu, zapiš ho jedním ze dvou způsobů.

**Způsob A: tučný vedoucí řádek bez odrážky, pod ním odrážky**

```
**Příklad 1**
- první informace
- druhá informace

**Příklad 2**
- první informace
- druhá informace
```

**Způsob B: odrážka s tučným pojmem a podinformace o stupeň hlouběji (odsazené tabulátorem)**

```
- **Příklad 1**
	- první informace
	- druhá informace
- **Příklad 2**
	- první informace
	- druhá informace
```

Pravidla:

- Vedoucí tučný řádek (způsob A) napiš **na začátek řádku, bez odrážky**, a **hned pod něj dej odrážky** (nikdy neprázdné řádky mezi nimi).
- Mezi skupinami nech jeden prázdný řádek.
- Obě varianty **střídej**, aby zápis nebyl jednotvárný.
- Pod vedoucí řádek nikdy nedávej holý text bez odrážek na více řádcích (v Obsidianu by se spojil do jednoho odstavce).

---

## 7. Sloupce

Sloupce se zapisují **bloky kódu** (plugin Columns). Vnější blok ` ````col ` (**čtyři** zpětné apostrofy) obsahuje **jeden vnitřní blok ` ```col-md ` pro každý sloupec**. Každý vnitřní blok má přesně tuto stavbu:

1. řádek `flexGrow=N` (číslo určuje poměr šířky sloupce),
2. řádek `===`,
3. obsah sloupce (markdown).

**Dva sloupce stejně široké:**

`````markdown
````col
```col-md
flexGrow=1
===
#### Pojem A
- první informace
- druhá informace
```
```col-md
flexGrow=1
===
#### Pojem B
- první informace
- druhá informace
```
````
`````

**Tři sloupce vedle sebe** (tři paralelní pojmy, typy, fáze, skupiny):

`````markdown
````col
```col-md
flexGrow=1
===
#### Jednobuněčné
- tělo je tvořeno jednou buňkou
```
```col-md
flexGrow=1
===
#### Vícebuněčné
- hranice mezi jedno- a mnohobuněčností
```
```col-md
flexGrow=1
===
#### Mnohobuněčné
- tělo je tvořeno více buňkami
```
````
`````

**Text vlevo, obrázek vpravo** (různé šířky přes `flexGrow`):

`````markdown
````col
```col-md
flexGrow=3
===
- první odrážka
- druhá odrážka
```
```col-md
flexGrow=2
===
[[Název obrázku]]
#vložit specifikum obrázku, slide 12
```
````
`````

**Nestejně široké sloupce** (text vlevo, doplněk vpravo, různé šířky přes `flexGrow`):

`````markdown
````col
```col-md
flexGrow=3
===
- první odrážka
- druhá odrážka
```
```col-md
flexGrow=2
===
> [!slovnik2] Cytologie
> z řeckého *kytos* (buňka) a *logos* (nauka)
```
````
`````

**Callouty vedle sebe** (2 nebo 3 související callouty, každý ve vlastním sloupci):

`````markdown
````col
```col-md
flexGrow=1
===
> [!slovnik2] Cytologie
> z řeckého *kytos* (buňka) a *logos* (nauka)
```
```col-md
flexGrow=1
===
> [!pozor1] Pozor na záměnu
> první řádek obsahu
> druhý řádek obsahu
```
````
`````

Pravidla pro sloupce:

- **Přesně dodržuj stavbu:** vnější ` ````col ` (4 apostrofy), uvnitř ` ```col-md ` (3 apostrofy), řádek `flexGrow=N`, řádek `===`, obsah, uzavírací ` ``` ` (3 apostrofy) každého sloupce a nakonec uzavírací ` ```` ` (4 apostrofy) bloku `col`. Vnější blok `col` **musí mít o jeden apostrof víc než vnitřní `col-md`**, jinak se sloupce rozbijí. Počet bloků `col-md` = počet sloupců.
- Za celým blokem `col` je prázdný řádek.
- **Číslo `flexGrow` je poměr šířky:** stejně široké = `flexGrow=1` u všech. Typické poměry: 3:2, 7:3, 6:4, 2:3, 1:3, 1:1, 1:1:1.
- **Obsah sloupce:** nadpisy (obvykle `####`), odrážky, vedoucí tučné řádky, kurzíva, zástupci obrázků a **callouty** (každý řádek calloutu začíná `> `, pravidla z 9.4 a 9.5 platí).
- **Callouty do sloupců po dvou nebo třech:** dej vedle sebe jen související callouty (např. dvě definice, překlad a upozornění k jednomu pojmu). Skupina 2–3 calloutů vedle sebe se při posuzování přehlednosti počítá jako jedna tematická skupina.
- **Používej sloupce často**, zejména:
  - nadpis má několik podnadpisů s krátkými popisky (2–3 sloupce),
  - **tři paralelní koncepty vedle sebe (3 sloupce)**,
  - text doplňuje obrázek (text + zástupce obrázku),
  - text doplňuje definice nebo příklad (text + callout),
  - porovnáváš pojmy (typy, druhy, metody, Pros / Cons).
- Nevnořuj sloupce do sloupců. Do sloupců **nedávej** tabulky `sheet`, časovou osu `chronos` ani barevné rámečky `ramecek-barva` (sekce 10).
- Číslované seznamy kroků patří do jednoho sloupce. Velmi dlouhé seznamy (např. 36 položek) smíš rozdělit do 2–3 stejných sloupců po stejném počtu položek.
- **Vnější blok `col` má vždy 4 apostrofy, `col-md` 3.** Zápis se 3 apostrofy u `col` (```` ```col ````) je chybný a Obsidian ho rozbije.
- **Nikdy nepoužívej zápis sloupců přes odrážky (`- !!!col`).** Sloupce se dělají výhradně bloky `col` / `col-md`.

---

## 8. Obrázky (jen důležité a relevantní)

- Zástupce vlož **povinně pro každý důležitý a tematicky relevantní obrázek**: např. schéma procesu či struktury, graf s daty, mapu/diagram potřebný k výkladu, mikroskopický snímek probíraného jevu nebo fotografii, která pomáhá rozpoznat či pochopit probíraný pojem. Relevantní vizuál bez zástupce je chyba, i když je jeho obsah vysvětlen textem.
- Vynech dekorativní, obecné, okrajové nebo opakující se obrázky (loga, ikony, pozadí, ilustrační stock fotografie bez konkrétního vztahu k obsahu). Při pochybnostech rozhodni podle jejich skutečné učební hodnoty; nepřidávej zástupce jen kvůli tomu, že na slidu obrázek je.
- Samotný přepis textu z obrázku ani jeho slovní popis zástupce nenahrazuje. Text, popisky, hodnoty a vztahy nesoucí informaci přepiš do zápisu a zároveň přidej zástupce, pokud je daný obrázek důležitý a relevantní.
- Zástupce zapisuj přesně ve dvou řádcích:

```
[[krátký český název obrázku]]
#vložit specifikum obrázku, slide xx
```

- Bez vykřičníku, šířky, kurzívy ani popisku pod zástupcem. Uveď číslo slidu a zástupce umísti hned k textu, ke kterému patří; nikdy jej nevkládej do barevného rámečku.
- Na jednom slidu přidej zástupce ke každému samostatnému důležitému obrázku, který splňuje výše uvedená kritéria; obvykle postačí jeden, výjimečně nejvýše tři. Pokud je na slidu více důležitých vizuálů, žádný nevynechej jen kvůli doporučenému počtu.
- Zástupce umísti hned k souvisejícímu textu nebo tématu. Před odesláním vyhledej v hotovém Markdownu `#vložit` a porovnej počet zástupců s evidencí důležitých vizuálů po jednotlivých slidech. Pokud prezentace obsahuje důležitý vizuál a zápis neobsahuje ani jeden `#vložit`, zápis neodesílej, dokud zástupce nedoplníš.
- Na konci zápisu uveď počet skutečně vložených zástupců (sekce 2.6). Nula je správně pouze po kontrole celé prezentace, pokud neobsahuje žádný obrázek s podstatnou učební hodnotou.

## 9. Callouty (častěji a účelně)

Syntaxe: **první řádek = titulek**, další řádky = obsah, každý řádek začíná `> `:

```
> [!zakon2] Název calloutu
> první řádek obsahu
> druhý řádek obsahu
```

### 9.1 Typy a k čemu slouží

| Typ | Použití |
|---|---|
| `slovnik1/2/3` | vysvětlení konstanty, překladu, znění slovíčka v originále, zkratky |
| `vysvetlivka1/2/3` | vysvětlení konceptu, odvození konstanty, princip fungování |
| `zakon1/2/3` | definice, zákony, teorie, principy (**znění přesně slovo od slova**) |
| `poznamka1/2/3` | doplňující informace, lze použít místo vysvětlivky |
| `funfact1/2/3` | zajímavost (název je samovysvětlující) |
| `priklad1/2/3` | příklad pro lepší porozumění |
| `dodatek1/2/3` | dodatečná informace, která není poznámka a není natolik důležitá, aby byla přímo v zápisu |
| `pozor1/2` | časté problémy, záměny, chyby, „plete se to s…" (jen varianty 1 a 2) |

### 9.2 Používej callouty častěji, ale účelně

- Callouty používej **průběžněji než dříve** všude, kde pomáhají odlišit nebo zapamatovat důležitou informaci: definice a zákony (`zakon`), pojmy a překlady (`slovnik`), vysvětlení principu (`vysvetlivka`), příklady (`priklad`), upozornění na záměnu či chybu (`pozor`), poznámky a zajímavosti.
- Neboj se několika calloutů v jedné kapitole; počet přizpůsob obsahu. Neplatí pevný limit na kapitolu, ale každé použití musí mít jasný účel a související obsah. Běžnou odrážku nepřeváděj na callout, pokud by se tím nic nezvýraznilo.
- Střídej vhodné typy a varianty; neopakuj stále stejný typ bez důvodu.
- Každou informaci uveď jen jednou, ne současně v odrážce a calloutu.

### 9.3 Varianty

- Číslo za názvem typu (1, 2, 3) je **čistě vizuální zpestření**. Vybírej ho **libovolně a střídavě** (nepoužívej pořád jedničku). `pozor` jen 1 nebo 2.

### 9.4 Správná podoba (titulek + obsah)

- Každý callout má **krátký titulek (max. cca 6 slov)** a **pod ním obsah na řádcích začínajících `> `**.
- Titulek **nikdy neobsahuje celý text**. Samotný titulek bez obsahu nepoužívej.
- Obsah, který patří do calloutu (např. všechny položky A až F), **nikdy nenechávej mimo callout**. Celý výčet je uvnitř, každá položka na vlastním řádku `> `.
- Za callout vždy prázdný řádek.

### 9.5 Délka calloutu

- **Maximálně 5 řádků** obsahu, každý nejvýše 1–2 věty.
- Delší obsah **nikdy nezkracuj ani nevypouštěj**. Přesuň ho do odrážek **hned pod callout** (nebo rozděl do dvou calloutů).
- Definice ve `zakon` calloutu zůstává slovo od slova. Pokud je delší, vlož do calloutu první část a zbytek přesně přepiš jako odrážky pod ním.

---

## 10. Barevné rámečky (`ramecek-barva`)

Rámeček ohraničí **skupinu odrážek, číslovaný seznam nebo odstavce** barevným zaobleným okrajem se šrafovaným pozadím. **Nadpis** se zobrazí vpravo uvnitř boxu, tučně a stejnou barvou. Technicky je to **callout** s typem `ramecek-<barva>` (proto se markdown uvnitř vždy vykreslí správně: odrážky, číslování i odstavce). Vyžaduje CSS snippet `ramecky.css` (součást tohoto skillu ve složce `assets/`).

### 10.1 Syntaxe (přesně dodržuj)

```
> [!ramecek-cervena] Příklad
> - první odrážka
> - druhá odrážka
```

Všechny druhy obsahu uvnitř (každý řádek začíná `> `):

```
> [!ramecek-modra] Postup
> 1. první krok
> 2. druhý krok
>
> druhý odstavec textu pod seznamem
> - odrážka
>     - vnořená odrážka (odsazení 4 mezerami za `> `)
```

Pravidla:

1. Typ je vždy `ramecek-` + barva (viz 10.2). Žádné číslice za názvem.
2. **Titulek (nadpis boxu) je povinný**: **1–2 slova**, max cca 20 znaků.
3. **Každý řádek obsahu začíná `> `.** Prázdný řádek mezi odstavci se zapíše jako samotné `>`.
4. Odrážky `- `, číslování `1. ` a odstavce zachovej přesně tak, jak jsou v materiálu.
5. Za rámeček vždy prázdný řádek. Mezi dvěma rámečky za sebou prázdný řádek.
6. Na rámečky se **nevztahuje limit 5 řádků** callouty z 9.5 (rámeček je určen pro celé skupiny odrážek). Doporučeno max. cca 10 řádků na box.
7. Rámeček nepočítej mezi callouty z 9.1 (jiné určení, jiný vzhled).
8. **Nikdy nepoužívej HTML `<div class="ramecek">`.** V Obsidianu se markdown do `<div>` nevnoří a box zůstane prázdný (vidět je jen nadpis). Používej výhradně callout `[!ramecek-barva]`.
9. **Obsah rámečku musí být uvnitř calloutu**: každý řádek (odrážka, číslovaný bod, odstavec) začíná `> `. Rámeček jen s titulkem a bez obsahu je chyba.

### 10.2 Barvy a jejich význam (konzistentně v celém zápisu)

| Typ | Výchozí význam |
|---|---|
| `ramecek-cervena` | příklady, ukázky |
| `ramecek-zelena` | výhody, pros, vlastnosti, pozitivní |
| `ramecek-oranzova` | nevýhody, cons, omezení, rizika |
| `ramecek-modra` | základní informace, postup, kroky |
| `ramecek-fialova` | typy, druhy, rozdělení |
| `ramecek-tyrkysova` | funkce, význam, využití, aplikace |
| `ramecek-zluta` | upozornění, zajímavosti, často zaměňované pojmy |
| `ramecek-ruzova` | srovnání, porovnání jevů |
| `ramecek-seda` | ostatní, neutrální doplňky |

Pokud jsou skupiny odrážek ve slidech **už barevně odlišené**, zachovej stejné rozdělení do rámečků a zvol nejbližší barvu.

### 10.3 Kdy použít

Použij, když platí aspoň jedno:

1. 2 a více odrážek patří pod společný štítek (Příklad, Výhody, Postup, Charakteristika).
2. Slid obsahuje několik paralelních skupin odrážek pod sebou (Pros / Cons, Dominantní / Recesivní znaky).
3. Slid zobrazuje zvýrazněné bloky (obdélníky, barevné rámečky, kartičky) s odrážkami.
4. Kratší výčet (2–8 odrážek) vlastností, kroků, příkladů nebo kritérií.

### 10.4 Kdy nepoužít

- Definice, zákony, teorie => callout `zakon`. Vysvětlení pojmu, překlad => `slovnik`. Doplněk => `poznamka`, `dodatek`, `funfact`, `pozor`.
- Jedna odrážka nebo souvislý text.
- Data v řádcích a sloupcích => tabulka.
- **Uvnitř jiného calloutu, tabulky a sloupců (`col`).**
- Zástupce obrázků patří mimo rámeček.

### 10.5 Pravidla obsahu

- Rámeček nic nezkracuje (platí úplnost obsahu, definice slovo od slova).
- Rámeček je **pod nadpisem**, nenahrazuje ho. Jeden rámeček = jedna skupina (nemíchej příklady s vlastnostmi).
- Na jednu kapitolu cca **2–4 skupiny rámečků**, jinak ztrácejí účel.

### 10.6 Příklady

Pros / Cons:

```
> [!ramecek-zelena] Výhody
> - cena
> - přesnost
> - živé preparáty

> [!ramecek-oranzova] Nevýhody
> - nelze pozorovat submikroskopické struktury
```

Postup s číslováním:

```
> [!ramecek-modra] Postup
> 1. odblokování (deprotection)
> 2. spojení (coupling)
> 3. blokování (capping)
> 4. oxidace (oxidation)
```

---

## 11. Vzorce a rovnice (LaTeX)

- Vše se píše jako **surový LaTeX uzavřený v dolarech**. Nic se v odpovědi nerenderuje (celý zápis je v bloku kódu, sekce 13).
- **Chemické a biochemické rovnice oranžově**, na samostatném řádku:

```
$$ \color{orange} 6CO_2 + 6H_2O \rightarrow C_6H_{12}O_6 + 6O_2 $$
```

- **Fyzikální a matematické rovnice, výpočty a konstanty azurově** (cyan):

```
$\color{cyan} E = mc^2$
```

- V LaTeXu **nepoužívej textové příkazy** (`\text`, `\textbf`, `\mathrm`). Mezeru v popisu zapiš pomocí `~`.
- Vzorce jen tam, kde jsou v materiálu skutečné rovnice nebo reakce. Běžné šipky v textu piš jako `=>`.

---

## 12. Tabulky

Použij tabulku `sheet`:

- když je tabulka v materiálu,
- když materiál porovnává 3 a více pojmů podle stejných kritérií,
- když je přímo vyžádána.

Pravidla: **žádné odrážky v buňkách**, text **maximálně stručný**, první sloupec = třída `.side`, hlavička = třída `.hlavicka`. Tabulku nevkládej do sloupců.

Šablona (kopíruj beze změn, měň jen obsah):

````
```sheet
{
  "classes": {
    "hlavicka": {
      "color": "#d6a4ff",
      "fontWeight": "bold",
      "textAlign": "center",
      "backgroundColor": "#F2E3FC"
    },
    "side": {
      "color": "#000000",
      "fontWeight": "bold",
      "textAlign": "center",
      "backgroundColor": "#F2EDF7"
    },
    "tabulkaPozadi": {
      "backgroundColor": "#1a1a1a",
      "color": "#eee",
      "margin": "0 auto"
    }
  }
}

--- ~ { class: 'tabulkaPozadi', margin: '0 auto' }
|**Struktura** ~ .hlavicka|**Živočišná buňka** ~ .hlavicka|**Rostlinná buňka** ~ .hlavicka|
|---|---|---|
|**Buněčná stěna** ~ .side|chybí|celulózní|
|**Plastidy** ~ .side|chybí|přítomny|
```
````

- Třída se aplikuje na buňku zápisem ` ~ .trida` za text buňky (s mezerou).
- Řádek `--- ~ { class: 'tabulkaPozadi', margin: '0 auto' }` zachovej přesně.

---

## 13. Formát výstupu

- Výstup musí zůstat platným, úplným **Markdown souborem `.md`**. Pokud uživatel žádá soubor ke stažení nebo je zápis dlouhý, ulož celý zápis do souboru a teprve po ověření jej nabídni ke stažení.
- Před sdílením ověř, že soubor existuje, není prázdný, končí úplným řádkem/uzavřenou sekcí a obsahuje všechny závěrečné části. Nikdy neoznač částečný nebo useknutý obsah za hotový.
- Pokud zápis vkládáš přímo do odpovědi, celý jej obal do bloku `markdown`. Protože uvnitř mohou být bloky se čtyřmi zpětnými apostrofy (`col`), použij vnější blok s pěti zpětnými apostrofy.
- Každá odrážka, řádek calloutu (`> `) i řádek rámečku musí zůstat na vlastním řádku.
- Zápis nikdy nezkracuj kvůli limitu délky a nenechávej uprostřed věty, výpočtu, bloku kódu ani oddílu. Pokud se celý obsah nevejde do jedné odpovědi, přednostně vytvoř kompletní `.md` soubor. Není-li soubor možné vytvořit, rozděl výstup na očíslované části na hranicích nejvyšších nadpisů; každá část musí být syntakticky uzavřená a musí být zřejmé, zda následuje další část.
- Obsah kvůli délce nikdy nevynechávej. Frontmatter patří pouze na začátek souboru/první části.

## 14. Kontrola před odesláním

1. **Jsou v zápisu VŠECHNY informace z materiálu?** Je pokryt **každý slid** včetně doplňkových? Je přepsán text z obrázků, schémat a tabulek? (audit 2.6)
2. Jsou všechny **výčty a tabulky kompletní** (počty položek sedí se zdrojem)? Jsou **všechna čísla, příklady a úlohy** přepsány? Jsou **definice slovo od slova**?
3. Jsou **nadpisy krátké**, nespojené, bez `!!!` a závorek? Má **každé samostatné téma vlastní nadpis** a je počet nadpisů **vyvážený** (ne dlouhé úseky bez nadpisu, ne nadpis na každou odrážku, sekce 4.6)? Jsou úrovně nadpisů **pestře střídané** a podnadpis hlubší než nadřazený?
4. Jsou callouty používány průběžně a s jasným účelem? Má každý callout **titulek + obsah na řádcích `> `** a max. 5 řádků? Nezůstala část výčtu mimo callout?
5. Má každý důležitý a tematicky relevantní obrázek z prezentace svůj zástupce `[[název]]` + `#vložit specifikum, slide Y`? Ověř výskyt `#vložit` v hotovém Markdownu a porovnej zástupce se slidy. Jsou zástupci **bez vykřičníku, šířky a popisků** a je na konci uveden jejich skutečný počet? Pokud prezentace relevantní obrázky obsahuje, nulový počet je chyba.
6. Jsou použity **sloupce** (včetně 3 sloupců), závěrečný **chapter-divider s příklady/počítáním z prezentace**, **kurzíva** a **vedoucí tučné řádky**?
7. Jsou **rámečky** správně: typ `ramecek-barva`, titulek 1–2 slova, každý řádek začíná `> `, odrážky / číslování / odstavce zachovány, konzistentní barvy, ne v calloutu / sloupci / tabulce?
8. Jsou **chemické rovnice oranžově**, fyzikální cyan, bez `\text`?
9. Neobsahuje zápis **žádné `[cite: …]`**? Nejsou ve slovech chyby typu „Ize"?
10. Je celý zápis uložený v úplném a platném **Markdown souboru**, případně rozdělený jen do úplných, očíslovaných částí?

---

## 15. Chyby z minulosti, kterým se vyhnout

- Zápis se **useknul uprostřed** => dodrž sekci 13.
- Vnořené bloky kódu (`sheet`) **rozbily** vnější blok => pět zpětných apostrofů kolem celého zápisu.
- Při zkracování calloutů se **vykuchal obsah** => zkracuj jen callout, obsah přesuň do odrážek, nic nemaž.
- Callouty byly příliš dlouhé nebo měly **celý text v titulku** => krátký titulek, obsah pod ním, max. 5 řádků.
- **Příliš dlouhé nadpisy** spojující více témat => krátké nadpisy, doplnění do odrážky.
- Texty byly **nafouknuté přívlastky** místo faktů => stručně a věcně.
- **Chyběly informace z materiálu** (části slidů, položky výčtů, příklady, úlohy, čísla) => audit 2.6, nic nevynechávej.
- Chyběly **doplňkové slidy** a text z obrázků.
- V textu zůstaly **značky `[cite: 11]`** a **odrážky se slily do jednoho řádku** (`- a [cite: 7] - b [cite: 7]`) => čistý text, každá odrážka na vlastním řádku.
- OCR chyby ve slovech („Ize" místo „lze").
- **Zástupci důležitých obrázků chyběli** => kontroluj vizuály slide po slidu, povinně vlož `#vložit` ke každému důležitému a relevantnímu obrázku a před odesláním ověř jejich výskyt i počet.
- Zástupci měli **špatný formát** (`![[…]]`, šířka `|300`, kurzíva, závorky, popisky pod obrázkem) => vždy jen `[[název]]` a `#vložit specifikum, slide xx`.
- Zápis měl **příliš málo nadpisů** (dlouhé úseky odrážek bez členění, témata jen tučným řádkem) => každé téma vlastní nadpis, sekce 4.6.
- Rámečky ztrácely odrážky, číslování a odstavce => používej callout `ramecek-barva` (sekce 10), ne HTML `<div>`.
- Zápis byl jednotvárný (jen `##` a odrážky) => střídej úrovně nadpisů, sloupce, rámečky a kurzívu.
- Sloupce byly zapsány **odrážkami `- !!!col`** => sloupce se dělají bloky `col` / `col-md` (sekce 7).
- **Callouty byly používány málo nebo bez účelu** => používej je průběžněji pro důležité informace, ale běžné odrážky jimi nenahrazuj.

---

## 16. Vzorový zápis (styl, který má zápis kopírovat)

`````markdown
---
Předmět:
  - Biologie
Téma:
  - Anatomie a morfologie buňky
Sekundární Téma:
  - Cytologie
  - Mikroskopie
  - Buňka
---

# Cytologie
- biologický obor zkoumající anatomii buněk, jejich strukturu a tvar

> [!slovnik2] Cytologie
> z řeckého *kytos* (buňka) a *logos* (nauka)

### Historie cytologie
```chronos
- [1665] Robert Hooke (ang) <br> - objevení buňky
- [1837] Jan E. Purkyně (čr) <br> - živočišné tkáně tvořeny buňkami s jádry
- [1855] Rudolf Virchow (něm) <br> - buňky vznikají z buněk
```

### Robert Hooke
````col
```col-md
flexGrow=3
===
- jako první pozoroval a popsal rostlinné buňky pod mikroskopem
- použil latinský pojem *cellula* (komůrka)
```
```col-md
flexGrow=2
===
[[Robert Hooke]]
#vložit portrét Roberta Hooka, slide 4
```
````

#### Korek
- Hooke zkoumal tenký plátek **korku** (odumřelá pletiva, zůstává jen buněčná stěna)
- prázdné komůrky mu připomínaly cely mnichů v klášteře

<div class="chapter-divider">Buněčná teorie</div>

#### Autoři teorie
##### Matthias J. Schleiden (něm)
- botanik
- formuloval buněčnou teorii pro *rostliny*

##### Theodor Schwann (něm)
- zoolog
- formuloval buněčnou teorii pro *živočichy*

> [!zakon1] Znění **Buněčné teorie**
> **všechny živé systémy** jsou tvořeny **buňkami** a **jejich produkty**

### Typy organismů
````col
```col-md
flexGrow=1
===
#### Jednobuněčné
- tělo je tvořeno jednou buňkou
```
```col-md
flexGrow=1
===
#### Vícebuněčné
- hranice mezi jedno- a mnohobuněčností
- např. *váleč koulivý*
```
```col-md
flexGrow=1
===
#### Mnohobuněčné
- tělo je tvořeno více buňkami
```
````

### Světelný mikroskop
[[Světelný mikroskop]]
#vložit schéma světelného mikroskopu, slide 9

> [!ramecek-zelena] Výhody
> - cena
> - přesnost
> - živé preparáty

> [!ramecek-oranzova] Nevýhody
> - nelze pozorovat submikroskopické struktury

> [!pozor1] Světelný vs. elektronový
> Elektronový mikroskop nepozoruje živé vzorky, světelný ano.

# Fotosyntéza
$$ \color{orange} 6CO_2 + 6H_2O \rightarrow C_6H_{12}O_6 + 6O_2 $$
`````
