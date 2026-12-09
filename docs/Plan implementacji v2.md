# Plan implementacji, wersja 2 (propozycja)

**Stan:** 9 grudnia 2026 r., po oddaniu sprawozdania 2.

**Status.** To propozycja **obok** [obecnego planu](Plan%20implementacji.md), nie w jego miejsce. Oba plany
połączymy przy najbliższych porządkach.

**Skąd się wzięła.** Pierwszą wersję napisaliśmy 7 grudnia, po niezależnej weryfikacji kodu, danych i wyników.
Tę wersję uzupełniliśmy 9 grudnia o wnioski z
[weryfikacji po sprawozdaniu 2](Weryfikacja%20po%20sprawozdaniu%202.md).

**Terminy:** etap 5.01, prezentacja końcowa 13.01.

**W skrócie.**

- **Rdzeń projektu jest zrobiony i liczy się poprawnie.** Tabele sprawozdania odtwarzają się z plików CSV, a KITTI
  i SHIFT także z kodu, bit w bit.
- **Wynik główny jest uczciwy:** douczanie na symulowanej mgle nie pomaga na prawdziwej mgle. W gęstej mgle wariant
  C jest nawet istotnie gorszy od A. Wolno go bronić jako wynik negatywny, ale najpierw musi przetrwać powtórzenia
  douczania.
- **Przed 5.01 trzeba:**
  - powtórzyć douczanie z innymi ziarnami;
  - oczyścić i powiększyć test STF tak, żeby obecne klatki w nim zostały;
  - dołożyć świeże klatki KITTI;
  - policzyć UniDepth V2 i Depth Pro na STF, po poprawce czarnych brzegów;
  - zrobić diagnozę błędu zależnego od odległości na klatkach STF spoza testu.
- **Na 13.01 dochodzą:** fałszywe wykrycia, osobny pomiar szybkości, film i README.

## 1. Co pokazały weryfikacje

### 1.1 Co jest dobrze (sprawdzone na danych)

- **Metody i ocena zgadzają się z opisem:**
  - wzory M1 (droga i wysokość);
  - M2: mediana ze środkowych 40% ramki i wspólna postać obrazu;
  - M3;
  - prawdziwa odległość: głębokość najbliższego punktu ramki 3D wzdłuż osi kamery;
  - dopasowanie IoU ≥ 0,5 algorytmem węgierskim, przedziały i miary.

  Testy przechodzą, CI na GitHubie jest zielone.
- **Etykiety STF mają konwencję KITTI.** Rzut ramek 3D pokrywa się z ramkami 2D (mediana IoU 0,88–0,89; przy
  obrocie zamienionym o 90° tylko 0,46). Ta sama konwencja działa na SHIFT.
- **Kalibracja STF z repozytorium autorów pasuje do naszych klatek.**
  - LiDAR i etykieta różnią się o 0,30–0,38 m (mediana).
  - Dach auta z LiDAR-u i z etykiety zgadza się do 3 cm, do 40 m.
  - Płaszczyzna drogi z LiDAR-u daje kamerę 1,24 m nad drogą, tyle co w kodzie.
- **Wspólna postać obrazu.** Na SHIFT, czyli przy douczaniu, nic nie jest dopełniane. Na KITTI dopełnia się do 2,7%
  wejścia, a na STF 22%.
- **Liczby się odtwarzają.**
  - Ponowne przeliczenie z kodu KITTI (A, B, C) i SHIFT (A, B, C) daje identyczne CSV.
  - STF różni się od plików Pawła w 12 z 1135 dopasowań YOLO (inny komputer), co zmienia wyniki najwyżej
    o 0,4 punktu.
  - Bootstrap (`scripts/bootstrap.py`) odtwarza przedziały ze sprawozdania.
- **Warianty B i C są porównywalne:**
  - ten sam model startowy, te same ustawienia i ziarno;
  - po 600 klatek i 1000 kroków;
  - porównywalna pora dnia;
  - listy SHIFT B, C, holdout i val są rozłączne.
