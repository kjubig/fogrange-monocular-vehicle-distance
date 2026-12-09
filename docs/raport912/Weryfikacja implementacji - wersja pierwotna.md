# Weryfikacja implementacji po sprawozdaniu 2

> Kopia robocza z 9 grudnia 2026 r., dodana do repozytorium bez zmian treści poza jednym: usunęliśmy link do
> dokumentu Google i szczegóły, które w publicznym repozytorium wskazywałyby niezamazane obrazy STF albo
> ustawienia udostępniania. Uporządkowana wersja wniosków: [Weryfikacja po sprawozdaniu 2](../Weryfikacja%20po%20sprawozdaniu%202.md).

Stan na 9 grudnia 2026 r. Sprawdzone: repozytorium na `main` (07bc9ff), dane lokalne w `data/` i wyniki w `results/`.
Lista „Zmiany merytoryczne w sprawozdaniu 2” posłużyła tylko jako lista tropów. Każdą liczbę przeliczyłem sam.

**Jak sprawdzałem.** Nic w repozytorium nie zmieniłem i niczego nie pobrałem. Ponownie uruchomiłem tylko
`scripts/bootstrap.py` (kitti val, stf test, shift val). Pozostałe przeliczenia robią krótkie skrypty
tylko do odczytu w katalogu roboczym sesji:
`/private/tmp/claude-501/s/291350505322/scratchpad/verify/`
(`check_numbers.py`, `check_stf_geometry.py`, `check_stf_bottom.py`, `check_stf_pitch.py`, `check_contrast.py`).
Każdy liczy się poniżej minuty. Nie zapisywałem żadnych obrazów STF; zdjęcia STF czytał tylko pomiar kontrastu.
Warunki STF i licencję UniDepth sprawdziłem w repozytoriach autorów na GitHubie. Suplementu STF (PDF) nie udało się
pobrać narzędziem, bo plik jest za duży, więc dwóch twierdzeń, które się na niego powołują, nie potwierdzam (B3, B24).

**W skrócie.**

- **Liczby się odtwarzają.** A1 daje się odtworzyć jednym poleceniem (`bootstrap.py kitti val`). Kontrast z B28
  wychodzi w obu wersjach, różnią się tylko sposobem uśredniania (średnia albo mediana).
- **Kalibracja STF pasuje do naszych klatek.** Wspólna postać obrazu działa tak, jak ją opisujemy: na SHIFT nie
  dopełnia niczego, na STF dopełnia 22% wejścia. Na KITTI dopełnia jednak do 2,7%, a nie „najwyżej 2%”.
- **Pięć rzeczy wymaga zmian w kodzie przed 5.01:**
  - UniDepth V2 i Depth Pro dostają na STF czarne brzegi obrazu. To ta sama usterka, którą poprawiliśmy dla Depth
    Anything.
  - `fetch_stf.py` po wyrzuceniu nocnych klatek zmieni kolejność losowania, więc obecne 400 klatek przestanie być
    częścią nowego testu.
  - `evaluate.py` nie umie wziąć klatek KITTI 101–500.
  - `evaluate.py` nie liczy fałszywych wykryć.
  - Klatki na sekundę z dzienników nie nadają się do tabel, bo ten sam pomiar różni się między przebiegami nawet
    2,6 razy.
- **M1 droga.** Dopasowana prosta wyjaśnia prawie cały błąd zależny od odległości. Zostaje stała różnica około 4
  punktów, a nie rosnąca, jak sugeruje porównanie „−25% przy 60 m”. Płaszczyzna drogi z LiDAR-u pokazuje jednak
  nachylenie trzy razy mniejsze niż etykiety. Przyczynę trzeba więc rozstrzygnąć na części dev, a „niedokładna
  kalibracja” z dokumentu Google nie ma oparcia w danych.
- **Gęsta mgła.** C jest tam istotnie gorszy od A (+2,2 punktu, przedział od +1,2 do +4,3). Ziarna douczania to
  najważniejsze zadanie na 5.01, bo od nich zależy, czy wolno napisać „douczanie na symulowanej mgle szkodzi w gęstej
  mgle”.
- **Ryzyko poza kodem.** Historię gita trzeba uporządkować tak, żeby nie było w niej obrazów STF bez zamazania.
  Warunki STF wymagają, żeby osoby i tablice były nierozpoznawalne, i zabraniają przekazywania danych osobom trzecim.

---

## 1. Tabela weryfikacji

Status: **OK**, **problem** (trzeba poprawić) albo **decyzja** (decyzja zespołu). Wpływ: na zadania do 5.01, do
13.01 albo brak.

