[English](README.md) | **Polski**

<picture>
  <source srcset="docs/assets/banner.avif" type="image/avif">
  <img src="docs/assets/banner.webp" width="840" alt="Pulpit z 1995 roku. Z lewej okno, w którym pisze się plik header.yaml, z prawej widać, co z niego powstaje: otwiera się film z lotu wzdłuż rzeki, potem wykres poziomu wody i okno dialogowe">
</picture>

[![CI](https://github.com/hapole0n/desktop95-films/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/desktop95-films/actions/workflows/ci.yml)
[![Licencja: MIT](https://img.shields.io/badge/licencja-MIT-000080)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-008080)](pyproject.toml)

desktop95-films rysuje krótkie filmy z pulpitem komputera z 1995 roku, które można wstawić na początek README. Wystarczy jeden plik
YAML z listą okien i kliknięć. Jedno polecenie robi z niego AVIF, WebP dla starszych przeglądarek i kod do wklejenia. Film powyżej ma
@FRAMES@ klatek po 1680 x 880 pikseli i waży **@AVIF_MB@ MB**. Film bez zdjęć jest dużo mniejszy: 10 sekund w czterech zestawach kolorów zajmuje
**62 kB**, bez żadnych strat.

## Plik, z którego powstał ten film

To jest całość. Ten sam tekst pisze się w lewym oknie filmu:

```yaml
@HEADER@```

## Własny film w pięć minut

```bash
pip install git+https://github.com/hapole0n/desktop95-films
desktop95 new header.yaml
desktop95 render header.yaml header.webp
```

`new` zapisuje krótką scenę ze stroną tekstu i terminalem. Trzeba zmienić teksty, jeszcze raz uruchomić `render`, dodać `header.webp` do
repozytorium i wkleić wiersz, który `render` wypisze na końcu:

```html
<img src="header.webp" width="840" alt="Describe here what happens in the film">
```

Gdy w oknie jest film albo zdjęcie, lepiej zapisać dwa pliki: AVIF oraz WebP dla przeglądarek, które nie znają AVIF:

```bash
desktop95 render header.yaml header.avif --webp header.webp --webp-fps 5
```

```html
<picture>
  <source srcset="header.avif" type="image/avif">
  <img src="header.webp" width="840" alt="Describe here what happens in the film">
</picture>
```

W pustym folderze, na dwóch zajętych rdzeniach procesora, te trzy polecenia trwały @WAY@ sekund. Potrzebny jest Python 3.11 lub nowszy. ffmpeg jest brany z komputera albo z pakietu `imageio-ffmpeg`, który instaluje się razem z
programem. `desktop95 still header.yaml look.png --at 4` rysuje jedną chwilę, co przy próbach jest szybsze.

## Błędy w pliku

`desktop95 check header.yaml` znajduje wszystkie naraz i podpowiada, co wpisać:

```text
@ERRORS@```

Ostrzega też, gdy coś jest dozwolone, ale będzie źle wyglądać:

```text
@NOTES@```

## Co może być w scenie

<picture>
  <source srcset="docs/assets/kinds.avif" type="image/avif">
  <img src="docs/assets/kinds.webp" width="840" alt="Osiem okien otwiera się po kolei: strona, terminal, zdjęcie, wykres, film, lista, pasek postępu i okno dialogowe. Tytuł każdego to ustawienie, które je tworzy">
</picture>

Tytuł każdego okna w tym filmie to ustawienie, które je tworzy ([`examples/kinds.yaml`](examples/kinds.yaml)). Okno ma dokładnie jedno z nich:

| Ustawienie | Co pokazuje | Dodatkowe ustawienia |
|---|---|---|
| `text` | strona pisana litera po literze, `# ` zaczyna nagłówek | `font` (ui, mono, terminal), `speed` w literach na sekundę, 0 pokazuje wszystko od razu |
| `code` | plik tekstowy, na przykład sam plik sceny | `speed` |
| `terminal` | wiersze zaczynające się od `$ ` są pisane, pozostałe to odpowiedzi | `speed` |
| `film` | film ze suwakiem i zegarem, krótki zaczyna się od nowa | `from` (sekunda), `focus: [0.5, 0.5]`, `zoom`, `slow` |
| `picture` | PNG, JPEG albo WebP | `focus`, `zoom` |
| `list` | wiersze z kolumnami | `choose: [1, 3]` podświetla wiersze po kolei |
| `plot` | liczby, `[1, 4, 2]` albo plik CSV | `seconds`, czas rysowania linii |
| `dialog` | komunikat | `buttons: [Yes, Later]` |
| `progress` | tekst nad paskiem, który się zapełnia | `seconds` |

Każde okno może mieć też `title`, `icon`, `label` (nazwa skrótu), `at: [x, y]`, `size: [w, h]`, `menu`, `status` i
`shortcut: false`. Okno bez podanego miejsca dostaje je samo. W części `desktop` można ustawić `size`, `scheme`, `colours`, `fps`,
`clock`, `start` i `start_icon`. `already_open` to okna, które są otwarte od pierwszej klatki.

| Krok | Co się dzieje |
|---|---|
| `open: about` | wskaźnik jedzie do skrótu i klika, belka tytułu leci na swoje miejsce. Okno bez skrótu otwiera się samo |
| `start: about` | to samo przez menu Start |
| `wait: 2`, `wait: typed` | sekundy albo czekanie, aż cały tekst okna na wierzchu będzie napisany |
| `click: OK` | przycisk w oknie dialogowym, okno się zamyka |
| `drag: {window: about, to: [200, 40]}` | przesuwa okno |
| `focus: about`, `close: about` | wyciąga okno na wierzch, zamyka je |

## Ten sam plik sceny, cztery zestawy kolorów

![Jeden film cztery razy, w kolorach teal, plum, dark i amber](docs/assets/schemes.webp)

`scheme: teal`, `plum`, `dark` albo `amber`. Pojedyncze kolory zmienia się przez `colours: {desk: "#204060"}`. Test sprawdza, czy we
wszystkich czterech litery mają kontrast co najmniej 4,5 do 1.

![59 ikon z pikseli z nazwami, każda w rozmiarze 32 i 16 pikseli](docs/assets/icons.png)

Jest 59 ikon o rozmiarach 32 i 16 pikseli, a `icon: mine.png` wstawia własną. Ten przegląd rysuje `desktop95 icons sheet.png`.

## Liczby

@TABLE@

![Wykres: AVIF osiąga tę samą jakość zdjęcia co WebP przy ułamku jego wielkości](docs/assets/sizes.png)

@NUMBERS_TEXT@

`python tools/measure.py` liczy to wszystko od nowa i zapisuje [`results.json`](results.json). Pliki odczytuje Pillow, a nie program,
który je zapisał.

## Jak to działa

```mermaid
flowchart LR
  A[scene.yaml] -->|scene.py: sprawdza każdy wiersz| B[okna i kroki]
  B -->|timeline.py| C[stan pulpitu w dowolnej sekundzie]
  C -->|movie.py, widgets.py| D[płótno, 1 jednostka = 2 x 2 piksele]
  F[zdjęcia, filmy] -->|footage.py, podwójny rozmiar| D
  D -->|encode.py| E[AVIF, WebP, GIF, MP4]
```

**Dwa rozmiary w jednym obrazie.** Okna, litery i ikony są rysowane w rozmiarze starego pulpitu, bez wygładzania, a każdy piksel zamienia
się w cztery. Film narysowany w ten sposób byłby mozaiką, więc zdjęcia i filmy zostają w podwójnym rozmiarze. Na małym płótnie ich
miejsce wypełnia kolor kluczowy. Wszystko, co jest rysowane później, na przykład okno dialogowe albo wskaźnik, zwyczajnie je zasłania. Na
końcu ostry obraz trafia tylko w te piksele, które nadal mają kolor kluczowy.

**Kliknięcie zawsze trafia.** Miejsce przycisku liczy jedna funkcja, z której korzysta i rysowanie, i oś czasu. Testy śledzą wskaźnik i
sprawdzają, czy w chwili kliknięcia jest on na przycisku.

**Kolory.** Każdy piksel pulpitu to 2 x 2 piksele pliku, dlatego AVIF może zapisać kolor w połowie rozdzielczości (4:2:0), a jednolite
kolory pozostaną właściwe: przy zamianie liczona jest średnia dokładnie z tych czterech pikseli. W nagłówku pliku zapisano, jakiego
wzoru użyto, a test odczytuje te bajty.

## Co poszło nie tak i co zmieniłem

![Litery z nierównymi odstępami obok równych, wykres błędu nieba, który rośnie](docs/assets/mistakes.png)

| Co poszło nie tak | Dlaczego | Teraz |
|---|---|---|
@WRONG_PL@

## Ograniczenia

- Na telefonie film ma około 390 pikseli szerokości, a litery pulpitu szerokiego na 840 mają wtedy 5 pikseli wysokości. Dla czytelników z
  telefonem lepszy jest mniejszy pulpit, `size: [480, 320]` da się jeszcze przeczytać.
- Film nie ma dźwięku i na GitHubie nie można go zatrzymać. Kursor tekstu miga raz na sekundę, poza tym nic nie miga. Opis w `alt`
  powinien mówić, co się dzieje.
- AVIF 4:4:4 (`--chroma 444`) zachowuje kolor każdego piksela, ale używa rozszerzonego profilu tego formatu. Nie był próbowany w Safari,
  dlatego domyślne jest 4:2:0.
- @TESTED@
- Filmy są wczytywane do pamięci w rozmiarze swojego okna: minuta w dużym oknie potrzebuje około 700 MB.
- Czcionki mają litery łacińskie, greckie i cyrylicę (terminal tylko łacińskie), nie mają chińskich, japońskich ani arabskich. `check`
  mówi o tym przed rysowaniem.

Pomysły na później: minimalizowanie okien, drugi wskaźnik, zaznaczanie i kopiowanie tekstu, akcja GitHuba, która po zmianie pliku sceny
rysuje film od nowa.

## Struktura

```text
src/desktop95films/   theme, text, icons, canvas, widgets, contents, scene, timeline, movie, footage, encode, cli
examples/             trzy pliki scen, film i zdjęcie, oba policzone przez tools/make_media.py
tests/                @TESTS@ testów: komunikaty dla błędnych plików, pojedyncze piksele, obrazy wzorcowe, wskaźnik, odtwarzanie formatów
tools/                pomiary, obrazy na tej stronie
```

W Pythonie `Movie(load("scene.yaml")).frame(0)` to tablica NumPy, resztę można na tym zbudować.

```bash
git clone https://github.com/hapole0n/desktop95-films && cd desktop95-films
pip install -e ".[dev]"
pytest && ruff check .
```

## O projekcie

Program zaczął się w grudniu 2026 jako zestaw do rysowania filmów w moich innych repozytoriach. To jest nowa, mniejsza wersja dla
wszystkich. Osoba, rzeka i pomiary w przykładach są zmyślone, a krajobraz jest policzony z szumu.

Wygląd jest ogólny: szare okna i piksele, jakie w latach dziewięćdziesiątych miało wiele systemów. Nie ma tu logo, nazwy, dźwięku, ikony
ani obrazu żadnej firmy, a projekt nie ma z żadną z nich nic wspólnego.

Kod i ikony: [MIT](LICENSE). Czcionki: Liberation Sans, Liberation Mono, VT323 i Jersey 10, wszystkie na licencji SIL Open Font License,
jej teksty leżą obok nich w [`fonts/`](src/desktop95films/fonts). Filmy zrobione tym programem należą do ich autora.

Oleh Kropyva, Lublin, mail@kropyva.com
