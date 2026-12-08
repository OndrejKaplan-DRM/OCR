"""Obsah vymyšlených zkušebních dokumentů: české věty, položky faktur, laboratorní hodnoty, čísla.

Nic z toho nejsou skutečné údaje (repo je veřejné). Texty schválně obsahují vše, co OCR v češtině kazí:
háčky a čárky (ť, ď, ů, ě), čísla s mezerou tisíců a desetinnou čárkou, data, paragrafy, jednotky (µmol/l, 10^9/l),
uvozovky „ “, pomlčky, lomítka, procenta a malá i velká písmena podobných tvarů (l, I, 1, O, 0)."""
from __future__ import annotations

import random

SENTENCES = [
    "Příliš žluťoučký kůň úpěl ďábelské ódy.",
    "Žádost o prodloužení lhůty byla podána dne 14. 3. 2026 a vyřízena bez zbytečného odkladu.",
    "Účastník řízení byl poučen o svých právech podle § 36 odst. 3 správního řádu.",
    "V příloze zasíláme vyúčtování za období od ledna do června včetně rozpisu jednotlivých položek.",
    "Cena díla činí 148 390,50 Kč bez DPH, splatnost faktury je 14 dní ode dne doručení.",
    "Pacient byl propuštěn do domácího ošetřování ve stabilizovaném stavu, kontrola za dva týdny.",
    "Měření proběhlo při teplotě 21,5 °C a relativní vlhkosti 45 %, odchylka nepřesáhla ±0,2 %.",
    "Smluvní strany se dohodly, že veškeré spory budou řešit především smírnou cestou.",
    "Ve středu odpoledne se uskuteční schůzka výboru, na níž se projedná rozpočet na příští rok.",
    "Ověřené kopie dokladů je nutné předložit nejpozději do 30. září, jinak žádost nebude posouzena.",
    "Kontrolní vzorky byly uloženy v chladničce při teplotě 4 °C po dobu nejvýše 48 hodin.",
    "Dodavatel odpovídá za vady, které má dílo v okamžiku jeho předání objednateli.",
    "Číslo jednací uvádějte ve veškeré korespondenci, jinak nebude možné podání přiřadit.",
    "Studie zahrnula 124 účastníků ve věku od 18 do 65 let, z toho 57 žen a 67 mužů.",
    "Průměrná hodnota ukazatele klesla z 3,82 na 2,94 mmol/l, tedy o 23 % oproti výchozímu stavu.",
    "Úřad posoudil žádost a dospěl k závěru, že jsou splněny všechny zákonné podmínky.",
    "Hlavní ventil se nachází v suterénu budovy vpravo za dveřmi s označením „Technická místnost“.",
    "Zboží bude doručeno na adresu uvedenou v objednávce, a to nejpozději do pěti pracovních dnů.",
    "Výsledky ukázaly, že rozdíl mezi skupinami nebyl statisticky významný (p = 0,184).",
    "Žák se v průběhu pololetí zlepšil zejména v matematice, ve čtení a v pravopisu.",
    "Nájemce je povinen udržovat předmět nájmu v dobrém stavu a hradit drobné opravy.",
    "Při převzetí zásilky zkontrolujte neporušenost obalu a případné vady uveďte do protokolu.",
    "Odběr krve proběhl ráno nalačno, vzorek byl zpracován do dvou hodin od odběru.",
    "Na schůzi bylo přítomno 17 členů ze 23, výbor je tedy usnášeníschopný.",
    "Podklady pro jednání obdržíte elektronicky nejméně tři dny před jeho konáním.",
    "Teplota vody v nádrži se pohybovala mezi 12 a 15 °C, průtok činil 2,4 m³/s.",
    "Rozhodnutí nabývá právní moci dnem doručení poslednímu z účastníků řízení.",
    "Objednatel se zavazuje uhradit zálohu ve výši 30 % celkové ceny do 10. 4. 2026.",
    "Ošetřující lékař doporučil omezit fyzickou zátěž a pravidelně sledovat krevní tlak.",
    "Dokumentace obsahuje 46 listů a 3 přílohy, které tvoří její nedílnou součást.",
    "Vzhledem k uvedeným skutečnostem navrhujeme termín jednání přesunout na pondělí.",
    "Úhrada byla připsána na účet dne 2. 11. 2026 pod variabilním symbolem 20261102.",
    "Ďábelské ódy úpěl kůň, ale ťuhýk a čížek se schovali v hustém křoví u řeky.",
    "Šňůra ležela na židli, ve sklepě zůstalo jen pár lahví a dřevěná bedýnka.",
]

HEADINGS = ["Úvod", "Metodika", "Výsledky", "Diskuse", "Závěr", "Předmět smlouvy", "Cena a platební podmínky",
            "Doba plnění", "Odůvodnění", "Poučení"]