| Nr | Status | Dowód (plik:wiersz, polecenie, wynik) | Wpływ | Proponowane działanie | Czas |
| --- | --- | --- | --- | --- | --- |
| A1 | OK | `.venv/bin/python scripts/bootstrap.py kitti val` → `A - M1 height: +1.9 (+0.3 to +3.5)`, 87 klatek, 306 aut. Skrypt jest (`bootstrap.py:26`), wymaga tylko plików B i C, które są. Uwaga z listy „brak skryptu” jest nieaktualna | brak | Przy tej liczbie w sprawozdaniu podać polecenie | 5 min |
| A2 | decyzja | Plan v2:164 i :166 odpuszcza większe sieci, cały SHIFT i powiększanie walidacji SHIFT. Dokument Google zapowiada większe wersje i więcej klatek SHIFT, a `docs/Etap 6 - warianty A B C.md:202–203` „więcej sekwencji mgły” | 5.01 | Zostać przy planie v2 (uzasadnienie w rozdz. 3). Większą sieć dopuścić najwyżej jako UniDepth V2 Large tylko do oceny na STF, bez douczania. Zapowiedzi w tekście złagodzić do „jeśli starczy czasu” | 15 min tekstu |
| A3 | decyzja | Wysokości 1,52 / 2,6 / 3,2 m wpisano 12.11 w pierwszym commicie (223761f), przed pierwszymi wynikami na KITTI train (566ccad, 14.11). Średnie ze wszystkich 7481 etykiet KITTI: Car 1,53, Van 2,21, Truck 3,25 m; na 100 klatkach train Truck 3,51. Autobusu KITTI nie ma, więc 3,2 m nie ma źródła w repo. AbsRel M1 wysokość na KITTI train (351 aut): obecne 8,84%, średnie 1,53/2,2/3,4: 8,94%, 1,52/2,2/3,2: 8,72%, 1,53/3,4/3,4: 10,60%. „Inne zestawy dawały większy błąd” jest więc prawdą dla trzech zestawów z `docs/Wyniki KITTI.md:72`, ale nie dla każdego. Różnice 0,1 punktu to szum | brak | Nie zmieniać (metoda zamrożona). Opisać jako „wartości przyjęte z góry i sprawdzone na KITTI train”. Dla 3,2 m podać źródło albo nazwać je przybliżeniem. Autobusów jest w YOLO mało (1 na train, 8 na val) | 15 min |
| A4 | problem (tekst) | `.md:162` „po zmniejszeniu do wysokości 518” dotyczy Virtual KITTI 2 (375 → 518 wierszy), czyli to powiększenie | brak | Poprawić na „po przeskalowaniu” | 1 min |
| A5 | OK | `data/shift/depth` ma 24 sekwencje: wszystkie 24 z `holdout.txt` i 0 z 24 z `val.txt`. Postęp douczania śledzimy na holdout (`finetune.py:36`, `:79`) | brak | — | — |
| A6 | OK | `results/shift/val_A.log`: SHIFT nie ma LiDAR-u, więc M3 tam nie ma | brak | — | — |
| A7 | decyzja | KITTI val 1–100 i test STF posłużyły do decyzji (`.md:303–306`, `:738–741`). Świeże KITTI 101–500 wymagają zmian w kodzie: `fetch_kitti.py:62–70` bierze pierwsze count/2 klatek listy, a `evaluate.py:52` bierze `[:count]` bez przesunięcia. Większy test STF obejmie „wszystkie dzienne klatki mgły”, w tym nagrania, na których zapadła decyzja o czarnych brzegach | 5.01 | Dodać do `evaluate.py` przesunięcie początku listy. Wynik STF podawać osobno dla nagrań spoza obecnego testu (to jedyna naprawdę czysta część). Część dev rozłączna z testem po nagraniach, sprawdzona skryptem | 2 h |
| A8 | OK, rysunek do poprawy | Wzór `three_methods.py:60–62` to najmniejsza głębokość spośród narożników ramki 3D (głębokość wzdłuż osi kamery, nie odległość w linii prostej). Konwencję kąta sprawdziłem na SHIFT (`data/one_frame/shift_fog`: auto z yaw +1,57, wzór 19,03 m, mapa głębi 19,06 m; po zamianie osi 20,32 m). Na STF wcześniej (plan v2:21, IoU 0,89 wobec 0,46). Legenda „prawda (najbliższa ściana)” jest na `docs/raport912/rysunki/obszar_ramki.png`, a w repo nie ma skryptu, który ten rysunek robi | 13.01 | Dodać skrypt rysunków (`scripts/figures.py`) i zmienić legendę na „najbliższy punkt ramki 3D”. W tekście raz napisać, że to głębokość wzdłuż osi kamery | 1 h |
| B1 | problem | `evaluate.py:113` próg 0,25. Fałszywych wykryć nikt nie liczy. Skrypt podaje tylko jedną liczbę „YOLO boxes without a label” dla całego przebiegu (`evaluate.py:131`, `:161`), bez podziału na pogodę, i jest ona zawyżona: etykiety odcina się do 80 m przed dopasowaniem (`:109`), pojazdy STF z samą ramką 2D są tylko zliczane (`check_stf.py:50–51`), a KITTI `DontCare` nie jest wczytywane. Dlatego ramki na prawdziwych autach dalej niż 80 m albo bez ramki 3D liczą się jako „bez etykiety” | 13.01 | Dopasowywać ramki YOLO do wszystkich etykiet. Pojazdy ponad 80 m, z samą ramką 2D i `DontCare` traktować jako „do pominięcia”. Podawać na pogodę: fałszywe wykrycia na klatkę i precyzję. Porównania progów plan nie wymaga | 0,5 dnia |
| B3 | częściowo | LiDAR a etykieta, auta w pełni widoczne, co najmniej 3 punkty: mediana 0,30–0,38 m we wszystkich pogodach (`check_stf_geometry.py`). Tego, że ramki oznaczano na chmurze LiDAR + radar do 80 m, nie potwierdziłem (suplementu nie dało się pobrać). SHIFT na klatkach z `data/one_frame`: mapa głębi a wzór najbliższego punktu różnią się o 0,03–0,9 m dla aut niezasłoniętych. Na SHIFT val nie da się tego sprawdzić, bo nie ma map głębi | brak | Przeczytać suplement ręcznie. Zdanie „bez błędu pomiaru” zostawić dla etykiet SHIFT | 15 min |
| B4 | decyzja | `evaluate.py:46` i `check_shift.py:46–47`: na SHIFT „ucięcie” obejmuje też zasłonięcie, a na KITTI i STF tylko część poza obrazem. Udział mocno zasłoniętych aut (occluded ≥ 2) w tabeli głównej STF: dobra pogoda 34%, lekka mgła 17%, gęsta 17%, śnieg 33% | 13.01 | Zostawić kryterium główne. Do tabel końcowych dodać wiersz kontrolny „occluded ≤ 1” dla KITTI i STF, bo grupy pogody różnią się składem, co miesza porównania między pogodami | 1 h |
| B5 | OK | `fetch_stf.py:122–124` pobiera `kitti_stereo_velodynehdl_calib.txt` z GitHuba autorów. Pasuje do naszych klatek. Rzut ramek 3D a ramki 2D: mediana IoU 0,88, 10. percentyl 0,70 (1004 auta nieucięte). Wysokość dachu z LiDAR-u a z etykiety: różnica −0,02 do +0,03 m do 40 m. Płaszczyzna drogi z LiDAR-u (400 klatek) daje kamerę 1,24 m nad drogą (rozstęp 1,22–1,26), czyli tyle, ile `CAMERA_HEIGHT` | brak | — | — |
| B10 | OK z poprawką | `depth_networks.py:46–48`. SHIFT: 1250 wierszy, pas 386–904, nic nie jest dopełniane. `finetune.py:53–64` używa tego samego `prepare` i wycina losowe kwadraty 518 w poziomie, więc douczanie widzi tylko prawdziwe piksele. KITTI (200 klatek): 0–14 wierszy dopełnienia u dołu, czyli 0–2,7%, a nie „najwyżej 2%” (`.md:176` „0–2%”) | brak | Poprawić liczbę w tekście | 1 min |
| B11 | OK, nowy problem obok | STF, wiersze 33–978: 402 wiersze, 37 dopełnionych u góry i 79 u dołu, razem 22,4% (zgodnie z `.md:176`). **Nowe:** UniDepth V2 i Depth Pro pomijają argument `rows` (`depth_networks.py:64`, `:75`) i dostają cały obraz STF z czarnymi, łukowatymi brzegami | 5.01 | Dla obu sieci przycinać obraz do wierszy 33–978 i przesuwać c_y o 33, tak jak dla Depth Anything. Bez tego porównanie trzech sieci na STF nie jest uczciwe | 30 min |
| B13 | OK | `depth_networks.py:79–83` przelicza odwrotną głębię przez szerokość / f_x oryginalnego obrazu. Tak samo robi `transformers` (`image_processing_depth_pro.py:108–109`, tylko że z ogniskową zgadniętą przez sieć) i kod autorów. Stosunek szerokości do f_x nie zmienia się przy ściskaniu do 1536×1536, więc ogniskowa jest użyta poprawnie. Samo ściśnięcie obrazu to rozwiązanie autorów | brak | — | — |
| B14 | decyzja | UniDepth działa na Macu (0,24 s na klatkę na KITTI, `results/kitti/val_unidepth.log`). Depth Pro około 2 s na klatkę (`docs/Etap 3 - druga sieć głębi.md:50`). Szacunek dla STF: UniDepth 400 klatek około 5 min, 2000 klatek około 20 min; Depth Pro 15 min i około 70 min. Plan v2:137–138 („jedna próba na Colabie”) jest nieaktualny | 5.01 | Obie sieci na STF po poprawce brzegów (B11). Powodem odłożenia był harmonogram, i tak warto to napisać | 0,5 h pracy + 1,5 h liczenia |
| B15 | OK | `three_methods.py:145` rzutuje pełną macierzą P (`P[:, :3]` i `P[:, 3]`). Na KITTI P2[0,3] = 45,8, co daje przesunięcie 2,3 piksela przy 20 m, gdyby je pominąć. Tekst upraszcza, kod jest poprawny | brak | — | — |
| B16 | OK | Progi dotyczą tylko sprawdzenia danych (`check_kitti.py:52` ma 10, `check_stf.py:79` ma 3); M3 wszędzie używa 3 (`three_methods.py:149`). STF z progiem 10: mediany 0,26–0,38 m (49–81 aut na pogodę), z progiem 3: 0,30–0,38 m. Wniosek ten sam | brak | Wspólna stała w obu skryptach i oba progi w wydruku | 15 min |
| B17 | OK | `bootstrap.py:29–36`: nagrania STF, sekwencje SHIFT, pojedyncze klatki KITTI. Uruchomione: wyniki zgodne z `.md:645–648` | brak | W tekście „pewna” zamienić na „istotna” | 1 min |
| B20 | OK | Mnożnik z mediany 1,014 zmienia AbsRel A na STF z 14,73% na 14,88%. Mnożnik najlepszy dla AbsRel to 0,984 i daje 14,67%. Najlepsze mnożniki osobno dla przedziałów: 0,85 (0–20 m), 0,96 (20–40 m), 1,12 (40–80 m). Wniosek „to nie skala, tylko błąd zależny od odległości” jest więc mocny. Poprawka log d = a + b · log d̂ dopasowana na samym teście daje 13,7%, czyli tylko o 1 punkt mniej | 5.01 | W tekście „mnożnik z mediany”. D0 może dać najwyżej około 1 punkt (to górne oszacowanie, bo dopasowanie było na teście). To argument, żeby nie stawiać na D0 | — |
| B22, B29, C5 | decyzja | Patrz rozdz. 3, punkt „Diagnoza na części dev”. Prosta z etykiet odtwarza się: y = 1,21 + 0,0073 · z (n = 1043). Średnio po autach w przedziałach przewiduje −6 / −13 / −22,5%, a tabela (YOLO) ma −2 / −8 / −19%, więc różnica jest stała, około 4 punktów. „−25% przy 60 m” porównuje punkt przy 60 m ze średnią przedziału, który ma średnio 54 m. M1 droga na **ramkach z etykiet** daje −19 do −25% w przedziale 40–80 m, czyli winny nie jest YOLO. Dół ramek 2D pokrywa się z dołem rzutu ramek 3D (różnica od −0,3 do −2,4 piksela). Płaszczyzna drogi z LiDAR-u w zasięgu 5–40 m: nachylenie +0,0024 (0,14°, 6 pikseli), czyli trzy razy mniej niż prosta z etykiet. Kalibracja jest spójna (B5), więc „niedokładnej kalibracji” z dokumentu Google dane nie potwierdzają | 5.01 | Jeden eksperyment na części dev (rozdz. 3). W tekście zamiast „niedokładnej kalibracji” napisać „nachylenie drogi względem kamery” | 1 dzień |
| B24, D8 | OK, komentarz do poprawy | Odtworzone z `results/stf/test_A.csv`: occluded ≥ 2 to 78 / 94 / 74 / 90% pominiętych aut i 34 / 17 / 17 / 33% wszystkich. Poziom 3 nie zachowuje się jak „nieznany”: YOLO znajduje 2–22% takich aut, a z poziomu 2 50–63%. Żaden kod nie traktuje poziomu 3 osobno: `evaluate.py:137` („moderate”) bierze occluded ≤ 1, a tabela główna nie filtruje zasłonięcia. Wyniki są więc dobre, błędny jest tylko komentarz `check_stf.py:55` | brak | Poprawić komentarz po przeczytaniu suplementu. Liczbę D8 dopisać do wydruku `label_boxes.py` | 20 min |
| B28 | OK, dwa sposoby liczenia | `check_contrast.py`: przy średniej po klatkach STF dobra → gęsta mgła spada o 27% (0,374 → 0,271), a SHIFT dobra → mgła o 48% (0,407 → 0,210), czyli tak jak w `.md:679–680`, który mówi „uśrednione”. Przy medianie wychodzi 30% i 55%, podobnie jak w planie v2:55–56 (32% i 54%). Samo odchylenie standardowe spada o 34% (STF) i 35% (SHIFT), zgodnie z `.md`. Skryptu w repo nie ma | brak | Dodać `scripts/contrast.py`. W planie v2 wpisać liczby z `.md` | 30 min |
| B30 | problem (tekst) | `.md:353–359` i `:702` mówią o 9 klatkach, a `.md:812` o „wymianie 5 klatek”. Commit 07bc9ff poprawił rozdz. 6.3, ale nie rozdz. 12 | 5.01 | Poprawić `.md:812`. Zob. też problem z `fetch_stf.py` (rozdz. 2, punkt 2) | 1 min |
| B31 | decyzja | `bootstrap.py stf test`: w gęstej mgle C − A = +2,2 (od +1,2 do +4,3), C − B = −4,9, B − A = +7,0. Według planu v2:58–59 C jest gorszy w 15 z 17 nagrań, ale 3 nagrania dają 68% aut i pochodzą z dwóch dni. Przedział nie obejmuje losowości douczania | 5.01 | Ziarna B i C to najważniejsze zadanie. Regułę rozstrzygania ustalić przed liczeniem (rozdz. 3). W tekście dopisać, że w gęstej mgle C jest istotnie gorszy od A | 3 h liczenia |
| C1 | problem | Czas w dziennikach zależy od przebiegu: ta sama sieć A na KITTI val ma 734 ms na klatkę (`val_A.log`), a wariant C tej samej wielkości 279 ms (`val_C.log`); YOLO 50–130 ms. Plan wymaga klatek na sekundę w tabelach (`docs/Plan implementacji.md:150–151`) | 13.01 | Osobny pomiar w jednym przebiegu: rozgrzewka, te same 50 klatek, mediana, nazwa urządzenia, M1, M2 (A, UniDepth, Depth Pro) i M3. Liczb z dzienników w tabelach nie używać | 2 h |
| inne | problem | `results/kitti/val_A.csv` zmieniono 16.11 o 07:18, a `val_A.log` o 06:28. Liczby się zgadzają (M2 11,2%), ale dziennik jest zapisywany ręcznie przekierowaniem i może się rozjechać z CSV. `requirements.txt` nie ma wersji. Ścieżek bezwzględnych w kodzie nie ma (`grep` czysty), więc na Colabie wystarczy dowiązać `data/` i `checkpoints/`. UniDepth na CUDA może liczyć w fp16, a na Macu liczy w fp32, więc liczby mogą się nieco różnić | 5.01 | `evaluate.py` zapisuje dziennik sam, z hashem commita, urządzeniem i wersjami bibliotek. Przypiąć wersje. Dla UniDepth wymusić fp32 albo zapisać, na czym liczono | 2 h |

