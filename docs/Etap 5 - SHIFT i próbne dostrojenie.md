# Etap 5: dane SHIFT i próbne dostrojenie

Stan na 16 listopada 2026. Gałąź `shift-finetune`. Krok 5 z [planu implementacji](Plan%20implementacji.md).

## Cel

Przygotować dane SHIFT do dostrajania i sprawdzić na małej próbce, czy cały tor działa: pobranie danych, trening,
ocena na SHIFT i na KITTI.

## Co zrobiliśmy

| Skrypt | Co robi |
| --- | --- |
| `scripts/fetch_shift.py` | Pobiera wycinek SHIFT (dzień, kamera z przodu) i zapisuje cztery listy klatek. |
| `scripts/check_shift.py` | Sprawdza pobrane klatki i rysuje kilka z nich do obejrzenia. |
| `scripts/finetune.py` | Dostraja Depth Anything V2 Metric na liście B albo C. |
| `scripts/evaluate.py` | Dawny `evaluate_kitti.py`, teraz dla KITTI i SHIFT, z wynikami osobno dla każdej pogody. |
| `scripts/compare_variants.py` | Zestawia warianty A, B i C w tabeli i na wykresie. |

Polecenia, w tej kolejności:

```bash
.venv/bin/python scripts/fetch_shift.py 8
```

```bash
.venv/bin/python scripts/check_shift.py
```

```bash
.venv/bin/python scripts/finetune.py C 200
```

```bash
.venv/bin/python scripts/evaluate.py shift val 200 C
```

```bash
.venv/bin/python scripts/compare_variants.py shift val
```

## Dane

Bierzemy tylko sekwencje dzienne. Pogodę dzielimy na trzy grupy: dobra (bezchmurnie i chmury), deszcz, mgła.
Z każdej sekwencji bierzemy co dwudziestą klatkę, czyli 25 klatek, po jednej na dwie sekundy jazdy.

| Lista | Skąd | Zawartość | W próbie |
| --- | --- | --- | --- |
| `B.txt` | część treningowa SHIFT | dobra pogoda: obraz i mapa głębi | 8 sekwencji, 200 klatek |
| `C.txt` | część treningowa SHIFT | pół na pół mgła i deszcz: obraz i mapa głębi | 8 sekwencji, 200 klatek |
| `holdout.txt` | część treningowa SHIFT, inne sekwencje | wszystkie trzy pogody: obraz i mapa głębi; do śledzenia treningu | 8 sekwencji, 200 klatek |
| `val.txt` | część walidacyjna SHIFT | wszystkie trzy pogody: obraz i etykiety 3D; do pomiaru odległości do aut | 8 sekwencji, 200 klatek |

Całość zajmuje 0,6 GB. Sprawdzenie: wszystkie 800 klatek dało się wczytać, mapy głębi pokrywają się z obrazami,
a ramki z etykiet otaczają auta. W klatkach `val` jest 588 oznaczonych aut do 80 m.

## Co poszło nie tak i jak to poprawiliśmy

### 1. Sieć uczy się kamery, nie tylko głębi

Pierwsza próba: obrazy podawane tak, jak robi to biblioteka (wysokość 518 pikseli, bez względu na kamerę).

| Pomiar (odległość do aut, AbsRel) | Wynik |
| --- | --- |
| Gotowa sieć (A) na SHIFT, dobra pogoda | 61%, zawyża wszystko mniej więcej dwukrotnie |
| Gotowa sieć (A) na SHIFT, mgła | 135% |
| Sieć po próbnym dostrojeniu na SHIFT, mierzona na KITTI | 43% zamiast 11%, zaniża o połowę |

Depth Anything nie dostaje parametrów kamery. Uczy się, jak duże są rzeczy w danej odległości, dla kamery, którą
widziała w treningu. Kamera SHIFT ma dużo szerszy kąt widzenia niż KITTI, więc gotowa sieć myli się na SHIFT,
a po dostrojeniu na SHIFT myli się na KITTI. Plan przewidywał ten kłopot i proponował wyrównanie skali po fakcie.
To nie wystarcza: błąd zależy od odległości i jednym mnożnikiem nie da się go usunąć.

**Poprawka:** przed podaniem do sieci każdy obraz skalujemy tak, żeby jego ogniskowa wynosiła 1000 pikseli. Taką
ogniskową miały obrazy, na których uczono gotową sieć (klatki podobne do KITTI przy wysokości 518 pikseli).

### 2. Sieć korzysta też z położenia w pionie

Sama wspólna ogniskowa nie wystarczyła. Po przeskalowaniu obraz SHIFT jest dużo wyższy niż 518 pikseli, więc
podawaliśmy sieci pas o wysokości 742 pikseli. Wynik: dostrajanie przestało cokolwiek poprawiać, choć błąd treningowy
spadał.

| Pomiar gęstej głębi (AbsRel po pikselach), sieć po próbnym dostrojeniu | Wynik |
| --- | --- |
| Na wycinkach 518×518, takich jak w treningu | 7% |
| Na pasie o wysokości 742 pikseli, te same klatki | 30% |

Sieć uczono wyłącznie na obrazach o wysokości 518 pikseli, w których horyzont jest zawsze w tym samym miejscu.
Nauczyła się więc, że dół obrazu jest blisko, a okolice horyzontu daleko. W wyższym pasie te same miejsca wypadają
gdzie indziej i sieć zawyża.

