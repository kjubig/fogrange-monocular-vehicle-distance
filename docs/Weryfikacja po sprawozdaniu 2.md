# Weryfikacja implementacji po sprawozdaniu 2

Stan na 9 grudnia 2026 r., repozytorium w stanie 07bc9ff.

**Co sprawdzaliśmy.** Czy kod, dane i metody działają tak, jak opisuje sprawozdanie 2, i co z tego wynika dla
planu do 5.01 i 13.01. Treści sprawozdania nie oceniamy.

**Na czym:**

- wersja oddana: [PDF](raport912/Sprawozdanie%202%20-%20wersja%20oddana.pdf);
- wersja robocza z liczbami i ich źródłami: [Sprawozdanie 2.md](raport912/Sprawozdanie%202.md);
- lista zmian merytorycznych, które weszły do oddanej wersji podczas poprawek językowych (punkty A1–A8, B1–B32,
  C1–C9, D1–D11). Listę traktowaliśmy jak zbiór tropów: każde twierdzenie sprawdziliśmy osobno.

**Jak.** Wszystko liczyliśmy tylko do odczytu, na danych lokalnych (100 + 100 klatek KITTI, 400 klatek STF,
listy SHIFT). Ponownie uruchomiliśmy `scripts/bootstrap.py` dla `kitti val`, `stf test` i `shift val`. Pozostałe
liczby dały jednorazowe przeliczenia z plików `results/` i z danych. Liczenie trwało w sumie kilka minut, bez
ponownego liczenia sieci i bez zapisywania obrazów STF. Liczby, które mają zostać w dokumentach, dostaną własne
skrypty w repo ([plan v2](Plan%20implementacji%20v2.md), punkt 5.6).

**Czego nie potwierdziliśmy:** dwóch twierdzeń, które opierają się tylko na suplemencie STF, czyli znaczenia
poziomów zasłonięcia i tego, czy ramki oznaczano na LiDAR-ze z radarem (B3, B24). Suplementu nie udało się pobrać
narzędziem, więc trzeba go przeczytać ręcznie.

## W skrócie

- **Liczby się odtwarzają.**
  - A1 daje jedno polecenie: `bootstrap.py kitti val`.
  - Kontrast (B28) wychodzi w obu podawanych wersjach; różnią się tylko sposobem uśredniania.
  - Kalibracja STF z repozytorium autorów pasuje do naszych klatek.
  - Wspólna postać obrazu działa tak, jak ją opisujemy, z jedną nieścisłością: na KITTI dopełnia do 2,7% wejścia
    sieci, a nie „najwyżej 2%”.
- **Pięć poprawek kodu jest potrzebnych przed 5.01:**
  - UniDepth V2 i Depth Pro dostają na STF czarne brzegi obrazu;
  - `fetch_stf.py` po oczyszczeniu list przestanie zachowywać obecne klatki testu;
  - `evaluate.py` nie umie wziąć klatek KITTI 101–500;
  - `evaluate.py` nie liczy fałszywych wykryć;
  - czasy z dzienników nie nadają się do tabeli klatek na sekundę.
- **M1 droga na STF.** Prosta dopasowana do etykiet wyjaśnia wzrost błędu z odległością; zostaje stała różnica
  około 4 punktów. Płaszczyzna drogi z LiDAR-u ma jednak nachylenie trzy razy mniejsze niż etykiety, więc przyczyny
  nie znamy. Rozstrzygnie to diagnoza na części dev STF.
- **Gęsta mgła.** Wariant C jest tam istotnie gorszy od A (+2,2 punktu, przedział od +1,2 do +4,3). Dlatego
  powtórzenia douczania z innymi ziarnami to najważniejsze zadanie na 5.01.

## 1. Tabela

Status:

- **OK**;
- **problem**: trzeba poprawić;
- **decyzja**: rozstrzyga zespół.

Wpływ: na zadania do 5.01, do 13.01 albo brak.

