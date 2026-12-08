# Wyniki na KITTI (dobra pogoda)

Stan na 14 listopada 2026. To pierwszy wynik liczbowy projektu: jak bardzo każda metoda myli się w dobrej pogodzie,
zanim cokolwiek dostroimy. Liczby powtarza polecenie `.venv/bin/python scripts/evaluate.py kitti val 100`.
To podsumowanie etapów 1 i 2 z planu (gałąź `kitti-eval`).

*Aktualizacja (8 grudnia): od etapu 5 obraz trafia do sieci we wspólnej postaci, więc to polecenie daje dziś dla M2
11,2% zamiast 11,5% (w przedziałach 20–40 m i ponad 40 m: 11,4% i 11,7%). Aktualne tabele, także z UniDepth V2
i Depth Pro, są w [sprawozdaniu 2](raport912/Sprawozdanie%202.md), rozdział 8.1.*

## Dane i zasady

- 200 klatek z KITTI 3D Object: 100 z listy treningowej i 100 z walidacyjnej (popularny podział 3712/3769, w którym
  obie części pochodzą z różnych nagrań).
- Ustawienia metod wybraliśmy na 100 klatkach treningowych. 100 klatek walidacyjnych użyliśmy raz, do tabeli niżej.
- Prawdziwa odległość to najbliższa ściana ramki 3D. Ramkę YOLO łączymy z etykietą, gdy pokrywają się co najmniej
  w połowie (IoU ≥ 0,5).
- W głównej tabeli nie ma aut, które w ponad 30% leżą poza obrazem. Ich najbliższa ściana jest poza kadrem, więc
  żadna metoda nie może jej zobaczyć.
- Próbka jest mała. To pierwsze rozeznanie, a liczbę klatek zwiększymy, gdy będzie to potrzebne.

## Błąd na 100 klatkach walidacyjnych

AbsRel to średnia z |oszacowanie − prawda| / prawda. W nawiasie błąd ze znakiem: plus oznacza, że metoda pokazuje
za daleko.

| Odległość | Aut | YOLO znalazł | M1 droga | M1 wysokość | M2 sieć | M3 LiDAR |
| --- | --- | --- | --- | --- | --- | --- |
| 0–20 m | 121 | 92% | 10,3% (+3,7) | 11,7% (+8,0) | 10,8% (+6,6) | 3,6% (+2,0) |
| 20–40 m | 143 | 89% | 21,5% (+5,1) | 8,3% (+2,8) | 12,0% (+5,1) | 3,6% (−1,7) |
| ponad 40 m | 80 | 85% | 19,6% (−5,8) | 7,6% (+0,4) | 11,6% (+2,4) | 2,3% (−1,5) |
| wszystkie | 344 | 89% | 17,0% (+2,2) | 9,4% (+4,2) | 11,5% (+5,0) | 3,3% (−0,3) |

Pozostałe miary dla wszystkich odległości:

| Miara | M1 droga | M1 wysokość | M2 sieć | M3 LiDAR |
| --- | --- | --- | --- | --- |
| RMSE | 9,4 m | 3,5 m | 5,3 m | 2,8 m |
| Auta z błędem poniżej 10% | 43% | 67% | 56% | 91% |
| δ < 1,25 | 75% | 94% | 89% | 96% |
| Klatki na sekundę (laptop, razem z YOLO) | 19 | 19 | 3 | 18 |

Na części treningowej (417 aut) wyszło podobnie: 14,7%, 8,8%, 11,6% i 3,7%.

## Co z tego wynika

- **LiDAR jest najdokładniejszy** na każdym dystansie. Etykiety 3D powstały z pomocą tego samego LiDAR-u, więc to wynik
  oczekiwany, a nie zaskoczenie. Powyżej 40 m LiDAR dał wynik dla 60 z 68 znalezionych aut: w pozostałych ośmiu
  w środek ramki trafiły mniej niż 3 punkty.
- **M1 wysokość jest stabilna** (8–12%) i nie psuje się z odległością.
- **M1 droga jest dobra blisko i dwa razy gorsza powyżej 20 m.** Daleko jeden piksel to kilka metrów, a droga nie jest
  idealnie płaska.
- **Sieć głębi bez dostrajania** myli się o 11–12% na każdym dystansie i lekko zawyża.
- **YOLO** znajduje około 89% oznaczonych aut.

## Inne podzbiory aut

| Podzbiór (wszystkie odległości) | Aut | M1 droga | M1 wysokość | M2 sieć | M3 LiDAR |
| --- | --- | --- | --- | --- | --- |
| Główna tabela: najwyżej 30% poza obrazem | 344 | 17,0% | 9,4% | 11,5% | 3,3% |
| „Moderate” jak w KITTI: dodatkowo najwyżej częściowo zasłonięte i ramka od 25 px | 226 | 16,2% | 8,7% | 11,0% | 2,3% |
| Wszystkie oznaczone, także ucięte przez krawędź | 384 | 45,0% | 38,6% | 30,3% | 28,0% |

Ostatni wiersz pokazuje, dlaczego ucięte auta są osobno: nawet LiDAR ma tam 28% błędu, bo mierzy widoczną część auta,
a etykieta podaje ścianę, której na zdjęciu nie ma.

## Jak wybraliśmy ustawienia (100 klatek treningowych, 351 dopasowanych aut)

| Metoda | Sprawdzone warianty | AbsRel | Wybór |
| --- | --- | --- | --- |
| M1 droga | bez ograniczenia; ograniczenie do 80 m | 24,0%; 14,7% | ograniczenie do 80 m |
| M1 wysokość | auto 1,52 m i ciężarówka 2,6 m; trzy inne zestawy | 8,8%; od 8,9% do 11,3% | bez zmian |
| M2 sieć | mediana ze środkowych 20%, 40%, 60%, 80%, 100% ramki | od 11,6% do 12,3% | 40%, bez zmian |
| M3 LiDAR | mediana z 40%; z 60%; z całej ramki; 10. percentyl z 40% | 3,7%; 3,8%; 5,8%; 5,5% | mediana z 40%, bez zmian |

- **M1 droga** bez ograniczenia podawała dla kilku dalekich aut absurdalne wartości (1478 m zamiast 65 m), bo dół ramki
  leżał prawie na linii horyzontu. Ograniczenie do 80 m to zasięg sieci głębi, więc obie metody mają ten sam zakres.
- **M3 LiDAR:** niski percentyl jest dokładniejszy dla typowego auta, ale częściej łapie słup albo inne auto stojące
  przed mierzonym, więc średni błąd rośnie.
- Pozostałe ustawienia okazały się już dobre. Różnice między wariantami M2 są mniejsze niż rozrzut między próbkami.
