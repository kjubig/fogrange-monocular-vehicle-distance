# Etap 6: warianty A, B i C

Stan na 16 listopada 2026. Gałąź `variants-abc`. Krok 6 z [planu implementacji](Plan%20implementacji.md), bez części
na STF, która czeka na dostęp do zbioru.

*Aktualizacja (8 grudnia): część na STF jest zrobiona, wyniki są w [sprawozdaniu 2](raport912/Sprawozdanie%202.md), rozdział 8.4.*

## Cel

Dostroić sieć głębi na większym wycinku SHIFT w dwóch wersjach (B: dobra pogoda, C: mgła i deszcz) i porównać je
z gotową siecią (A) na walidacji SHIFT i na KITTI.

## Wynik w skrócie

- **We mgle pomaga dopiero trening na złej pogodzie.** Błąd odległości do aut na SHIFT we mgle: A 33,7%, B 27,4%,
  C 15,5%. B i C uczyły się tak samo długo i na tylu samo klatkach, różniły się pogodą w danych.
- **W deszczu i w dobrej pogodzie B i C są równie dobre** (12–13%) i oba dużo lepsze od A (18% i 33%). Tu pomaga
  samo oswojenie sieci z obrazami SHIFT, a nie pogoda w danych.
- **Na prawdziwych zdjęciach w dobrej pogodzie (KITTI) dostrojenie nic nie zepsuło:** A 11,2%, B 12,6%, C 11,9%.
  Różnice mieszczą się w rozrzucie próby.
- Wszystko powyżej to dane z symulatora i mała próba (6 sekwencji mgły). Czy C pomaga w prawdziwej mgle, pokaże
  dopiero STF.

## Co zrobiliśmy

```bash
.venv/bin/python scripts/fetch_shift.py 24
```

```bash
.venv/bin/python scripts/check_shift.py
```

```bash
.venv/bin/python scripts/finetune.py B 1000
```

```bash
.venv/bin/python scripts/finetune.py C 1000
```

```bash
.venv/bin/python scripts/evaluate.py shift val 600 C
```

```bash
.venv/bin/python scripts/evaluate.py kitti val 100 C
```

```bash
.venv/bin/python scripts/compare_variants.py shift val
```

Ocenę (`evaluate.py`) uruchamiamy osobno dla A, B i C, a porównanie (`compare_variants.py`) osobno dla `shift`
i `kitti`.

## Dane

Trzy razy więcej niż w próbie z etapu 5: 24 sekwencje na listę, po 25 klatek z sekwencji. Razem 1,4 GB.

| Lista | Sekwencje | Klatki | Do czego |
| --- | --- | --- | --- |
| `B.txt` | 24 w dobrej pogodzie | 600 | trening B |
| `C.txt` | 12 we mgle, 12 w deszczu | 600 | trening C |
| `holdout.txt` | 12 w dobrej pogodzie, 6 we mgle, 6 w deszczu | 600 | śledzenie treningu (gęsta głębia) |
| `val.txt` | 12 w dobrej pogodzie, 6 we mgle, 6 w deszczu | 600 | odległość do aut (etykiety 3D) |

Wszystkie 2400 klatek dało się wczytać.

## Trening

Oba warianty: 1000 kroków po 4 obrazy, czyli każda klatka treningowa była użyta średnio około 7 razy. Reszta ustawień
jak w etapie 5. Jeden wariant uczy się na laptopie około 45 minut.

Błąd gęstej głębi na klatkach `holdout` (AbsRel po pikselach do 80 m, 100 klatek):

| Krok | B: dobra | B: deszcz | B: mgła | C: dobra | C: deszcz | C: mgła |
| --- | --- | --- | --- | --- | --- | --- |
| 0 (gotowa sieć) | 19,1% | 22,3% | 19,2% | 19,1% | 22,3% | 19,2% |
| 200 | 14,6% | 13,8% | 24,8% | 15,8% | 14,8% | 18,5% |
| 400 | 14,6% | 14,8% | 24,0% | 13,1% | 13,9% | 14,7% |
| 600 | 12,3% | 12,8% | 19,7% | 13,3% | 13,1% | 14,6% |
| 800 | 11,7% | 13,2% | 18,9% | 12,2% | 12,7% | 15,3% |
| 1000 | 11,3% | 12,9% | 18,3% | 12,8% | 13,2% | 16,0% |

- B na początku pogarsza mgłę (z 19% do 25%) i dopiero potem wraca do poziomu gotowej sieci.
- C poprawia mgłę do 15%. Po 600. kroku jego błąd we mgle lekko rośnie (z 14,6% do 16,0%). Bierzemy sieć z ostatniego
  kroku w obu wariantach, bez wybierania najlepszego momentu, żeby B i C były traktowane tak samo.

## Wyniki: odległość do aut

AbsRel sieci głębi (M2), w nawiasie błąd ze znakiem. Tylko auta znalezione przez YOLO i widoczne co najmniej w 70%.

### SHIFT, część walidacyjna (600 klatek)