| Nr | Status | Dowód | Wpływ | Działanie | Czas |
| --- | --- | --- | --- | --- | --- |
| A1 | OK | `bootstrap.py kitti val`: A − M1 wysokość = +1,9 punktu (od +0,3 do +3,5), 87 klatek, 306 aut (`bootstrap.py:26`; potrzebne są pliki B i C) | brak | Przy tej liczbie podawać polecenie | 5 min |
| A2 | decyzja | Oddana wersja zapowiada większe wersje sieci (rozdz. 2.3 i 4.3) i więcej klatek SHIFT (4.2). Plan v2, rozdz. 7, to odpuszcza, a `Etap 6 - warianty A B C.md:202–203` zapowiada „więcej sekwencji mgły” | 5.01 | Zostać przy planie v2. Większa sieć najwyżej jako UniDepth V2 w większej wersji, tylko do oceny na STF. W sprawozdaniu końcowym nazwać to odstępstwem od zapowiedzi | — |
| A3 | decyzja | Wysokości 1,52 / 2,6 / 3,2 m wpisano 12.11 w pierwszym commicie (223761f), przed wynikami na KITTI train (566ccad, 14.11). Średnie ze wszystkich etykiet KITTI: Car 1,53, Van 2,21, Truck 3,25 m. Klasy „autobus” KITTI nie ma, więc 3,2 m nie ma źródła w repo. AbsRel M1 wysokość na KITTI train (351 aut): obecne 8,84%, średnie z etykiet 1,53/2,2/3,4 8,94%, 1,52/2,2/3,2 8,72%, 1,53/3,4/3,4 10,60%. Zdanie „inne zestawy dawały większy błąd” jest więc prawdą dla trzech zestawów z `Wyniki KITTI.md:72`, nie dla każdego; różnice rzędu 0,1 punktu to szum | brak | Wartości zostają (metoda zamrożona). Opisywać je jako „przyjęte z góry i sprawdzone na KITTI train”. Dla 3,2 m podać źródło albo nazwać je przybliżeniem. Autobusów jest mało: 1 na train, 8 na val | 15 min |
| A4 | OK w oddanej wersji | W oddanej wersji jest już „po przeskalowaniu”. W `.md:162` zostało „po zmniejszeniu” (375 → 518 wierszy to powiększenie) | brak | Poprawić `.md` | 1 min |
| A5 | OK | `data/shift/depth` ma 24 sekwencje: wszystkie z `holdout.txt` i żadnej z `val.txt`. Douczanie śledzi błąd na holdout (`finetune.py:36`, `:79`) | brak | — | — |
| A6 | OK | SHIFT nie ma LiDAR-u, więc M3 tam nie ma (`results/shift/val_A.log`) | brak | — | — |
| A7 | decyzja | Do decyzji posłużyły KITTI val 1–100 i test STF (`.md:303–306`, `:738–741`). Do świeżych klatek KITTI potrzebna jest zmiana kodu: `fetch_kitti.py:62–70` bierze pierwsze count/2 klatek listy, a `evaluate.py:52` bierze `[:count]` bez przesunięcia. Większy test STF obejmie też nagrania, na których zapadła decyzja o czarnych brzegach | 5.01 | Przesunięcie początku listy w `evaluate.py`. Wynik STF podawać osobno dla nowych nagrań. Rozłączność części dev z testem po nagraniach sprawdzać skryptem | 2 h |
| A8 | OK, rysunek do poprawy | Wzór z `three_methods.py:60–62` to najmniejsza głębokość spośród narożników ramki 3D, czyli głębokość wzdłuż osi kamery. Konwencja kąta jest dobra także na SHIFT: auto z yaw +1,57 ma ze wzoru 19,03 m, a z mapy głębi 19,06 m; przy zamienionych osiach wyszłoby 20,32 m. Na rysunku 3 (`rysunki/obszar_ramki.png`) legenda nadal mówi „najbliższa ściana”. Skryptu rysunków w repo nie ma | 13.01 | Dodać `scripts/figures.py` i poprawić legendę | 1 h |
| B1 | problem | Próg 0,25 (`evaluate.py:113`). Fałszywych wykryć nikt nie liczy. Jest tylko jedna liczba „YOLO boxes without a label” na cały przebieg (`:131`, `:161`), bez podziału na pogodę, i to zawyżona. Etykiety są odcinane do 80 m przed dopasowaniem (`:109`), pojazdy STF z samą ramką 2D są tylko zliczane (`check_stf.py:50–51`), a KITTI `DontCare` nie jest wczytywane | 13.01 | Dopasowywać do wszystkich etykiet. Pojazdy ponad 80 m, z samą ramką 2D i `DontCare` liczyć jako „do pominięcia”. Podawać na pogodę fałszywe wykrycia na klatkę i precyzję | 0,5 dnia |
| B3 | częściowo | Na STF LiDAR i etykieta różnią się o 0,30–0,38 m (mediana, auta w pełni widoczne). „LiDAR + radar do 80 m” jest niepotwierdzone. Na SHIFT, na klatkach z `data/one_frame`, mapa głębi zgadza się ze wzorem do 0,03–0,9 m dla aut niezasłoniętych. Na SHIFT val tego nie sprawdzimy, bo nie ma tam map głębi | brak | Przeczytać suplement STF | 15 min |
| B4 | decyzja | Na SHIFT „ucięcie” obejmuje też zasłonięcie (`check_shift.py:46–47`), a na KITTI i STF tylko część poza obrazem (`evaluate.py:46`). W tabeli głównej STF mocno zasłonięte auta (occluded ≥ 2) to 34% w dobrej pogodzie, 17% w lekkiej i 17% w gęstej mgle oraz 33% w śniegu | 13.01 | Kryterium główne zostaje. Dodać wiersz kontrolny occluded ≤ 1 dla KITTI i STF, bo grupy pogody różnią się składem | 1 h |
| B5 | OK | Kalibracja z repo autorów (`fetch_stf.py:122–124`) pasuje do naszych klatek. Rzut ramek 3D na ramki 2D: mediana IoU 0,88, 10. percentyl 0,70 (1004 auta). Dach z LiDAR-u a dach z etykiety: −0,02 do +0,03 m do 40 m. Płaszczyzna drogi z LiDAR-u daje kamerę 1,24 m nad drogą (rozstęp 1,22–1,26), tyle co `CAMERA_HEIGHT` | brak | — | — |
| B10 | OK z poprawką | SHIFT: 1250 wierszy, pas 386–904, nic nie jest dopełniane. `finetune.py:53–64` używa tego samego `prepare` i wycina kwadraty 518 tylko w poziomie. KITTI (200 klatek): do 14 wierszy dopełnienia, czyli 0–2,7%. Oddana wersja („najwyżej 2%”) i `.md:176` („0–2%”) podają mniej | brak | Poprawić liczbę | 1 min |
| B11 | OK, problem obok | STF: 402 wiersze obrazu, 37 + 79 dopełnionych, czyli 22,4% wejścia, zgodnie z tekstem. **Nowe:** UniDepth V2 i Depth Pro pomijają `rows` (`depth_networks.py:64`, `:75`), więc na STF dostaną obraz z czarnymi brzegami | 5.01 | Dla obu sieci przycinać obraz do wierszy 33–978 i przesuwać c_y o 33 | 30 min |
| B13 | OK | Odwrotna głębia jest przeliczana przez szerokość / f_x oryginalnego obrazu (`depth_networks.py:79–83`). Tak samo robią `transformers` (`image_processing_depth_pro.py:108–109`) i kod autorów. Ściśnięcie do 1536×1536 nie zmienia tego stosunku | brak | — | — |
| B14 | decyzja | UniDepth działa na Macu, 0,24 s na klatkę na KITTI. Depth Pro około 2 s na klatkę. Na STF: UniDepth około 5 min na 400 klatek i 20 min na 2000, Depth Pro 15 i około 70 min. Odłożenie wynikało z harmonogramu | 5.01 | Liczyć dopiero po poprawce B11 | 0,5 h + 1,5 h liczenia |
| B15 | OK | M3 rzutuje pełną macierzą P (`three_methods.py:145`). Na KITTI P2[0,3] = 45,8; pominięcie przesuwałoby punkty o 2,3 piksela przy 20 m. Tekst upraszcza, kod jest dobry | brak | — | — |
| B16 | OK | Progi 10 (`check_kitti.py:52`) i 3 (`check_stf.py:79`) dotyczą tylko sprawdzenia danych; M3 wszędzie używa 3 (`three_methods.py:149`). Na STF z progiem 10 mediany wynoszą 0,26–0,38 m, z progiem 3 0,30–0,38 m | brak | Jedna wspólna stała, oba progi w wydruku | 15 min |
| B17 | OK | `bootstrap.py:29–36` losuje nagrania STF, sekwencje SHIFT i pojedyncze klatki KITTI. Ponowne uruchomienie daje te same liczby co `.md:645–648` | brak | Słowo „pewna” zamienić na „istotna” | — |
| B20 | OK | Mnożnik z mediany (1,014) zmienia AbsRel A na STF z 14,73% na 14,88%. Mnożnik najlepszy dla AbsRel (0,984) daje 14,67%. Najlepsze mnożniki w przedziałach: 0,85 (0–20 m), 0,96 (20–40 m), 1,12 (40–80 m). Poprawka log d = a + b · log d̂ dopasowana na samym teście daje 13,7% | 5.01 | Pisać „mnożnik z mediany”. D0 może dać najwyżej około 1 punktu | — |
| B22, B29, C5 | decyzja | Szczegóły niżej, w części „M1 droga na STF”. Oddana wersja zapowiada sprawdzenie, „dlaczego geometria oparta na położeniu auta na drodze zaniża odległości”, i podaje przyczynę: opadającą drogę albo pochyloną kamerę | 5.01 | Jedna diagnoza na części dev (plan v2, punkt 5.7) | 1 dzień |
| B24, D8 | OK, komentarz do poprawy | Odtworzone z `results/stf/test_A.csv`. Auta z occluded ≥ 2 to 78 / 94 / 74 / 90% pominiętych przez YOLO i 34 / 17 / 17 / 33% wszystkich. Poziom 3 nie zachowuje się jak „nieznany”: YOLO znajduje 2–22% takich aut, a z poziomu 2 50–63%. Żaden kod nie traktuje poziomu 3 osobno: „moderate” to occluded ≤ 1 (`evaluate.py:137`), a tabela główna zasłonięcia nie filtruje. Wyniki są więc dobre, zły jest tylko komentarz w `check_stf.py:55` | brak | Poprawić komentarz po przeczytaniu suplementu. Liczbę D8 wypisywać w `label_boxes.py` | 20 min |
| B28 | OK, dwa sposoby | Średnia po klatkach: STF z dobrej pogody do gęstej mgły −27% (0,374 → 0,271), SHIFT z dobrej pogody do mgły −48% (0,407 → 0,210); tak liczy `.md:679–680`. Mediana: −30% i −55%; podobnie liczyła pierwsza wersja planu v2 (32% i 54%). Odchylenie standardowe spada o 34% na STF i 35% na SHIFT. Skryptu nie ma | brak | Dodać `scripts/contrast.py` | 30 min |
| B30 | OK w oddanej wersji | Oddana wersja mówi „wymienimy klatki nocne i klatkę z dwiema pogodami”. W `.md:812` zostało „5 klatek”, a powinno być 9 (`.md:353–359`) | 5.01 | Poprawić `.md`. W `fetch_stf.py` zachować obecny test (rozdz. 2, punkt 2) | 1 min |
| B31 | decyzja | `bootstrap.py stf test`, gęsta mgła: C − A = +2,2 (od +1,2 do +4,3), C − B = −4,9, B − A = +7,0. Trzy nagrania dają 68% aut i pochodzą z dwóch dni. Przedział nie obejmuje losowości douczania. Oddana wersja: „nie daje wyraźnej przewagi nad wariantem A” | 5.01 | Najpierw ziarna, regułę ustalić z góry (plan v2, punkt 5.1). W sprawozdaniu końcowym napisać wprost, jak jest w gęstej mgle | 3 h liczenia |
| C1 | problem | Ta sama sieć A ma na KITTI val 734 ms na klatkę (`val_A.log`), a wariant C tej samej wielkości 279 ms (`val_C.log`); YOLO 50–130 ms. Plan wymaga klatek na sekundę w tabelach (`Plan implementacji.md:150–151`) | 13.01 | Osobny pomiar w jednym przebiegu (`scripts/speed.py`) | 2 h |
| inne | problem | Dzienniki zapisujemy ręcznie przekierowaniem: `val_A.csv` jest młodszy od `val_A.log`, choć liczby się zgadzają. `requirements.txt` nie ma wersji. Ścieżek bezwzględnych w kodzie nie ma, więc Colab wymaga tylko dowiązania `data/` i `checkpoints/`. UniDepth na CUDA może liczyć w fp16, a na Macu liczy w fp32 | 5.01 | `evaluate.py` sam zapisuje dziennik z hashem commita, urządzeniem i wersjami bibliotek; przypięte wersje | 2 h |

