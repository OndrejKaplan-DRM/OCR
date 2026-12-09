# Změny

## 0.2.1 – přehrání skutečnou rychlostí (2026-12-09)

- F6 přehraje průchod skutečnou rychlostí (1×), Shift+F6 zpomaleně (0,35×, `ui.replay_slow`) – volba Ondřeje 3c.

## 0.2.0 – výstup jako zdroj, průchod naživo, kontrolní součty (2026-12-09)

- **Výstup vpravo** se sází po řádcích: jedno písmo, společné účaří, pár velikostí na stránku z výšky malých písmen,
  šíře písma dokumentu jedním měřítkem, jemné přizpůsobení úseku (±7 %), slova na místech ze zdroje, kotvená k vodítkům
  zarovnání; tučné po řádcích z tloušťky tahu; linky tak, jak jsou v obraze (`core/typo.py`, `ui/typeset.py`).
- **Okno:** název souboru nahoře vpravo, karta s točícím se kolečkem hned po otevření, **průchod naživo** (původní fotka
  s nalezeným listem, narovnání, mapa „kam padne zrak“, rámečky řádků, červený čtecí rámeček Tesseractu, modré dávky
  PP-OCR, text obou motorů ve výstupu, hlasování, kontroly, vodítka) a **přehrání průchodu** zpomaleně (F6).
- **Lupa** na stejném místě vlevo i vpravo (Ctrl+L, Shift+kolečko), **pravítka** v mm, **mřížka**, **vodítka** (zarovnání,
  účaří, bloky, kontroly, nitkový kříž), **Čisté**.
- **Kontrolní součty a číslice:** součty ve sloupcích tabulek, IČO, rodné číslo, číslo účtu (kódy bank ČNB), IBAN, platná
  data a časy; počty znaků po řadách zrcadlově (vlevo odhad z obrazu, vpravo výstup, zeleně = shoda).
- Opravy: namodralý černý text skenu se bral jako razítko a mazal se z obrazu pro čtení; řádky v buňkách tabulky měly počet
  znaků z obrazu 0; datum „20. 4. 2025“ ztrácelo mezery; obří zvětšení stránky s drobným písmem (122 Mpx) má strop 40 Mpx;
  velký obraz stránky se v okně nezobrazil (limit Qt 256 MB).
- Měření (40 vymyšlených stran): znaky 97,51 → 97,61 %, tichá chybovost 1,64 → 1,53 %, formuláře 1,61 → 0,82 %,
  fotky 0,94 → 0,41 %.

## 0.1.0 – rozpracováno (2026-12-08)

- Repo, zadání, research, plán (`docs/`).
- Generátor vymyšlených stránek se známou pravdou (6 druhů × 4 písma × 10 poškození) a měření (`tests/bench.py`).
- Jádro: načtení PDF a obrázků, předúprava (fotka, otočení, světlo, zvětšení, sklon se zkouškou čtení), barevná razítka a podpisy,
  linky, detekce řádků PP-OCRv5, dva motory (Tesseract 5.5 best, PP-OCRv5 latin), hlasování po znacích se slovníkem, kontrola počtu
  znaků na řádku, rozvržení (tabulky s linkami i bez, sloupce, odstavce).