**Poprawka:** obraz po przeskalowaniu przycinamy (albo dopełniamy) do 518 wierszy tak, żeby horyzont wypadał
w 239. wierszu, czyli tam, gdzie w klatkach KITTI. Robi to jedna funkcja `prepare` w `scripts/depth_networks.py`,
używana i w treningu, i w ocenie.

### Co daje poprawka

Gotowa sieć (A), odległość do aut, AbsRel:

| Zbiór | Bez poprawki | Ze wspólną postacią obrazu |
| --- | --- | --- |
| KITTI, dobra pogoda | 11,5% | 11,2% |
| SHIFT, dobra pogoda | 60,8% | 12,5% |
| SHIFT, deszcz | 91,4% | 19,5% |
| SHIFT, mgła | 135,4% | 39,9% |

Na KITTI nic się nie zmienia, bo to już była „domowa” kamera sieci. Na SHIFT w dobrej pogodzie sieć jest teraz tak
samo dobra jak na KITTI, a różnice między pogodami pokazują sam wpływ pogody: deszcz podnosi błąd półtora raza,
mgła trzykrotnie.

Trzeci, drobny błąd: archiwum wideo zaczyna się od wpisu katalogu, który skrypt pobierania wziął za koniec archiwum.
Poprawione.

## Wynik próby (200 klatek na wariant, 200 kroków treningu)

Błąd gęstej głębi na klatkach `holdout` w trakcie treningu (AbsRel po pikselach do 80 m):

| | Dobra pogoda | Deszcz | Mgła |
| --- | --- | --- | --- |
| Przed treningiem (A) | 18,2% | 21,4% | 23,3% |
| B po 200 krokach | 11,4% | 15,2% | 24,7% |
| C po 200 krokach | 14,1% | 16,4% | 18,3% |

Odległość do aut, AbsRel (w nawiasie błąd ze znakiem), przedział 0–80 m:

| Zbiór i pogoda | Aut | A | B | C | M1 wysokość |
| --- | --- | --- | --- | --- | --- |
| SHIFT, dobra pogoda | 225 | 12,5% (−4) | 11,8% (+1) | 11,6% (+6) | 11,7% |
| SHIFT, deszcz | 58 | 19,5% (+7) | 18,6% (+15) | 19,0% (+17) | 8,7% |
| SHIFT, mgła | 68 | 39,9% (+39) | 38,2% (+38) | 23,1% (+22) | 14,3% |
| KITTI, dobra pogoda | 306 | 11,2% (+5) | 15,6% (+13) | 14,7% (+9) | 9,4% |

## Wnioski z próby

- **Tor działa od początku do końca**, na laptopie: 200 kroków treningu to około 5 minut.
- **We mgle pomaga dopiero trening na złej pogodzie.** C zmniejsza błąd z 40% do 23%. B, uczony tyle samo, ale na
  dobrej pogodzie, zostaje przy 38%. To wzór, którego szuka projekt, na razie na danych z symulatora.
- **W deszczu dostrojenie nie pomaga**, a w dobrej pogodzie niewiele zmienia.
- **Na prawdziwych zdjęciach (KITTI) oba warianty są trochę gorsze** niż gotowa sieć: 15–16% wobec 11%. Trzeba
  sprawdzić, czy przy większej liczbie klatek to zostaje.
- Próbka jest mała (8 sekwencji na listę, kilkadziesiąt aut w deszczu i mgle), więc to wskazówki, nie wyniki.
- Geometria (M1 wysokość) nie odczuwa pogody i we mgle nadal wygrywa z siecią.

## Odstępstwa od planu

- **Wspólna postać obrazu** (ogniskowa i położenie horyzontu) zamiast samego wyrównania skali po fakcie. Wyrównanie
  skali zostało jako dodatkowy wiersz `m2_scaled` w tabelach: jeden mnożnik na cały przebieg, a nie osobny na obraz,
  bo na jednym obrazie jest zwykle za mało aut.
- **Własna, krótka pętla treningu** na wersji sieci z biblioteki `transformers` zamiast kodu `metric_depth` autorów.
  Przepis jest ten sam: wycinki 518×518, odbicia lustrzane, strata SiLog z maską pikseli, AdamW z krokiem 5e-6
  dla szkieletu i 5e-5 dla reszty, malejącym do zera.
- **Trening lokalnie, nie na Colabie.** Mała wersja sieci uczy się na laptopie wystarczająco szybko. Skrypty działają
  też na Colabie, gdyby dane urosły.
- **Dziennik treningu w pliku CSV** (`results/shift/finetune_<wariant>.csv`) zamiast Weights & Biases.
- **Walidacja SHIFT z dwóch źródeł.** Kopia zbioru nie ma głębi dla części walidacyjnej, więc trening śledzimy na
  odłożonych sekwencjach części treningowej (`holdout`), a odległości do aut mierzymy na prawdziwej części
  walidacyjnej, która ma etykiety 3D.
- **SHIFT nie mówi, czy auto jest ucięte albo zasłonięte.** Za ucięte uznajemy auto, którego ramka dotyka krawędzi
  obrazu. W [etapie 6](Etap%206%20-%20warianty%20A%20B%20C.md) ta reguła okazała się za słaba i została zastąpiona.
- Skrypt na pojedynczych klatkach (`three_methods.py`) nadal podaje sieci obraz po staremu. Jego wyniki w README
  pokazują więc sieć bez wspólnej postaci obrazu.

## Co dalej

Etap 6: więcej danych i dłuższy trening wariantów B i C, potem porównanie A, B i C na SHIFT i KITTI.