### M1 droga na STF (B22, B29, C5)

- **Prosta z etykiet się odtwarza:** dół auta jest na wysokości y = 1,21 + 0,0073 · z (1043 auta).
- **Porównanie z tabelą.** Uśredniona po autach w przedziałach prosta przewiduje −6 / −13 / −22,5%. Tabela, liczona
  na ramkach YOLO, ma −2 / −8 / −19%. Różnica jest więc stała, około 4 punktów. Zdanie „−25% przy 60 m wobec −18%
  w tabeli” wyolbrzymia ją, bo zestawia punkt przy 60 m ze średnią przedziału 40–80 m, która wynosi 54 m.
- **To nie wina YOLO.** M1 droga na ramkach z etykiet zaniża w przedziale 40–80 m o 19–25%, czyli tak samo.
- **Etykiety są spójne.** Dół ramek 2D pokrywa się z dołem rzutu ramek 3D (od −0,3 do −2,4 piksela).
- **Ale LiDAR pokazuje coś innego.** Płaszczyzna drogi z LiDAR-u w zasięgu 5–40 m ma nachylenie +0,0024 (0,14°,
  6 pikseli), a prosta z etykiet +0,0073. Czy dalej droga opada mocniej, czy dół ramek 3D leży pod drogą, trzeba
  sprawdzić na części dev.