## 2. Poprawki do kodu i skryptów (od najważniejszych, niewprowadzone)

1. **`depth_networks.py`: czarne brzegi STF dla UniDepth V2 i Depth Pro** (`:64`, `:75`). Gdy przekazano `rows`,
   przycinać obraz do tych wierszy, przesunąć `P[1, 2]` o początek i wstawić wynik z powrotem z NaN poza
   wierszami, tak jak dla Depth Anything. Bez tego wynik obu sieci na STF jest obciążony usterką, którą już raz
   poprawialiśmy. Test w `tests/`: wynik ma rozmiar obrazu i NaN poza `rows`.
2. **`fetch_stf.py:126–135`: zachować obecne 400 klatek w nowym teście.** Dziś obecne klatki to pierwsze 100
   na pogodę z listy potasowanej ziarnem 0. Jeśli przed tasowaniem wyrzucimy klatki nocne i te z dwiema pogodami,
   kolejność się zmieni i obecny test przestanie być częścią nowego. Wyrzucać więc **po** tasowaniu (z `chosen`)
   i dobierać następne z tej samej listy. Do tego:
   - zapis listy z kolumną „nagranie” i flagą „nowe nagranie”;
   - nowa opcja do budowy części dev (`train_clear_day`, `val_clear_day` i zła pogoda spoza nagrań testu), ze
     sprawdzeniem rozłączności po nagraniach dla wszystkich list naraz.