TITLES = ["Vliv teploty na stabilitu vzorků při dlouhodobém skladování", "Hodnocení kvality ovzduší v městské zástavbě",
          "Srovnání dvou metod stanovení glukózy v plné krvi", "Zkušenosti s digitalizací archivních dokumentů"]
NAMES = ["Jan Novák", "Petra Svobodová", "Tomáš Dvořák", "Eva Černá", "Lukáš Procházka", "Jana Kučerová", "Martin Veselý"]
STREETS = ["Krátká", "Lipová", "Školní", "Nádražní", "Za Mlýnem", "Ke Hřišti", "Úzká"]
CITIES = [("110 00", "Praha 1"), ("602 00", "Brno"), ("370 01", "České Budějovice"), ("779 00", "Olomouc"),
          ("301 00", "Plzeň"), ("460 01", "Liberec")]
ITEMS = ["Kancelářský papír A4, 80 g/m²", "Toner do tiskárny, černý", "Pořadač pákový 75 mm", "Kalkulačka stolní",
         "Sešit linkovaný A5", "Obálky C4 s okénkem", "Lepicí páska 19 mm × 33 m", "Zvýrazňovač, sada 4 barvy",
         "Datová kabel USB-C, 1,5 m", "Myš bezdrátová", "Monitorový držák", "Klávesnice s českým rozložením",
         "Přenosný disk 2 TB", "Čisticí ubrousky na displej", "Kotouč pásky do pokladny", "Sešívačka kancelářská"]
LAB = [("Glukóza", "mmol/l", 3.9, 5.6), ("Kreatinin", "µmol/l", 49, 104), ("Urea", "mmol/l", 2.8, 8.1),
       ("Sodík", "mmol/l", 136, 145), ("Draslík", "mmol/l", 3.5, 5.1), ("Chloridy", "mmol/l", 98, 107),
       ("Bilirubin celkový", "µmol/l", 2, 21), ("ALT", "µkat/l", 0.17, 0.83), ("AST", "µkat/l", 0.17, 0.85),
       ("Cholesterol", "mmol/l", 2.9, 5.0), ("Triacylglyceroly", "mmol/l", 0.45, 1.7), ("CRP", "mg/l", 0, 5),
       ("Leukocyty", "10^9/l", 4.0, 10.0), ("Erytrocyty", "10^12/l", 4.2, 5.4), ("Hemoglobin", "g/l", 120, 160),
       ("Trombocyty", "10^9/l", 150, 400), ("Hematokrit", "1", 0.37, 0.47), ("Albumin", "g/l", 35, 52)]


def money(v: float) -> str:
    """148390.5 → „148 390,50“ (česky: mezera tisíců, desetinná čárka)."""
    whole, frac = f"{v:.2f}".split(".")
    groups = []
    while whole:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    return " ".join(groups) + "," + frac


def num(v: float, dec: int) -> str:
    return f"{v:.{dec}f}".replace(".", ",")


def date(rng: random.Random) -> str:
    return f"{rng.randint(1, 28)}. {rng.randint(1, 12)}. {rng.choice([2024, 2025, 2026])}"


def paragraph(rng: random.Random, n: int, used: set | None = None) -> str:
    """n vět; s `used` se věta na stránce neopakuje (opakovaná věta by mátla párování řádků při měření)."""
    pool = [s for s in SENTENCES if used is None or s not in used] or SENTENCES
    out = rng.sample(pool, min(n, len(pool)))
    if used is not None:
        used.update(out)
    return " ".join(out)


def address(rng: random.Random) -> list[str]:
    psc, city = rng.choice(CITIES)
    return [rng.choice(NAMES), f"{rng.choice(STREETS)} {rng.randint(1, 120)}", f"{psc} {city}"]


def invoice_rows(rng: random.Random, n: int) -> list[list[str]]:
    rows = []
    for i, item in enumerate(rng.sample(ITEMS, n), 1):
        qty = rng.choice([1, 2, 3, 5, 10, 12, 20, 50])
        unit = rng.choice([12.5, 39.9, 89, 149, 249.9, 1290, 3490, 8.4])
        rows.append([str(i), item, str(qty), money(unit), money(qty * unit)])
    return rows


def lab_rows(rng: random.Random, n: int) -> list[list[str]]:
    rows = []
    for name, unit, lo, hi in rng.sample(LAB, n):
        dec = 2 if hi < 2 else (1 if hi < 30 else 0)
        v = rng.uniform(lo * 0.7, hi * 1.3)
        flag = "↑" if v > hi else ("↓" if v < lo else "")
        rows.append([name, num(v, dec), unit, f"{num(lo, dec)} – {num(hi, dec)}", flag])
    return rows