- **Kalibracja jest spójna (B5)**, więc przyczyną nie jest jej niedokładność.

## 2. Poprawki do kodu (od najważniejszych)

1. **`depth_networks.py`: brzegi STF dla UniDepth V2 i Depth Pro.** Przyciąć obraz do `rows`, przesunąć `P[1, 2]`
   i wstawić wynik z NaN poza tymi wierszami, tak jak dla Depth Anything. Do tego test w `tests/`.
2. **`fetch_stf.py:126–135`: obecne 400 klatek musi zostać w nowym teście.** Dziś test to pierwsze 100 klatek na
   pogodę z listy potasowanej ziarnem 0. Gdy klatki nocne i te z dwiema pogodami wyrzucimy przed tasowaniem,
   zmieni się kolejność. Trzeba je więc wyrzucać po tasowaniu i dobierać następne klatki. Do tego:
   - kolumna z nagraniem i flaga „nowe nagranie” w liście klatek;
   - opcja budowania części dev ze sprawdzeniem rozłączności po nagraniach dla wszystkich list naraz.
3. **`finetune.py`: argument ziarna.** Dziś ziarno 0 jest na stałe (`:95–96`). Do tego osobne nazwy checkpointów
   i wpisy w `depth_networks.NETWORKS`.
4. **`evaluate.py`: przesunięcie początku listy** (`kitti_frames`), żeby policzyć KITTI val 101–500 po
   `fetch_kitti.py 1000`.