- **UniDepth V2 działa na Macu.** Na KITTI val ma błąd 6,9% i jest najdokładniejszą metodą bez LiDAR-u.

### 1.2 Co trzeba poprawić

| # | Problem | Dowód | Stan na 9.12 | Waga |
| --- | --- | --- | --- | --- |
| 1 | Obrazy STF bez zamazania w repozytorium | wcześniejsze zdjęcia z jednej klatki pokazywały pieszych | usunięte z gałęzi `main` 8.12; historia gita do decyzji (Weryfikacja, rozdz. 5) | wysoka |
| 2 | Wspólny folder z danymi dostępny szerzej niż dla zespołu | warunki STF zabraniają przekazywania danych osobom trzecim | do zrobienia od razu: dostęp tylko imienny | wysoka |
| 3 | Jeden przebieg douczania na wariant; przedziały nie obejmują losowości douczania | `finetune.py:95–96`; różnice C − B na STF to 2–5 punktów, a C − A ±2 | otwarte, punkt 5.1 | wysoka |
| 4 | Dane testowe użyte przy decyzjach | KITTI val (problem kamery, etap 5), test STF (czarne brzegi) | opisane w sprawozdaniu; świeże dane w punktach 5.3 i 5.4 | średnia |
| 5 | Listy STF mają klatki nocne i klatki z dwiema pogodami | lista `rain` dzieli klatki z innymi listami; u nas 9 z 400 klatek | opisane w sprawozdaniu; poprawka w punkcie 5.2 | średnia |
| 6 | Wnioski mocniejsze niż liczby | „B wyraźnie szkodzi”, „M1 wysokość najlepsza w śniegu” | poprawione w sprawozdaniu 2 | — |
| 7 | Brak skryptów do części liczb | bootstrap i ramki z etykiet | dodane `bootstrap.py` i `label_boxes.py`; brakuje skryptów kontrastu, rysunków i udziału zasłoniętych aut (punkt 5.6) | średnia |
| 8 | Błąd sieci zależny od odległości na STF bez wyjaśnienia | blisko +15–17%, daleko −12–16% w każdej pogodzie; jeden mnożnik nic nie daje (z mediany 1,01, najlepszy dla AbsRel 0,98) | otwarte, diagnoza w punkcie 5.7 | średnia |
| 9 | Druga sieć nie była liczona na STF | UniDepth V2 i Depth Pro tylko na KITTI | UniDepth na KITTI zrobiony 8.12; STF w punkcie 5.5 | średnia |
| 10 | M1 droga na STF zaniża daleko | dół aut z etykiet: y = 1,21 + 0,0073 · z m. Średnio w przedziałach to przewiduje −6 / −13 / −22,5%, tabela ma −2 / −8 / −19%: stała różnica około 4 punktów. Na ramkach z etykiet M1 droga zaniża tak samo, więc to nie wina YOLO. Płaszczyzna drogi z LiDAR-u (5–40 m) ma jednak tylko 0,14° nachylenia | otwarte, diagnoza w punkcie 5.7 | niska |
| 11 | Kryterium tabeli głównej różne w zbiorach | SHIFT odrzuca auta zasłonięte, KITTI i STF tylko ucięte; w STF mocno zasłonięte to 34% aut w dobrej pogodzie i 17% we mgle | opisane w sprawozdaniu; wiersz kontrolny w punkcie 6.1 | niska |
| 12 | Wersje bibliotek nieprzypięte, brak instrukcji dla Colaba | `requirements.txt` bez wersji; ścieżki są względne, więc na Colabie wystarczy dowiązać `data/` i `checkpoints/` | otwarte, punkt 5.6 | niska |
| 13 | README nieaktualne | — | poprawione 8.12 (STF, UniDepth, aktualne liczby) | — |
| 14 | Drobne niespójności w kodzie | dzielenie głębi SHIFT przez 2²⁴ i 2²⁴ − 1; legenda na `results/stf/test_variants.png` zasłania słupek; komentarz „3 unknown” w `check_stf.py:55` | otwarte, przy porządkach | kosmetyka |
| 15 | UniDepth V2 i Depth Pro dostałyby na STF czarne brzegi obrazu | `depth_networks.py:64`, `:75` pomijają `rows` | otwarte, przed punktem 5.5 | wysoka |
| 16 | Poprawka list STF zmieniłaby obecny test | `fetch_stf.py:126–135` tasuje listę po odfiltrowaniu, więc wyrzucenie klatek zmienia kolejność | otwarte, punkt 5.2 | wysoka |
| 17 | Nie da się policzyć świeżych klatek KITTI | `evaluate.py` bierze `[:count]` bez przesunięcia | otwarte, punkt 5.4 | średnia |
| 18 | Fałszywe wykrycia nie są liczone | jedna zawyżona liczba „YOLO boxes without a label” na przebieg | otwarte, punkt 6.2 | średnia |
| 19 | Klatki na sekundę z dzienników są niewiarygodne | ta sama sieć: 734 ms i 279 ms na klatkę w różnych przebiegach | otwarte, punkt 6.3 | średnia |