3. **`finetune.py`: argument ziarna** (dziś `:95–96` na stałe 0) i zapis checkpointu pod `variant_B_s1` itd.
   `depth_networks.NETWORKS` musi przyjmować te nazwy.
4. **`evaluate.py`: przesunięcie początku listy** (`kitti_frames`, `:52`), żeby liczyć KITTI val 101–500. Razem
   z `fetch_kitti.py 1000` (pobierze val 1–500).
5. **`evaluate.py`: skuteczność wykrywania i fałszywe wykrycia w podziale na pogodę.**
   - Dopasowanie do wszystkich etykiet. Ponad 80 m, sama ramka 2D (STF) i `DontCare` (KITTI) traktujemy jako
     „do pominięcia”.
   - Do CSV osobny plik z ramkami YOLO (spełnia też punkt planu „zapis ramek YOLO”).
   - Skuteczność wykrywania podawać też dla occluded ≤ 1 (B4).
6. **Pomiar szybkości: osobny skrypt `scripts/speed.py`** (C1), zamiast czasów z `evaluate.py`.
7. **`evaluate.py`: dziennik zapisywany przez skrypt** (`results/<zbiór>/<lista>_<sieć>.log`) z hashem commita,
   urządzeniem i wersjami bibliotek. Do tego `requirements.txt` z przypiętymi wersjami.