5. **`evaluate.py`: skuteczność wykrywania i fałszywe wykrycia na pogodę.** Do tego zapis ramek YOLO do pliku
   i wariant occluded ≤ 1.
6. **`scripts/speed.py`: pomiar szybkości w jednym przebiegu.** Z rozgrzewką, na tych samych klatkach, z medianą
   i nazwą urządzenia.
7. **`evaluate.py`: dziennik zapisywany przez skrypt.** Z hashem commita, urządzeniem i wersjami bibliotek. Do tego
   przypięte wersje w `requirements.txt`.
8. **Skrypty do liczb, które dziś nie mają polecenia:**
   - `scripts/contrast.py`;
   - `scripts/figures.py`: rysunki sprawozdania, z legendą „najbliższy punkt ramki 3D”;
   - liczba D8 w wydruku `label_boxes.py`.
9. **Drobne:**
   - komentarz w `check_stf.py:55`;
   - wspólna stała progu punktów LiDAR-u;
   - jedna funkcja do czytania głębi SHIFT: dziś `three_methods.py:102` dzieli przez 2²⁴, a `finetune.py:47` przez
     2²⁴ − 1.

## 3. Błędy faktów

**W oddanej wersji (PDF).** Tej wersji już nie zmieniamy; poprawki trafią do sprawozdania końcowego.

- Rozdz. 2.3: dopełnienie na KITTI to do 2,7%, a nie „najwyżej 2%”.
- Rozdz. 2.2: zdanie „inne zestawy dawały większy błąd” jest prawdą tylko dla trzech sprawdzonych zestawów (A3).
- Rozdz. 3.2: „najlepszy taki mnożnik wynosi 1,01” to mnożnik z mediany. Mnożnik najlepszy dla AbsRel wynosi
  0,98, a wniosek się nie zmienia (B20).