Dodatkowe fakty do interpretacji wyniku STF:

- **Mgła STF w dzień jest dla obrazu dużo słabsza niż mgła w SHIFT.** Kontrast to odchylenie standardowe jasności
  przez średnią jasność, uśrednione po klatkach. Na STF spada o 27% (0,37 → 0,27), a na SHIFT o 48%
  (0,41 → 0,21). Samo odchylenie standardowe spada w obu zbiorach o około 35%. Wniosek dotyczy tylko aut z ramką
  3D, czyli widocznych dla LiDAR-u.
- **W gęstej mgle C jest gorszy od A.** Różnica to +2,2 punktu (od +1,2 do +4,3), w 15 z 17 nagrań. Trzy nagrania
  dają jednak 68% aut i wszystkie pochodzą z dwóch dni.
- **Na SHIFT C jest lepszy od B we mgle** w 6 z 6 sekwencji. To walidacja, na której zapadały decyzje, więc wynik
  jest optymistyczny, ale kierunek pewny.

## 2. Zasady od teraz

1. **Metoda zamrożona.** Ustawień M1, M2 i M3 nie zmieniamy już na podstawie testu.
2. **Osobna część STF do decyzji („dev”).** Składa się z klatek z list autorów `train_clear_day` i `val_clear_day`
   oraz z nagrań złej pogody spoza testu. Na niej sprawdzamy wszystko, co jeszcze trzeba zdecydować.
3. **Podział po nagraniach dla wszystkich list naraz.** Nagranie z dwóch list pogody trafia w całości do jednej
   części. Sprawdza to skrypt.
4. **Każda liczba z polecenia.** Każda tabela, przedział i rysunek w dokumentach powstaje skryptem z repozytorium.
5. **Przy każdym porównaniu wariantów** podajemy:
   - liczbę aut;
   - liczbę nagrań lub sekwencji;
   - przedział z bootstrapu po nagraniach;
   - rozrzut między ziarnami douczania.
6. **Reguły rozstrzygania ustalamy przed liczeniem** (punkt 5.1) i nie zmieniamy ich po zobaczeniu wyników.
7. **Nic z STF poza liczbami i wykresami nie trafia do repozytorium.** Zdjęcia STF tylko po zamazaniu ludzi
   i tablic. Każda publikacja z wynikami STF cytuje artykuł autorów.

## 3. Wariant D: ocena propozycji Pawła

**Pomysł:** douczyć sieć na części STF, z LiDAR-em jako wzorcem głębi, z kontrolą na dobrej pogodzie.

**Co przemawia za:**

- odpowiada na pytanie, które zostawił wynik STF: czy prawdziwe dane pomagają tam, gdzie symulator nie pomógł;
- układ z kontrolą jest ten sam co przy B i C;
- kod pobierania STF i douczania już jest.