8. **Skrypty do liczb, które dziś nie mają polecenia:**
   - `scripts/contrast.py` (B28);
   - `scripts/figures.py` (rysunki 1 i 2 sprawozdania; legenda „najbliższy punkt ramki 3D”, A8);
   - udział zasłoniętych aut (D8) w `label_boxes.py`.
9. **Drobne:**
   - komentarz `check_stf.py:55` („3 unknown”), po przeczytaniu suplementu (B24);
   - wspólna stała progu punktów LiDAR-u w `check_kitti.py` i `check_stf.py` (B16);
   - `three_methods.py:102` dzieli przez 2²⁴, a `finetune.py:47` przez 2²⁴ − 1. Różnica jest pomijalna, ale lepiej
     mieć jedną funkcję.

## 3. Proponowane zmiany w `docs/Plan implementacji v2.md`

Plan v2 ma datę 7.12 i częściowo się zestarzał: UniDepth V2 już działa, prosta horyzontu i kontrast są
poprawione w sprawozdaniu. Poniżej gotowy tekst do wklejenia, sekcja po sekcji.

**Zamiast wiersza 10 tabeli w rozdz. 1.2:**

```markdown
| 10 | M1 droga na STF zaniża daleko | dół oznaczonych aut: y = 1,21 + 0,0073 · z m; średnio w przedziałach przewiduje −6 / −13 / −22,5%, tabela ma −2 / −8 / −19% (stała różnica ok. 4 punktów). M1 droga na ramkach z etykiet daje to samo co na ramkach YOLO, więc to nie wina detektora. Płaszczyzna drogi z LiDAR-u (5–40 m) ma nachylenie tylko 0,14°, a kamera stoi 1,24 m nad drogą. Kalibracja jest spójna (rzut ramek 3D a ramki 2D: mediana IoU 0,88) | niska, diagnoza na dev (5.7) |
```