| Pogoda | Odległość | Aut | A | B | C | M1 wysokość |
| --- | --- | --- | --- | --- | --- | --- |
| dobra | 0–20 m | 158 | 19,0% (+16) | 9,0% (+7) | 12,3% (+11) | 19,4% |
| dobra | 20–40 m | 150 | 13,2% (−5) | 11,7% (+3) | 11,4% (+2) | 12,5% |
| dobra | ponad 40 m | 179 | 22,3% (−10) | 14,6% (+1) | 12,7% (0) | 11,4% |
| dobra | wszystkie | 487 | 18,4% (0) | 11,9% (+4) | 12,2% (+4) | 14,4% |
| deszcz | 0–20 m | 44 | 23,0% (+10) | 17,6% (+10) | 14,9% (+11) | 8,8% |
| deszcz | 20–40 m | 64 | 24,9% (−22) | 10,7% (+5) | 10,8% (+4) | 14,5% |
| deszcz | ponad 40 m | 74 | 45,2% (−45) | 11,2% (−1) | 12,2% (−4) | 10,8% |
| deszcz | wszystkie | 182 | 32,7% (−24) | 12,6% (+4) | 12,3% (+2) | 11,6% |
| mgła | 0–20 m | 58 | 32,6% (+33) | 16,7% (+16) | 9,5% (+8) | 17,1% |
| mgła | 20–40 m | 62 | 39,2% (+39) | 38,8% (+39) | 20,6% (+20) | 14,3% |
| mgła | ponad 40 m | 19 | 18,9% (+15) | 22,6% (+22) | 17,4% (+14) | 23,2% |
| mgła | wszystkie | 139 | 33,7% (+33) | 27,4% (+27) | 15,5% (+14) | 16,7% |

![Warianty A, B i C na walidacji SHIFT](../results/shift/val_variants.png)

### KITTI, część walidacyjna (100 klatek, dobra pogoda)

| Odległość | Aut | A | B | C | M1 wysokość |
| --- | --- | --- | --- | --- | --- |
| 0–20 m | 111 | 10,8% (+6) | 9,8% (+4) | 8,9% (+1) | 11,7% |
| 20–40 m | 127 | 11,4% (+4) | 14,4% (+8) | 14,4% (+3) | 8,3% |
| ponad 40 m | 68 | 11,7% (+2) | 13,8% (+6) | 12,2% (+4) | 7,6% |
| wszystkie | 306 | 11,2% (+5) | 12,6% (+6) | 11,9% (+2) | 9,4% |

![Warianty A, B i C na KITTI](../results/kitti/val_variants.png)

### Na ile pewne są różnice

Auta z jednej sekwencji są do siebie podobne, więc liczba aut zawyża wielkość próby. Dlatego różnice sprawdziliśmy
losując ze zwracaniem całe sekwencje (dla KITTI całe klatki), 2000 razy. Przedział obejmuje 95% losowań. To było
jednorazowe wyliczenie, nie ma go w skryptach w repo.

| Porównanie (przedział 0–80 m) | Różnica AbsRel | Przedział 95% | Wniosek |
| --- | --- | --- | --- |
| SHIFT mgła, C − B | −11,9 p.p. | od −18,8 do −5,9 | C lepszy |
| SHIFT mgła, C − A | −18,2 p.p. | od −33,3 do −8,4 | C lepszy |
| SHIFT mgła, B − A | −6,3 p.p. | od −14,2 do −0,1 | B trochę lepszy, na granicy |
| SHIFT deszcz, C − B | −0,3 p.p. | od −1,3 do +0,4 | bez różnicy |
| SHIFT dobra pogoda, C − B | +0,3 p.p. | od −1,9 do +2,1 | bez różnicy |
| SHIFT dobra pogoda, B − A | −6,5 p.p. | od −11,0 do −3,4 | B lepszy |
| KITTI, B − A | +1,4 p.p. | od −0,1 do +2,8 | bez wyraźnej różnicy |
| KITTI, C − A | +0,7 p.p. | od −0,9 do +2,2 | bez różnicy |
| SHIFT mgła, C − M1 wysokość | −1,2 p.p. | od −6,1 do +2,6 | bez różnicy |

Mgła to tylko 6 sekwencji walidacyjnych, więc przedziały są szerokie, ale przewaga C nad B we mgle się w nich mieści
z zapasem.

## Co poszło nie tak i jak to poprawiliśmy

### Zasłonięte auta w etykietach SHIFT

Pierwsza ocena na 600 klatkach dała w dobrej pogodzie do 20 m błąd około 40% dla wszystkich metod, także dla geometrii.
W próbie z etapu 5 tego nie było.

Przyczyna: jedna sekwencja (`0976-b86e`) to postój w korku. Etykiety SHIFT obejmują też auta zasłonięte przez inne,
a ich ramka 2D otacza tylko widoczny kawałek. Auto stojące 8 m przed kamerą, z którego znad auta z przodu widać sam
dach, miało ramkę o wysokości 35 pikseli. YOLO wykrywało ten skrawek i każda metoda liczyła z niego 25–45 m. SHIFT nie
ma znacznika zasłonięcia (KITTI ma), a dotychczasowa reguła odrzucała tylko ramki dotykające krawędzi obrazu.