**Co przemawia przeciw:**

- **Brak danych mgły poza testem.** Po wyłączeniu nagrań z obecnego testu zostaje:
  - 35 klatek gęstej mgły (8 nagrań) i 104 lekkiej mgły (33 nagrania);
  - śnieg: 1282 klatki (297 nagrań); deszcz w dzień: 131;
  - dobra pogoda: `train_clear_day` 2183 i `val_clear_day` 399.

  Douczanie na gęstej mgle wymagałoby rozbicia testu, a 552 z 572 klatek gęstej mgły pochodzą z dwóch dni.
- **Douczanie na STF najpierw naprawi kamerę, nie pogodę.** Największy błąd sieci na STF jest taki sam w każdej
  pogodzie, a każde douczanie na STF go zmniejszy. Dlatego kontrola na dobrej pogodzie jest tu ważniejsza niż sam
  wariant ze złą pogodą.
- **LiDAR we mgle jest zaszumiony i rzadki.** Trzeba filtrować punkty, raczej brać ostatnie echo
  (`lidar_hdl64_last`) i usuwać punkty zasłonięte z perspektywy kamery.
- **Zmienia pytanie projektu** z „symulator → rzeczywistość” na „douczanie w docelowej dziedzinie”. Trzeba to
  uzgodnić z prowadzącą i opisać jako rozszerzenie.

**Propozycja w zmienionej formie (2–3 dni pracy, ok. 3 h liczenia):**

| Wariant | Co to jest | Na czym uczony | Co sprawdza |
| --- | --- | --- | --- |
| D0 | A z poprawką odległości dla kamery STF, bez douczania: log d = a + b · log d̂ | auta z `train_clear_day` | czy błąd zależny od odległości to stała cecha kamery |
| D-dobra | A douczony z LiDAR-em jako wzorcem | 600 klatek `train_clear_day` | ile daje samo poznanie kamery STF |
| D-zła | A douczony tak samo | 600 klatek śniegu i deszczu w dzień, z nagrań spoza testu | ile dodaje prawdziwa zła pogoda |

D0 może dać najwyżej około 1 punktu. Dopasowanie na samym teście, czyli z przeciekiem, dało 14,7% → 13,7%. Jest
więc tanim sprawdzeniem, a nie poprawką wyniku.

Gęsta mgła jest dla D warunkiem, którego nie było w uczeniu, i tak to opisujemy. Raportujemy trzy różnice:
D-dobra − A (kamera), D-zła − D-dobra (prawdziwa zła pogoda) i obok nich C − B (symulowana zła pogoda). Jeśli do
20.12 nie będą gotowe punkty 5.1–5.6, wariant D odpuszczamy w całości.

## 4. Do 9 grudnia (sprawozdanie): co zostało zrobione

1. **Udostępnianie folderu z danymi:** do sprawdzenia; ma być imienne, tylko dla zespołu.
2. **Zdjęcia STF:** zdjęte z gałęzi `main` i z README 8.12. Historia gita do decyzji.
3. **Zdania sprawozdania:** poprawione przed oddaniem. Błędy faktów, które zostały, wymienia
   [Weryfikacja](Weryfikacja%20po%20sprawozdaniu%202.md), rozdz. 3.
4. **Skrypty:** dodane `scripts/bootstrap.py` i `scripts/label_boxes.py`.
5. **UniDepth V2 na KITTI:** policzony 8.12.

Sprawozdanie oddane: [PDF](raport912/Sprawozdanie%202%20-%20wersja%20oddana.pdf).

## 5. Do 5 stycznia

W kolejności ważności.