- Rozdz. 4.1: „nie daje wyraźnej przewagi” jest za łagodne, bo w gęstej mgle C jest istotnie gorszy od A (B31).
  Wyniki B i C pokażemy w terminie, więc wystarczy to napisać wtedy.

**W `docs/raport912/Sprawozdanie 2.md`** (wersja robocza, do poprawienia przy porządkach):

| Wiersz | Jest | Powinno być |
| --- | --- | --- |
| 162 | „po zmniejszeniu do wysokości 518 pikseli” | „po przeskalowaniu do wysokości 518 pikseli” |
| 176 | „na KITTI 0–2%” | „na KITTI 0–3%” |
| 602–604 | „sama ta prosta przewiduje przy 60 m około −25%, więcej niż −18% w tabeli, więc nie wyjaśnia wszystkiego” | „Uśredniona po autach w przedziałach prosta przewiduje −6, −13 i −22,5%, a tabela ma −2, −8 i −19%: wyjaśnia wzrost błędu z odległością, zostaje stała różnica około 4 punktów. Płaszczyzna drogi z LiDAR-u do 40 m ma jednak tylko 0,14° nachylenia.” |
| 705 | „mocno zasłonięte (ponad 40%)” | zostawić dopiero po sprawdzeniu w suplemencie STF |
| 812 | „Wymiana 5 klatek” | „Wymiana 9 klatek” |

## 4. Ryzyka poza kodem

- **Warunki STF**, plik `terms_of_use.txt` w repozytorium autorów:
  - dane tylko do badań i nauczania;
  - w każdej publikacji z wynikami na STF trzeba cytować artykuł Bijelic i in. (CVPR 2020);
  - na publikowanych zdjęciach osoby i tablice rejestracyjne muszą być nierozpoznawalne;
  - nie wolno przekazywać danych osobom trzecim. Licencja jest imienna.

  Wynikają z tego trzy rzeczy:
  - nic z STF poza wykresami i liczbami nie trafia do repozytorium;
  - wspólny folder z danymi jest dostępny tylko dla zespołu;
  - historię gita trzeba uporządkować tak, żeby nie było w niej obrazów STF bez zamazania (decyzja w punkcie 5.1).
- **UniDepth V2.** Kod jest na licencji CC BY-NC 4.0, czyli tylko do użytku niekomercyjnego i z podaniem autorów.
  Repozytorium nie zawiera ani kodu, ani wag UniDepth, bo instalujemy go z commita autorów. Licencji wag nie
  znaleźliśmy na karcie modelu, a README:134 podaje CC BY-NC 4.0 także dla wag; to trzeba sprawdzić.
- **KITTI i SHIFT** (CC BY-NC-SA): rysunki z ich klatkami w repozytorium muszą mieć podane źródło, a README to
  podaje.

## 5. Pytania do zespołu

1. **Historia gita.** Czy porządkujemy ją (rozdz. 4), kiedy i kto to robi? Trzeba przepisać historię
   i wymusić wypchnięcie. Do tego dochodzą prośba do wsparcia GitHuba o usunięcie starych odniesień PR i nowe
   klony u obu z nas. Do czasu przepisania można przełączyć repozytorium na prywatne.
2. **Rejestracja w STF.** Czy każdy z nas ma własną? Jeśli nie, dane STF pobiera każdy sam, przez `fetch_stf.py`
   ze swoim kluczem, zamiast brać je ze wspólnego folderu.
3. **Większe sieci i więcej danych SHIFT (A2).** Czy zostajemy przy planie v2, rozdz. 7, i odpuszczamy?
4. **Reguła dla ziaren (B31).** Czy przyjmujemy z góry regułę z planu v2, punkt 5.1?
5. **3,2 m dla autobusu (A3).** Czy znamy źródło tej wartości?
6. **Suplement STF.** Kto przeczyta w nim definicję poziomów zasłonięcia i sposób oznaczania ramek?
7. **Licencja wag UniDepth V2 Small.** Kto sprawdzi kartę modelu `lpiccinelli/unidepth-v2-vits14`?
8. **Klatki na sekundę.** Czy prowadząca chce je z laptopa, czy z Colaba (GPU)? Czy zgadza się na wariant D jako
   rozszerzenie?