**Poprawka** (`load` w `scripts/check_shift.py`): rzutujemy pełną ramkę 3D na obraz i porównujemy z ramką z etykiety.
Jeśli widoczna ramka jest węższa albo niższa od pełnej o więcej niż 30%, auto nie wchodzi do tabeli głównej. To ta
sama granica 30%, którą na KITTI stosujemy dla aut uciętych przez krawędź obrazu. Dla aut w pełni widocznych obie
ramki zgadzają się co do kilku pikseli, co przy okazji potwierdza, że dobrze czytamy etykiety 3D.

| Dobra pogoda, 0–20 m | Przed poprawką | Po poprawce |
| --- | --- | --- |
| A | 40,7% | 19,0% |
| M1 wysokość | 32,3% | 19,4% |

Z 1537 oznaczonych aut do 80 m do tabeli głównej wchodzi teraz 1154. Wyniki z etapu 5 były liczone starą regułą, na
sekwencjach, w których ten kłopot prawie nie występował.

### Wyniki z etapu 5 nie przenoszą się wprost

W próbie (8 sekwencji) gotowa sieć miała w dobrej pogodzie 12,5%, teraz 18,4%. Inne sekwencje, inna reguła
widoczności. To pokazuje, jak bardzo wynik na kilku sekwencjach zależy od tego, które akurat wypadły.

## Dodatkowe obserwacje

- **YOLO we mgle nie widzi dalekich aut.** Powyżej 40 m znajduje 18% oznaczonych aut we mgle, 54% w dobrej pogodzie
  i 56% w deszczu. Wiersz „mgła, ponad 40 m” opiera się więc na 19 autach i mówi tylko o tych, które było widać.
- **Gotowa sieć myli się w dwie strony:** we mgle zawyża odległości (+33%), w deszczu zaniża (−24%, a powyżej 40 m
  aż −45%). Po dostrojeniu oba błędy maleją, mgła u C zostaje zawyżona o 14%.
- **Geometria z płaszczyzny drogi (M1 droga) wygrywa na SHIFT w każdej pogodzie** (9–13%), bo miasta w symulatorze są
  płaskie, a kamera idealnie pozioma. Na KITTI ta sama metoda miała 17%.
- **Bardzo bliskie auta:** auto 2,5 m przed kamerą wszystkie metody widzą trochę dalej. Dół ramki to zderzak, a nie
  miejsce styku kół z drogą, a sieć nie widziała w treningu tak bliskich aut.
- **Szybkość:** w tym przebiegu M2 liczył 1,8 klatki na sekundę na KITTI, w etapie 1 było 3,4. Nie sprawdzaliśmy,
  czy to wina wspólnej postaci obrazu, czy rozgrzanego laptopa. Do zmierzenia porządnie przy tabelach końcowych.

## Ograniczenia

- **Tylko symulator.** SHIFT jest i danymi treningowymi, i testem. Mgła w symulatorze to prosty filtr; prawdziwa
  może wyglądać inaczej. Główny test (STF) jest przed nami.
- **Mała próba:** 24 sekwencje na listę. Mgła i deszcz to po 6 sekwencji walidacyjnych.
- **B i C to różne sceny**, nie te same przejazdy w innej pogodzie. Różnica między nimi to pogoda i dobór scen razem.
- **C uczył się na mgle i deszczu pół na pół**, więc mgły widział o połowę mniej klatek niż B dobrej pogody.
- **Jeden przebieg na wariant**, jedno ziarno losowe, bez strojenia ustawień. Mała wersja sieci (24,8 mln parametrów).

## Odstępstwa od planu

- Te same co w [etapie 5](Etap%205%20-%20SHIFT%20i%20próbne%20dostrojenie.md): własna pętla treningu, trening lokalnie
  zamiast na Colabie, dziennik w CSV, wspólna postać obrazu.
- **Pełne dostrojenie to na razie 600 klatek i 1000 kroków**, a nie cały SHIFT. Zgodnie z zasadą dobierania liczby
  klatek na bieżąco: ta skala wystarczyła, żeby różnica między B i C była wyraźna. Jeśli na STF wynik będzie
  niejednoznaczny, pierwszym krokiem będzie więcej sekwencji mgły.
- **Widoczność aut w SHIFT liczona z ramki 3D** (opis wyżej), bo zbiór jej nie podaje.
- **Ocena na STF odłożona** do czasu uzyskania dostępu.

## Co dalej

Krok 4 i reszta kroku 6: po akceptacji rejestracji STF loader, tabele dobra kontra zła pogoda dla M1, M2 (A, B, C)
i M3. Wagi B i C leżą w `checkpoints/` (poza gitem) i są gotowe do tej oceny. *Aktualizacja (8 grudnia):
zrobione, sprawozdanie 2, rozdziały 6.3 i 8.4.*