1. **Powtórzenia douczania.**
   - `finetune.py` dostaje argument ziarna.
   - B i C po dwa dodatkowe przebiegi (4 × 45 min, na noc).
   - Każdy przebieg oceniamy na STF, KITTI i walidacji SHIFT; podajemy średnią i rozrzut.
   - Reguła ustalona przed liczeniem: „C szkodzi w gęstej mgle” piszemy tylko wtedy, gdy C − A > 0 dla wszystkich
     trzech ziaren i gdy przedział z bootstrapu po nagraniach nie obejmuje zera na nagraniach spoza obecnego testu.
     W przeciwnym razie piszemy „nie pomaga”.
2. **Poprawione listy STF bez utraty obecnego testu.**
   - `fetch_stf.py` wyrzuca klatki nocne i z dwiema pogodami po wylosowaniu kolejności, więc obecne klatki zostają.
   - Przy każdej klatce zapisuje jej nagranie.
   - Nowy test liczymy od zera dla A, B i C.
3. **Większy test STF.**
   - Wszystkie dzienne klatki lekkiej i gęstej mgły z etykietami (633 + 572) oraz po 400 klatek dobrej pogody
     i śniegu lub deszczu.
   - Wyniki podajemy w trzech częściach: obecne 400 klatek, nowe klatki z tych samych nagrań i **nowe nagrania**.
     Tylko ta ostatnia część jest wolna od wcześniejszych decyzji.
   - Około 2000 klatek, 7 GB, 20 min pobierania, około 12 min oceny na wariant.
4. **Świeże klatki KITTI.** `fetch_kitti.py 1000` i `evaluate.py` z przesunięciem listy: ocena na val 101–500.
5. **UniDepth V2 i Depth Pro na STF.**
   - Najpierw poprawka czarnych brzegów dla obu sieci: przycięcie do wierszy 33–978, jak dla Depth Anything.
   - Szacunek czasu: UniDepth około 0,3 s na klatkę, Depth Pro około 2 s.
6. **Powtarzalność.**
   - Przypięte wersje w `requirements.txt`.
   - `evaluate.py` zapisuje dziennik z hashem commita, urządzeniem i wersjami.
   - Ramki YOLO zapisane do pliku, żeby wszystkie warianty i komputery liczyły na tych samych ramkach.
   - Skrypty `contrast.py` i `figures.py`; udział zasłoniętych aut w `label_boxes.py`.
   - Instrukcja dla Colaba: Dysk, dowiązanie `data/` i `checkpoints/`, UniDepth w fp32.
7. **Diagnoza na części dev STF.** Nic z testu.
   1. **Płaszczyzna drogi z LiDAR-u.** W każdej klatce wyznaczamy ją w zasięgu 5–60 m, co daje prawdziwą wysokość
      kamery i nachylenie drogi. M1 droga liczymy z tą płaszczyzną zamiast stałych 1,24 m i c_y.
      - Jeśli błąd powyżej 40 m spada z około −19% do kilku procent, przyczyną jest geometria drogi.
      - Jeśli nie, porównujemy dół ramek z etykiet z drogą z LiDAR-u.
   2. **Horyzont z płaszczyzny dla M2.** Liczymy M2 (A) z horyzontem z tej płaszczyzny zamiast c_y i sprawdzamy,
      czy błąd zależny od odległości się zmienia.
   3. **Dopełnienie odbiciem.** Liczymy M2 (A) z dopełnieniem odbiciem zamiast powtórzenia krawędzi.
   4. **Błąd a wiersz obrazu.** Sprawdzamy błąd M2 w zależności od wiersza obrazu. Przy kamerze na 1,24 m zamiast
      1,65 m spodziewamy się błędu zależnego od położenia w pionie.
   5. **D0** z rozdziału 3, dopasowane na dev.

   Na teście liczymy tylko wybrany wariant, raz, i tak to opisujemy. Metod nie zmieniamy; to diagnoza do opisu.
8. **Wariant D** w formie z rozdziału 3, jeśli punkty 1–6 są gotowe do 20.12 i prowadząca się zgadza.

## 6. Do 13 stycznia