**Zamiast akapitu o kontraście (wiersze 55–57):**

```markdown
- Mgła STF w dzień jest dla obrazu dużo słabsza niż mgła w SHIFT: kontrast (odchylenie standardowe jasności przez
  średnią, średnia po klatkach) spada o 27% (0,37 → 0,27), w SHIFT o 48% (0,41 → 0,21); samo odchylenie
  standardowe w obu o ok. 35%. Liczy `scripts/contrast.py`. Wniosek dotyczy tylko aut z ramką 3D.
```

**Rozdział 5 (do 5 stycznia), cały do zastąpienia:**

```markdown
## 5. Do 5 stycznia

W kolejności ważności.

1. **Powtórzenia douczania.** `finetune.py` dostaje argument ziarna; B i C po dwa dodatkowe przebiegi
   (4 × 45 min, na noc). Każdy oceniony na STF, KITTI i walidacji SHIFT. Wynik: średnia i rozrzut.
   Reguła ustalona przed liczeniem: „C szkodzi w gęstej mgle” piszemy tylko wtedy, gdy C − A > 0 dla wszystkich
   trzech ziaren i przedział z bootstrapu po nagraniach na nagraniach spoza obecnego testu nie obejmuje zera.
   W przeciwnym razie piszemy „nie pomaga”.
2. **Poprawione listy STF bez utraty obecnego testu.** `fetch_stf.py` wyrzuca klatki nocne i z dwiema pogodami
   po wylosowaniu kolejności (obecne klatki zostają w środku) i zapisuje nagranie każdej klatki. Nowy test liczony
   od zera dla A, B, C.
3. **Większy test STF.** Wszystkie dzienne klatki lekkiej i gęstej mgły z etykietami (633 + 572) oraz po 400
   klatek dobrej pogody i śniegu lub deszczu. Wyniki podajemy w trzech częściach: obecne 400 klatek, nowe klatki
   z tych samych nagrań, **nowe nagrania** (ta ostatnia jest jedyną częścią, której nie dotknęła żadna decyzja).
4. **Świeże klatki KITTI.** `fetch_kitti.py 1000` i `evaluate.py` z przesunięciem listy: ocena na val 101–500.
5. **UniDepth V2 i Depth Pro na STF**, po poprawce czarnych brzegów dla obu sieci (przycięcie do wierszy 33–978,
   jak dla Depth Anything). UniDepth ok. 0,3 s na klatkę, Depth Pro ok. 2 s.
6. **Powtarzalność.** Przypięte wersje w `requirements.txt`; `evaluate.py` zapisuje dziennik z hashem commita,
   urządzeniem i wersjami; ramki YOLO zapisane do pliku; instrukcja dla Colaba (Dysk, dowiązanie `data/`
   i `checkpoints/`, UniDepth w fp32); `data/stf` na Dysku w tym samym układzie, folder tylko dla zespołu.
7. **Diagnoza na części dev STF** (`train_clear_day`, `val_clear_day`, zła pogoda spoza nagrań testu; nic z testu):
   a. Płaszczyzna drogi z LiDAR-u w każdej klatce (5–60 m) → prawdziwa wysokość kamery i nachylenie drogi.
      M1 droga z tą płaszczyzną zamiast stałych 1,24 m i c_y. Jeśli błąd powyżej 40 m spada z ok. −19% do kilku
      procent, przyczyną jest geometria drogi; jeśli nie, porównujemy dół etykiet z drogą z LiDAR-u (etykiety).
   b. M2 (A) z horyzontem z tej płaszczyzny zamiast c_y: czy błąd zależny od odległości się zmienia.
   c. M2 (A) z dopełnieniem odbiciem zamiast powtórzenia krawędzi.
   d. Błąd M2 w zależności od wiersza obrazu (czy sieć zawyża/zaniża według położenia w pionie, czego oczekujemy
      przy kamerze 1,24 m zamiast 1,65 m).
   e. D0 (log d = a + b · log d̂) dopasowane na dev. Spodziewany zysk najwyżej ok. 1 punkt (górne oszacowanie
      na teście: 14,7% → 13,7%).
   Na teście liczymy tylko to, co zostanie wybrane, raz, i tak to opisujemy. Metod M1–M3 nie zmieniamy; to
   diagnoza do opisu w sprawozdaniu.
8. **Wariant D** w formie z rozdziału 3, jeśli punkty 1–6 są gotowe do 20.12 i prowadząca się zgadza.
```

