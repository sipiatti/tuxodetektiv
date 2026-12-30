# Tuxo Detektív / Tuxo Detective

Antarktiszi deduktív logikai játék a Tuxo-univerzumban — találgatás nélkül, tisztán logikai nyomokból kikövetkeztethető feladványokkal.

An Antarctic deductive logic puzzle in the Tuxo universe — every generated puzzle has a unique solution solvable by pure deduction without guessing.

---

## Indítás / Launch

```sh
./tuxodetektiv.sh
# vagy / or:
python3 -m tuxodetektiv [--lang hu|en] [--mute]
```

## Játékmenet / How to Play

- **Magyar:** Minden sor egy kategória (Pingvinek, Halak, Sapkák, Sarki tárgyak, Számok, Zászlók), és minden elem pontosan egyszer szerepel az oszlopok egyikében.
  - **Bal klikk** egy jelölt mini-ikonra: az elem rögzítése a mezőben.
  - **Jobb klikk** egy jelöltre: a jelölt kizárása.
  - **Kattintás egy nyomra**: kipipálás / halványítás.
  - **Egér egy nyom fölött** vagy **F1**: a nyom pontos jelentése.
  - **H**: következő logikai lépés tippje a releváns nyom kiemelésével.
  - **Z / Y**: korlátlan visszavonás / újra, **M**: zene, **Shift+S**: hangeffektek, **Esc**: megerősítő menü.
- **English:** Each row is a category whose items appear once per column.
  - **Left-click** a candidate mini-icon to assert it; **Right-click** to eliminate it.
  - **Click any clue** to mark it used; hover over any clue or press **F1** for its explanation.
  - **H** shows the next deductive step and highlights the relevant clue.
  - **Z / Y** unlimited undo/redo, **M** music, **Shift+S** SFX, **Esc** confirm dialogs.

## Nehézségi szintek / Difficulties

- **Könnyű / Easy:** 4×4 rács, 3 induló mező
- **Közepes / Medium:** 6×6 rács, 4 induló mező
- **Nehéz / Hard:** 6×6 rács, 2 induló mező, láncolt következtetések
- **Napi feladvány / Daily Puzzle** és tetszőleges **#kód / #seed** újrajátszás

## Tesztek / Tests

```sh
python3 -m unittest discover -s tests -v
```

## Licenc / License

MIT © 2026 Siposs Attila · Baloo 2 font under OFL-1.1 (`tuxodetektiv/assets/fonts/OFL.txt`).