1. **Tabele końcowe: pogoda × odległość** (0–20, 20–40 i powyżej 40 m) dla:
   - M1 (droga, wysokość);
   - M2: A, B i C ze średnią i rozrzutem ziaren, UniDepth V2, Depth Pro, ewentualnie D;
   - M3.

   Przy każdej liczbie: liczba aut, liczba nagrań i przedziały. Do każdej tabeli wiersz kontrolny „zasłonięte
   najwyżej częściowo” (occluded ≤ 1) dla KITTI i STF, bo grupy pogody różnią się udziałem mocno zasłoniętych aut.
2. **Skuteczność wykrywania i fałszywe wykrycia** w podziale na pogodę. Jako „do pominięcia” liczymy pojazdy tylko
   z ramką 2D, pojazdy ponad 80 m i KITTI `DontCare`.
3. **Klatki na sekundę** z jednego pomiaru (`scripts/speed.py`), z nazwą urządzenia, a nie z dzienników ocen.
4. **Film z odległościami nad autami:** sekwencja SHIFT we mgle i nagranie KITTI raw; klatki STF tylko zamazane.
   Wspólny skrypt rysujący, około 1–1,5 dnia.
5. **README:** wyniki STF, aktualne liczby KITTI, polecenie do każdej tabeli i rysunku, Colab.
6. **Prezentacja i sprawozdanie końcowe.** Wniosek główny jako wynik negatywny z wyjaśnieniem: kamera, słaba mgła,
   kontrola B, ziarna. Poprawki faktów z [Weryfikacji](Weryfikacja%20po%20sprawozdaniu%202.md), rozdz. 3.

## 7. Co odpuszczamy

- **Fuzja M1 i M2 oraz KITTI ze sztuczną mgłą** (rozszerzenia z opisu projektu).
- **Douczanie na prawdziwej gęstej mgle:** za mało danych poza testem (rozdział 3).
- **Douczanie większych wersji sieci, strojenie ustawień douczania, cały SHIFT, noc i komora mgłowa.**
  - Wersja Base douczałaby się kilka razy dłużej niż Small, a czas na liczenie zabierają ziarna.
  - Najwyżej UniDepth V2 w większej wersji, tylko do oceny na STF, jeśli zostanie czas po punktach 5.1–5.6.
  - Sprawozdanie 2 zapowiadało większe wersje „jeśli wyniki będą za słabe”. W sprawozdaniu końcowym nazywamy to
    odstępstwem.
- **Więcej sekwencji SHIFT i powiększanie walidacji SHIFT.**
  - Wynik we mgle jest wyraźny (6 z 6 sekwencji), a pytanie z STF dotyczy przejścia na prawdziwe zdjęcia, nie ilości
    danych z symulatora.
  - To zastępuje zapowiedź z [etapu 6](Etap%206%20-%20warianty%20A%20B%20C.md) („więcej sekwencji mgły”).
- **Nowa metoda M1 droga z płaszczyzny drogi z LiDAR-u.** Płaszczyzna służy tylko do diagnozy (punkt 5.7.1).
- **Porównanie progów detektora:** zostaje 0,25.

## 8. Szacunek czasu

| Zadanie | Praca | Liczenie |
| --- | --- | --- |
| Ziarna B i C | 1 h | 3 h douczania + 1 h oceny |
| Listy i większy test STF, świeże KITTI | 0,5 dnia | 1,5 h pobierania + 2 h oceny |
| UniDepth V2 i Depth Pro na STF (z poprawką brzegów) | 0,5 dnia | około 1,5 h dla 2000 klatek |
| Powtarzalność: wersje, dziennik, ramki YOLO, skrypty, Colab | 1 dzień | — |
| Diagnoza na części dev STF | 1 dzień | 1 h |
| Wariant D (opcja) | 2–3 dni | 3 h |
| Fałszywe wykrycia i pomiar szybkości | 1 dzień | 0,5 h |
| Film | 1–1,5 dnia | 1 h |
| README, tabele, prezentacja | 2 dni | — |