**Rozdział 6 (do 13 stycznia), cały do zastąpienia:**

```markdown
## 6. Do 13 stycznia

1. Tabele końcowe: pogoda × odległość (0–20, 20–40, powyżej 40 m) dla M1 (droga, wysokość), M2 (A, B, C ze
   średnią i rozrzutem ziaren, UniDepth V2, Depth Pro, ewentualnie D) i M3, z liczbą aut, liczbą nagrań
   i przedziałami. Do każdej tabeli wiersz kontrolny „zasłonięte najwyżej częściowo” (occluded ≤ 1) dla KITTI
   i STF, bo grupy pogody różnią się udziałem mocno zasłoniętych aut (STF: 34% w dobrej pogodzie, 17% we mgle).
2. Skuteczność wykrywania i fałszywe wykrycia w podziale na pogodę, z ramkami tylko 2D, autami ponad 80 m
   i KITTI DontCare liczonymi jako „do pominięcia”.
3. Klatki na sekundę z jednego pomiaru (`scripts/speed.py`), z nazwą urządzenia; nie z dzienników ocen.
4. Film z odległościami nad autami: sekwencja SHIFT we mgle i nagranie KITTI raw; klatki STF tylko zamazane.
5. README: wyniki STF, aktualne liczby KITTI, polecenie do każdej tabeli i rysunku, Colab.
6. Prezentacja i sprawozdanie końcowe; wniosek główny jako wynik negatywny z wyjaśnieniem (kamera, słaba mgła,
   kontrola B, ziarna).
```

**Rozdział 7 (co odpuszczamy), cały do zastąpienia:**

```markdown
## 7. Co odpuszczamy

- Fuzja M1 i M2, KITTI ze sztuczną mgłą (rozszerzenia z opisu projektu).
- Douczanie na prawdziwej gęstej mgle: za mało danych poza testem (rozdział 3).
- Douczanie większych wersji sieci, strojenie ustawień douczania, cały SHIFT, noc, komora mgłowa. Douczanie
  wersji Base trwałoby kilka razy dłużej niż Small, a czas na liczenie zabierają ziarna. Najwyżej: UniDepth V2
  w większej wersji tylko do oceny na STF, jeśli zostanie czas po punktach 5.1–5.6.
- Więcej sekwencji SHIFT i powiększanie walidacji SHIFT: wynik we mgle jest wyraźny (6 z 6 sekwencji), a pytanie
  z STF dotyczy przejścia na prawdziwe zdjęcia, nie ilości danych z symulatora. (To zastępuje zapowiedź z Etapu 6,
  wiersze 202–203.)
- Nowa metoda M1 droga z płaszczyzną z LiDAR-u: płaszczyzna służy tylko do diagnozy (5.7a), nie jako metoda.
- Porównanie progów detektora: zostaje 0,25.
```

**Rozdział 8 (szacunek czasu), wiersze do zmiany:**

```markdown
| UniDepth V2 i Depth Pro na STF (z poprawką brzegów) | 0,5 dnia | ok. 1,5 h dla 2000 klatek |
| Diagnoza na dev STF (5.7) | 1 dzień | 1 h |
| Fałszywe wykrycia, pomiar szybkości, dziennik i wersje | 1 dzień | 0,5 h |
```

Do Etapu 6 (`docs/Etap 6 - warianty A B C.md:202–203`) warto dopisać datowaną notkę, że krok „więcej sekwencji
mgły” zastąpiły ziarna i większy test STF.

## 4. Błędy faktów w `docs/raport912/Sprawozdanie 2.md`

