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
159 klatek po 1680 x 880 pikseli i waży **2,4 MB**. Film bez zdjęć jest dużo mniejszy: 10 sekund w czterech zestawach kolorów zajmuje
**87 kB**, bez żadnych strat. Dwa pierwsze filmy z tej strony są też w [wydaniu](https://github.com/hapole0n/desktop95-films/releases/tag/v0.1.0) jako mp4.

## Plik, z którego powstał ten film

To jest całość. Ten sam tekst pisze się w lewym oknie filmu:

```yaml
desktop:
  size: [840, 440]
  clock: "09:41"
windows:
  scene:
    code: header.yaml
    title: header.yaml
    at: [82, 8]
    size: [340, 394]
    speed: 60
  river:
    film: media/river.mp4
    title: river.avi
    at: [430, 8]
    size: [402, 300]
  level:
    plot: media/level.csv
    title: water level
    at: [560, 236]
    size: [264, 166]
  done:
    dialog: Put it on top of your README?
    buttons: [OK]
already_open: [scene]
steps:
  - wait: 1
  - open: river
  - wait: 4
  - open: level
  - wait: 3
  - drag: {window: level, to: [440, 236]}
  - wait: 1
  - open: done
  - wait: 1
  - click: OK
  - wait: 1.5
```

## Własny film w pięć minut

```bash
pip install git+https://github.com/hapole0n/desktop95-films
desktop95 new header.yaml
desktop95 render header.yaml header.webp
```

`new` zapisuje krótką scenę ze stroną tekstu i terminalem. Trzeba zmienić teksty, jeszcze raz uruchomić `render`, dodać `header.webp` do
repozytorium i wkleić wiersz, który `render` wypisze na końcu, `<img src="header.webp" width="840" alt="...">`.

Gdy w oknie jest film albo zdjęcie, lepiej zapisać dwa pliki: AVIF oraz WebP dla przeglądarek, które nie znają AVIF. Kod do wklejenia
wygląda wtedy tak:

```html
<!-- desktop95 render header.yaml header.avif --webp header.webp --webp-fps 5 -->
<picture>
  <source srcset="header.avif" type="image/avif">
  <img src="header.webp" width="840" alt="Describe here what happens in the film">
</picture>
```

W nowym środowisku te trzy polecenia trwały 18 sekund, na dwóch rdzeniach, z których korzystały też inne zadania. Potrzebny jest Python
3.11 lub nowszy. ffmpeg jest brany z komputera albo z pakietu `imageio-ffmpeg`, który instaluje się razem z programem. Przy próbach szybsze jest
`desktop95 still header.yaml look.png --at 4`, które rysuje jedną chwilę.

## Błędy w pliku

`desktop95 check header.yaml` podaje je razem, każdy z numerem wiersza i podpowiedzią, co wpisać. Pomija to, co tylko wynika z innego
błędu. Jeśli plik nie jest poprawnym YAML-em, kończy na pierwszym błędzie.

```text
header.yaml, line 2: there is no scheme 'teel'
    Did you mean 'teal'?
header.yaml, line 6: there is no icon 'foldr'
    Did you mean 'folder'?
header.yaml, line 7: window 'about' ends at 1030, 230, the free desktop at 840, 392
    Make it smaller, move it with at: [510, 202], or give the desktop a larger size.
header.yaml, line 9: there is no window 'abuot'
    Did you mean 'about'?

4 mistakes, nothing was drawn.
```

Ostrzega też, gdy coś jest dozwolone, ale będzie źle wyglądać:

```text
note: film 'river' is seen for 1.9 s. 3 s or more are better: add a wait after it.
note: window 'about' needs 3.3 s and is seen for 1.5 s: add '- wait: typed'.
```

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
| `film` | film z suwakiem i zegarem, krótki zaczyna się od nowa | `from` (sekunda), `focus: [0.5, 0.5]`, `zoom`, `slow` |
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

`scheme: teal`, `plum`, `dark` albo `amber`. Pojedyncze kolory zmienia się przez `colours: {desk: "#204060"}`, wszystkie nazwy są
w [`theme.py`](src/desktop95films/theme.py). Test sprawdza, czy we wszystkich czterech litery stron, przycisków, skrótów, terminali i
aktywnego tytułu mają kontrast co najmniej 4,5 do 1. Tytuł okna w tle jest słabszy, między 2,2 a 4,0.

![59 ikon z pikseli z nazwami, każda w rozmiarze 32 i 16 pikseli](docs/assets/icons.png)

Jest 59 ikon o rozmiarach 32 i 16 pikseli, a `icon: mine.png` wstawia własną. Ten przegląd rysuje `desktop95 icons sheet.png`.

## Liczby

| Format | 4 s z filmem (`header.yaml`) | Jakość filmu | 10,5 s bez zdjęć (`release.yaml`) | Błąd okien, piksele różne o ponad 16 |
|---|---|---|---|---|
| AVIF | 0,72 MB | 35,9 dB | 59 kB | 0,70 i 1,6 % |
| AVIF 4:4:4 |  |  | 25 kB | 0,48 i 0,0 % |
| WebP | 2,32 MB | 36,1 dB |  |  |
| WebP bez strat |  |  | 19 kB | 0,00 i 0,0 % |
| GIF, 256 kolorów | 8,03 MB | 39,0 dB | 141 kB | 0,00 i 0,0 % |

![Wykres: AVIF osiąga tę samą jakość zdjęcia co WebP przy ułamku jego wielkości](docs/assets/sizes.png)

Błąd to średnia różnica od tego, co zostało narysowane, w skali do 255. To, co z niego zostaje w AVIF, leży na granicach dwóch kolorów:
kolor jest zapisany w połowie rozdzielczości (4:2:0) i dekoder miesza tam sąsiednie piksele. W 4:4:4 tego nie ma. Jednolite kolory
pulpitu i okien różnią się najwyżej o dwa stopnie, sprawdza to test dla AVIF, WebP i GIF.

- Gdy w oknie jest film, lepszy jest AVIF. WebP tej samej jakości jest 3,2 raza większy.
- Bez zdjęć lepszy jest WebP. Program zapisuje go wtedy bez strat: 19 kB, podczas gdy AVIF ma 59 kB, a GIF 141 kB.
- Telefon pobiera te same pliki co komputer, 2,4 MB dla filmu na górze tej strony.
- Narysowanie jednej klatki `release.yaml` trwa 15 ms na jednym rdzeniu.

`python tools/measure.py` mierzy to wszystko od nowa i zapisuje [`results.json`](results.json). Pliki odczytuje Pillow, a nie ffmpeg.

## Jak to działa

```mermaid
flowchart LR
  A[scene.yaml] -->|scene.py: sprawdza każdy wiersz| B[okna i kroki]
  B -->|timeline.py| C[stan pulpitu w dowolnej sekundzie]
  C -->|movie.py, widgets.py| D[płótno, 1 jednostka = 2 x 2 piksele]
  F[zdjęcia, filmy] -->|footage.py, podwójny rozmiar| D
  D -->|encode.py| E[AVIF, WebP, GIF, MP4]
```

**Dwa rozmiary w jednym obrazie.** Okna, litery i ikony są rysowane w rozmiarze starego pulpitu, a każdy piksel zamienia się w cztery.
Zdjęcia i filmy zachowują podwójny rozmiar: na małym płótnie ich miejsce ma kolor kluczowy, wszystko, co jest rysowane później, zwyczajnie
je zasłania, a na końcu ostry obraz trafia tylko w te piksele, które nadal mają ten kolor.

**Wskaźnik jedzie tam, gdzie jest narysowany przycisk.** Miejsce przycisku liczy jedna funkcja, z której korzysta i rysowanie, i oś czasu.
Testy śledzą wskaźnik i sprawdzają, czy w chwili kliknięcia jest on na przycisku. Gdy przycisk zasłania wtedy inne okno, `check` mówi o tym
i podaje brakujący krok.

**Kolory.** Każdy piksel pulpitu to 2 x 2 piksele pliku, dlatego AVIF może zapisać kolor w połowie rozdzielczości (4:2:0), a jednolite
kolory pozostaną właściwe. W nagłówku pliku zapisano, jakim wzorem policzono kolory, a test odczytuje te bajty.

## Co poszło nie tak i co zmieniłem

![Litery z nierównymi odstępami nad równymi i wykres, na którym błąd nieba w WebP rośnie i spada](docs/assets/mistakes.png)

| Co poszło nie tak | Dlaczego | Teraz |
|---|---|---|
| Rozmyte litery | gładki filtr jest dobry dla zdjęć, ale literom z pikseli robi szare brzegi | każdy piksel jest powtarzany, skalowane są tylko zdjęcia i filmy. Test sprawdza, czy cztery piksele są zawsze równe |
| Nierówne litery | zwykły silnik tekstu w Pillow (raqm) zaokrągla każdy odstęp osobno, gdy nic nie jest wygładzane. Dwanaście jednakowych liter stało co 2, 3, 2, 3, 2, 3 pikseli | prosty silnik, zawsze 2 piksele. Mierzy to test |
| Niebo w WebP zmieniało się skokami | koder pomija miejsca, które zmieniły się tylko trochę. Na niebie, które powoli jaśnieje, błąd rósł do 8,37 i spadał przy następnej pełnej klatce | każda klatka jest pełna, błąd zostaje na 0,81. Cena: cztery sekundy pierwszego filmu zajmują 2,3 zamiast 1,4 MB |
| Przesunięte kolory w pierwszym AVIF | plik nie mówił, jakim wzorem policzono kolory. ffmpeg 9 wpisuje "unknown" w dwóch z trzech pól nawet wtedy, gdy są podane jako opcje | pola ustawia łańcuch filtrów, a test czyta bajty. Samego przesunięcia nie udało się powtórzyć z ffmpeg 9, Pillow i Chrome zgadły dobrze |
| Za krótkie filmy | w pierwszym nagłówku każdy klip było widać przez 2,25 s | `check` ostrzega poniżej trzech sekund i wtedy, gdy tekst nie zdąży się napisać |
| Nagłówki z pustymi kwadratami | pikselowa czcionka nagłówków nie ma ł, ż ani cyrylicy | taki nagłówek dostaje Liberation Sans, a `check` wymienia litery, których nie ma żadna czcionka |
| Wciśnięty przycisk, którego nie było widać w żadnym filmie | klatka przed kliknięciem kasowała nazwę przycisku, dobrze było tylko na pojedynczych obrazach | nazwa należy do jednego otwarcia okna. Test rysuje tę samą klatkę osobno i po innych |
| Komunikaty, które nikomu nie pomagają | jedna spacja za dużo dawała "expected <block end>, but found '<block mapping start>'" | `check` nazywa typowe pomyłki zwykłymi słowami: wcięcie, tabulator, cudzysłów, nawias, brak spacji |

## Ograniczenia

- Na telefonie film ma około 390 pikseli szerokości, a litery pulpitu szerokiego na 840 mają wtedy 5 pikseli wysokości. Dla czytelników z
  telefonem lepszy jest mniejszy pulpit, `size: [480, 320]` da się jeszcze przeczytać.
- Film nie ma dźwięku. Kursor tekstu miga mniej więcej raz na sekundę, poza tym nic nie miga. Opis w `alt` powinien mówić, co się dzieje.
- `--chroma 444` zachowuje kolor każdego piksela, ale wymaga rozszerzonego profilu AVIF, którego nie każdy program musi znać. Domyślne
  jest 4:2:0, czyli profil podstawowy.
- Pliki zostały odtworzone w Chrome 161 i odczytane przez Pillow. Firefox, Safari, Windows i macOS nie były sprawdzane.
- Filmy są wczytywane do pamięci w rozmiarze swojego okna: minuta w dużym oknie potrzebuje około 700 MB.
- Czcionki mają litery łacińskie, greckie i cyrylicę (terminal tylko łacińskie), nie mają chińskich, japońskich ani arabskich. `check`
  mówi o tym przed rysowaniem.

## Struktura

```text
src/desktop95films/   theme, text, icons, canvas, widgets, contents,
                      scene, timeline, movie, footage, encode, cli
examples/             trzy pliki scen, film i zdjęcie (tools/make_media.py)
tests/                111 testów: komunikaty dla błędnych plików, piksele,
                      obrazy wzorcowe, wskaźnik, odczytane pliki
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
wszystkich. Rzeka i pomiary w przykładach są zmyślone, a krajobraz jest policzony z szumu.

Wygląd jest ogólny: szare okna i piksele, jakie w latach dziewięćdziesiątych miało wiele systemów. Nie ma tu logo, nazwy, dźwięku, ikony
ani obrazu żadnej firmy, a projekt nie ma z żadną z nich nic wspólnego.

Kod i ikony: [MIT](LICENSE). Czcionki: Liberation Sans, Liberation Mono, VT323 i Jersey 10, wszystkie na licencji SIL Open Font License,
jej teksty leżą obok nich w [`fonts/`](src/desktop95films/fonts). Filmy zrobione tym programem należą do ich autora.

Oleh Kropyva, Lublin, mail@kropyva.com