| Wiersz | Jest | Powinno być | Dowód |
| --- | --- | --- | --- |
| 162 | „po zmniejszeniu do wysokości 518 pikseli” | „po przeskalowaniu do wysokości 518 pikseli” (375 → 518 to powiększenie) | A4 |
| 176 | „na KITTI 0–2%” | „na KITTI 0–3%” (do 14 z 518 wierszy, 2,7%) | B10 |
| 603–604 | „sama ta prosta przewiduje przy 60 m około −25%, więcej niż −18% w tabeli, więc nie wyjaśnia wszystkiego” | „Uśredniona po autach w przedziałach prosta przewiduje −6, −13 i −22,5%, a tabela ma −2, −8 i −19%. Wyjaśnia więc kierunek i wzrost błędu z odległością, a zostaje stała różnica około 4 punktów.” | B22 |
| 602 | „Droga lekko opada albo kamera jest odrobinę pochylona, więc horyzont leży niżej, niż zakłada kalibracja.” | Dopisać: „Płaszczyzna drogi z LiDAR-u do 40 m pokazuje jednak tylko 0,14° nachylenia, trzy razy mniej niż etykiety; przyczynę sprawdzimy na klatkach spoza testu.” (zdanie jest dziś zbyt pewne) | B22 |
| 812 | „Wymiana 5 klatek z list nocnych albo z dwiema pogodami” | „Wymiana 9 klatek…” (8 nocnych i 1 z dwiema pogodami, rozdz. 6.3) | B30 |
| 705 | „mocno zasłonięte (ponad 40%)” | Zostawić dopiero po sprawdzeniu w suplemencie STF; dziś to niepotwierdzone. Liczby 74–94% się zgadzają | B24 |
| 645–659 (8.4) | Tabela jest dobra. W „W skrócie” i we wnioskach brakuje zdania, że w gęstej mgle C jest istotnie gorszy od A | Dopisać: „W gęstej mgle C jest gorszy od A o 2,2 punktu (od 1,2 do 4,3), a przedział nie obejmuje losowości douczania.” | B31 |

W `.md` nie ma zdań o „niedokładnej kalibracji” (B29) ani o „wysokości 3,2 m jako średniej” (A3). Te sformułowania
są tylko w dokumencie Google. Jeśli jeszcze da się go zmienić przed oddaniem, warto poprawić:

- B29: „niedokładna kalibracja kamery” zamienić na „nachylenie drogi albo kamery”;
- B31: „nie daje wyraźnej przewagi” zamienić na „w gęstej mgle jest wręcz gorszy”;
- KITTI „najwyżej 2%” zamienić na „do 3%”.

## 5. Pytania do zespołu

1. **Historia gita.** Czy porządkujemy ją, kiedy i kto to robi? Trzeba przepisać historię i wymusić
   wypchnięcie. Do tego dochodzą prośba do wsparcia GitHuba o usunięcie starych odniesień PR i nowe klony u obu
   z nas. Do czasu przepisania można przełączyć repozytorium na prywatne.
2. **Udostępnianie danych STF w zespole.** Warunki STF zabraniają przekazywania danych osobom trzecim, bez względu
   na to, czy za darmo, czy za opłatą. Licencja jest imienna. Folder z danymi ma być dostępny tylko dla zespołu. Czy Paweł ma własną rejestrację w STF? Jeśli nie, kopia `data/stf` na wspólnym Dysku jest ryzykowna.
   Wtedy każdy powinien pobierać sam przez `fetch_stf.py` ze swoim kluczem.
3. **Czy zostajemy przy planie v2, rozdz. 7, i odpuszczamy większe sieci oraz więcej danych SHIFT, wbrew
   zapowiedziom w dokumencie Google (A2)?** Jeśli tak, w sprawozdaniu końcowym trzeba to nazwać odstępstwem.
4. **Reguła dla ziaren (B31).** Czy przyjmujemy z góry regułę z rozdz. 3, punkt 5.1 („szkodzi” tylko przy zgodności
   trzech ziaren i przedziale na nowych nagraniach)?
5. **Wysokość 3,2 m dla autobusu (A3).** Czy ktoś pamięta źródło? Jeśli nie, piszemy „przybliżona wysokość
   autobusu miejskiego”, bez zmiany wartości.
6. **Suplement STF.** Kto przeczyta ręcznie dwie rzeczy:
   - definicję poziomów zasłonięcia, w tym poziomu 3;
   - czy ramki oznaczano na chmurze LiDAR + radar do 80 m?
   Od tego zależą komentarz w kodzie i zdanie `.md:705`.
7. **Licencja wag UniDepth V2 Small.** README:134 mówi, że kod i wagi są na CC BY-NC 4.0. Licencję kodu potwierdza
   plik LICENSE autorów, ale karta modelu na Hugging Face (sprawdzona dla wersji Large) nie podaje licencji wag.
   Repozytorium nie zawiera ani kodu, ani wag UniDepth, więc ryzyko jest małe. Warto jednak sprawdzić kartę
   `lpiccinelli/unidepth-v2-vits14` i w razie potrzeby poprawić README.
8. **Prowadząca.** Czy zgadza się na wariant D jako rozszerzenie i czy chce klatek na sekundę z laptopa, czy
   z Colaba (GPU)? Od tego zależy, na czym robimy pomiar szybkości.
