# Zmiany merytoryczne w sprawozdaniu 2: lista do weryfikacji

> Kopia robocza z 9 grudnia 2026 r., dodana do repozytorium bez zmian treści poza jednym: usunęliśmy link do
> dokumentu Google i szczegóły, które w publicznym repozytorium wskazywałyby niezamazane obrazy STF albo
> ustawienia udostępniania. Uporządkowana wersja wniosków: [Weryfikacja po sprawozdaniu 2](../Weryfikacja%20po%20sprawozdaniu%202.md).

## Kontekst dla weryfikującego

- **Dokument:** „Sprawozdanie 2 - szacowanie odległości do pojazdów (wersja 3)” w Google Docs (link poza repozytorium)
- **Repozytorium (tylko do czytania):** `/Users/kjubig/repos/wk-projekt`. Źródło liczb to `docs/raport912/Sprawozdanie 2.md` (dalej `.md`), stan po commicie 07bc9ff. Wyniki są w `results/`.
- **Co się stało:** 9.12 ok. 00:30–01:00 Claude wprowadził w wersji 3 około 205 sugestii (głównie językowych) i odpowiedział na 58 komentarzy. Stan na 9.12, 13:00: **wszystkie sugestie są zaakceptowane**. Później zmieniono tylko blok z autorami w nagłówku (dopisany numer 193178).
- **Zakres tej listy:** tylko zmiany **merytoryczne**, czyli to, co zmienia albo dodaje twierdzenia o danych, kodzie, metodach, liczbach i planach. Zmian czysto językowych (szyk, przejścia, „nasza sieć” → „Depth Anything V2”, „M1 wysokość” → „geometria oparta na wysokości auta”, „KITTI train/val” → „część treningowa/walidacyjna”) tu nie ma.
- **Odwołania `plik:wiersz`** sprawdzono 9.12 po południu na repo w stanie 07bc9ff. Liczby z A1, B23, B24 i D8 przeliczono ponownie z plików CSV i się zgadzają.
- **Liczby w tabelach** są niezmienione. Tabele 3.1–3.3 zgadzają się z `results/`, co sprawdzono na plikach CSV.
- **Oznaczenia:** **[ZMIANA]** to zmieniony sens istniejącego zdania, **[NOWE]** to dopisane twierdzenie, **[USUNIĘTE]** to usunięta treść. „Źródło” mówi, skąd wzięto treść, a „Sprawdzić” mówi, co wymaga weryfikacji.

---

## A. Najważniejsze do sprawdzenia (ryzyko błędu merytorycznego)

### A1. [NOWE] Nowa liczba, której nie ma w `.md`: M1 wysokość lepsza od Depth Anything V2 na KITTI
- **Rozdz. 3.1:** „Jest też nieco dokładniejsza od Depth Anything V2, o 1,9 punktu (przedział od 0,3 do 3,5).”
- **Uwaga:** to zdanie było już w wersji 3 przed sugestiami, ale jego źródła nie ma w `.md` ani w skryptach.
- **Źródło:** Claude przeliczył je z `results/kitti/val_A.csv`. Losowanie pojedynczych klatek, 2000 razy, ziarno 0, ta sama funkcja co w `scripts/bootstrap.py:39–52`. Wynik: +1,87 (0,29–3,50), 87 klatek.
- **Sprawdzić:** czy chcemy podawać liczbę, której nie generuje żaden skrypt. `bootstrap.py:26` liczy „A − M1 height” dla wariantów, ale dla KITTI tylko wraz z B i C.

### A2. [NOWE] Plany niezgodne z `docs/Plan implementacji v2.md`
Na prośbę z komentarzy dopisano zapowiedzi, które kłócą się z rozdziałem 7 planu v2 („Co odpuszczamy”).
- **2.3 (Depth Anything V2):** „Wersję Small wybraliśmy, bo da się ją douczyć na laptopie, a zależnie od wyników rozważymy też większą.”
- **2.3 (UniDepth V2):** „Nie douczamy jej, ale zależnie od wyników rozważymy też jej większą wersję.”
- **4.3:** nowy punkt „Większe wersje Depth Anything V2 i UniDepth V2, jeśli wyniki wersji Small okażą się za słabe.”
  - Plan v2, wiersz 164: „Większe wersje sieci, strojenie ustawień douczania, cały SHIFT…” są wśród rzeczy, które odpuszczamy.
- **3.3:** „Przygotowaliśmy cztery listy klatek…, a jeśli wyniki douczania będą niejednoznaczne, w następnym etapie je powiększymy.”
- **4.2:** „Jeśli wyniki będą niejednoznaczne, dołożymy też kolejne klatki z SHIFT.”
- **1:** przy tabeli zbiorów i w **5**: „…a jeśli będzie trzeba, także z SHIFT / także listy SHIFT.”
  - Plan v2, wiersz 166: „Powiększanie walidacji SHIFT” jest odpuszczone. `docs/Etap 6 - warianty A B C.md:202–203` mówi z kolei, że „pierwszym krokiem będzie więcej sekwencji mgły”, jeśli STF da wynik niejednoznaczny.
- **Sprawdzić:** czy zespół chce te zapowiedzi. Jeśli tak, trzeba zaktualizować plan v2.

### A3. [ZMIANA] Wysokości aut w M1 wysokość to nie „średnie z etykiet”
- **2.2, przed:** „To średnie z etykiet KITTI train.”
- **Po:** „To typowe wysokości, a inne zestawy dawały na części treningowej KITTI większy błąd.”
- **Źródło:** `.md:107–109`, `scripts/three_methods.py:28–30`, `docs/Wyniki KITTI.md:72`. Średnie z etykiet to 1,53 / 2,2 / 3,4 m, a 2,6 m to wartość pośrednia.
- **Sprawdzić:** skąd jest 3,2 m dla autobusu, bo repo tego nie podaje.

### A4. [ZMIANA] Skalowanie KITTI to powiększenie, nie zmniejszenie
- **2.3, przed:** „Tak właśnie wyglądają klatki KITTI po zmniejszeniu do wysokości 518 pikseli.”
- **Po:** „…po przeskalowaniu do wysokości 518 pikseli.”
- **Źródło:** KITTI ma 375 wierszy, więc 518 to powiększenie (`.md:161–164`). W `.md:162` jest ten sam błąd („po zmniejszeniu”) i warto go poprawić.

### A5. [ZMIANA] SHIFT: mapy głębi nie dla „każdej klatki”
- **3.3, przed:** „…w symulatorze jazdy CARLA, więc dla każdej klatki znamy dokładną mapę głębi.”
- **Po:** „…więc jego mapy głębi są dokładne i nadają się do douczania sieci.”
- **Źródło:** `.md:318–319`. Kopia nie ma map głębi dla części walidacyjnej.

### A6. [ZMIANA] Na liście SHIFT val nie liczono „wszystkich metod”
- **3.3, przed:** „Na liście val policzyliśmy już wszystkie metody…”
- **Po:** „…sprawdziliśmy już geometrię i Depth Anything V2 w gotowej, niedouczonej wersji.”
- **Źródło:** SHIFT nie ma LiDAR-u, więc M3 tam nie ma (`.md:232–233`, `results/shift/val_A.log`: m3_lidar 0).

### A7. [ZMIANA] „Poprawka błędu technicznego” dotyczy tylko czarnych pasów
- **3.4 „Po czwarte”, przed:** „To była poprawka błędu technicznego, a nie dobieranie ustawień pod wynik…” Zdanie odnosiło się do obu przypadków: kamery na KITTI val i pasów STF.
- **Po:** „Usunięcie pasów było poprawką błędu technicznego…”
- **Źródło:** wspólna postać obrazu to zmiana metody wymyślona po obejrzeniu KITTI val (`.md:303–306`, `.md:738–741`, `.md:790–791`).

### A8. [ZMIANA] „Najbliższa ściana” → „najbliższy punkt ramki 3D”
- **2.1, przed:** „Kamera widzi przód albo tył auta… do najbliższej ściany ramki 3D.”
- **Po:** „Kamera widzi powierzchnię auta, czyli jego przód, tył albo bok… do najbliższego punktu ramki 3D.” Dopisano też: „Dla auta jadącego przed nami odejmujemy więc połowę długości, a dla stojącego bokiem połowę szerokości.”
- **Źródło:** wzór d = z − |sin(yaw)|·l/2 − |cos(yaw)|·w/2 to najmniejsza głębokość z narożników ramki (`scripts/three_methods.py:60–62`, `docs/Plan implementacji.md:72–73`). Przykład pochodzi z `.md:247–248`.
- **Sprawdzić:** legenda na rysunku 3 (`docs/raport912/rysunki/obszar_ramki.png`) nadal mówi „najbliższa ściana”.

---

## B. Dopisane wyjaśnienia metod i danych (sprawdzić zgodność z kodem)

| # | Rozdz. | Dopisane twierdzenie | Źródło w repo | Uwagi |
|---|---|---|---|---|
| B1 | 2.1 | Próg 0,25 to „domyślna wartość tego detektora”. Tak niski próg przepuszcza fałszywe wykrycia, ale „nie wchodzą one do błędu odległości, bo liczymy go tylko dla ramek połączonych z etykietą”. | `scripts/evaluate.py:113`, `:127–147` (błąd tylko dla dopasowanych ramek) | „Domyślna” pochodzi z dokumentacji Ultralytics, nie z repo. Porównania z innymi progami w repo nie ma. |
| B2 | 2.1 | Definicja IoU: „stosunek części wspólnej obu ramek do całego obszaru, który razem zajmują”. | `evaluate.py:67–74` | — |
| B3 | 2.1 | Nowy akapit „Skąd znamy prawdziwą odległość”: w KITTI i STF „autorzy wyznaczyli te ramki z pomocą LiDAR-u, więc prawdziwa odległość jest tam bardzo dokładnym pomiarem, ale nie ideałem. W SHIFT podaje ją sam symulator, dlatego tylko tam znamy ją bez błędu pomiaru.” Do tego: M3 to nie GT, bo „ramkę 3D dopasowano do całego auta, a M3 bierze tylko punkty LiDAR-u ze środka ramki z YOLO”. | `.md:229–233`, `.md:316–319` | Według suplementu STF ramki oznaczano na wspólnej chmurze **LiDAR + radar**, do 80 m. Mapy głębi SHIFT zgadzają się z ramkami 3D „do około 1 m” (`.md:318`), więc „bez błędu pomiaru” dotyczy etykiet z symulatora, a nie zgodności map z ramkami. |
| B4 | 2.1 | Opis filtra zasłoniętych aut w SHIFT: rzut całej ramki 3D porównywany z ramką 2D; jeśli ramka 2D jest węższa albo niższa o ponad 30%, auto jest pomijane. | `scripts/check_shift.py:40–47`, `evaluate.py:44`, `:151` | W KITTI i STF zasłonięte auta zostają (`.md:262–264`). Tekst tego nie zmienia. |
| B5 | 2.2 | „Obu wartości [f, c_y] nie liczymy sami, tylko odczytujemy je z kalibracji dołączonej do każdego zbioru.” | `three_methods.py:121`, KITTI `calib/*.txt`, SHIFT `intrinsics` w JSON etykiet (`check_shift.py:32`), STF: plik kalibracji z repo autorów (`scripts/fetch_stf.py:122–124`) | Dla STF kalibracja pochodzi z GitHuba autorów, a nie z archiwum zbioru. |
| B6 | 2.2 | „…w tabelach zawsze podajemy oba [warianty M1], żeby sprawdzić, który jest dokładniejszy.” | tabele 3.1–3.3 | Prawda dla wszystkich tabel w dokumencie. |
| B7 | 2.2 | Przy wzorze M1 droga dodano odwołanie [8] (Stein, Mano, Shashua 2003). | — | Sprawdzić, czy to właściwe źródło wzoru Z = f·H/(y_dół − c_y). |
| B8 | 2.3 | Na początku: „Porównujemy trzy gotowe sieci… Jako pierwszą, najważniejszą dla projektu, wybraliśmy Depth Anything V2… W tym sprawozdaniu sprawdzamy ją bez żadnych zmian, a w następnym etapie będziemy ją douczać. Dwie pozostałe, UniDepth V2 i Depth Pro, służą tylko do porównania i ich nie douczamy.” | `docs/Opis projektu.md:20`, `scripts/depth_networks.py:3–7` | — |
| B9 | 2.3 | „Na KITTI, którego zdjęcia są podobne do tych z uczenia, myliła się o 11,5%, ale w próbie na 200 klatkach SHIFT aż o 61%” (przed wspólną postacią obrazu). | `.md:189–196` | 11,5% to KITTI **bez** poprawki, z tej samej tabeli. |
| B10 | 2.3 | „Uzupełnianie nie zaburza przy tym douczania, bo zdjęcia z SHIFT są po przeskalowaniu wyższe niż 518 pikseli i niczego nie trzeba do nich dodawać, a na KITTI dotyczy najwyżej 2% obrazu.” | `.md:176` (KITTI 0–2%), `depth_networks.py:36–49` | Wyliczenie Claude'a: SHIFT f=640, 800 wierszy → 1250 wierszy, horyzont 625, pas 386–904, więc bez dopełnienia. Douczanie odbywa się tylko na SHIFT (`scripts/finetune.py`). |
| B11 | 2.3 | STF: „Na zdjęciach z STF nie uczymy sieci, więc uzupełnianie nie zaburza douczania. Może jednak wpływać na wyniki testu, co sprawdzimy w następnym etapie.” | `.md:820` (plan: dopełnianie odbiciem na części dev) | — |
| B12 | 2.3 | UniDepth V2: macierz kamery to „ogniskowa i położenie osi optycznej w pikselach”. „Pomijamy… triton i xformers, bo do liczenia głębi nie są potrzebne.” | `depth_networks.py:64–67` (P[:3,:3]), `README.md:132–134` | Wcześniejsza wersja zdania (z `.md:201–203`): triton nieużywany, xformers tylko przyspiesza na NVIDIA. Sens ten sam, mniej szczegółów. |
| B13 | 2.3 | Depth Pro: „Obie te sieci znają kamerę, dlatego nie potrzebują wspólnej postaci obrazu.” | `depth_networks.py:64`, `:75` | To było już w wersji 3. Uwaga: Depth Pro ściska obraz do kwadratu 1536×1536 (`docs/Etap 3 - druga sieć głębi.md:62–63`). |
| B14 | 2.3 | „Na razie sprawdzamy je tylko na KITTI, bo na tym zbiorze uruchamialiśmy i dopracowywaliśmy metody, a na STF zrobimy to w następnym etapie.” | `.md:763`, `.md:816` | **Uzasadnienie dopisał Claude.** Faktycznym powodem jest harmonogram (na 9.12: „sieci głębi na KITTI”). Do potwierdzenia. |
| B15 | 2.4 | „Kalibracja podaje jego położenie względem kamery… rzutujemy na obraz za pomocą tej samej ogniskowej i osi optycznej co w rozdziale 2.2.” | `three_methods.py:43–57`, `:142–149` | Rzutowanie używa całej macierzy P (z przesunięciem P[:,3]), nie tylko f i c_y. Uproszczenie. |
| B16 | 2.4 | Skąd błędy M3: „mediana punktów ze środka ramki nie musi odpowiadać najbliższemu punktowi auta, a czasem w ten obszar trafia słup albo inne auto”. Liczby: „mediana różnicy między LiDAR-em a etykietą wynosi 0,24 m na KITTI i od 0,30 do 0,38 m na STF”. | `.md:224–225`, `.md:307–308`, `.md:384–389` | Na KITTI liczone dla aut z co najmniej 10 punktami (`check_kitti.py`), na STF z co najmniej 3 (`check_stf.py:79`), w obu przypadkach dla aut w pełni widocznych. Tekst mówi „dla dobrze widocznych aut”. |
| B17 | 2.5 | Opis bootstrapu: „2000 razy układamy test na nowo: losujemy ze zwracaniem tyle samo nagrań STF (na KITTI pojedynczych klatek)… Jeśli w całym przedziale lepsza jest ta sama metoda, uznajemy różnicę za pewną. Jeśli przedział obejmuje zero… nie wskazujemy lepszej.” | `scripts/bootstrap.py` | „Pewna” to skrót od „przedział 95% nie obejmuje zera”. Statystycznie to uproszczenie i warto rozważyć „wyraźna”. SHIFT (losowanie sekwencji) nie jest wspomniany. |
| B18 | 3.1 | „Klatki KITTI są podzielone na część treningową, na której dobieraliśmy ustawienia metod, i walidacyjną, na której metody porównujemy… 344 auta, które spełniają warunki z rozdziału 2.1 (do 80 m, ucięte przez krawędź obrazu najwyżej w 30%).” | `results/kitti/val_A.csv` (344 po filtrze, 384 wszystkich do 80 m) | Część walidacyjna posłużyła też do decyzji (A7). Zdanie tego nie przeczy, bo 3.4 to opisuje. |
| B19 | 3.1 | Waymo, Argoverse2 i A2D2 opisane jako zbiory „które powstały do badań nad autonomiczną jazdą”. | `.md:464` (same nazwy) | Opis z wiedzy ogólnej. |
| B20 | 3.2 | Wyjaśnienie mnożnika: „Gdyby myliła się zawsze w tę samą stronę i o tyle samo procent, wystarczyłoby pomnożyć wszystkie jej wyniki przez jedną stałą liczbę… najlepszy taki mnożnik wynosi 1,01.” | `evaluate.py:152` (mediana gt/est), `results/stf/evaluate_A.txt` (×1,014) | „Najlepszy” oznacza medianę stosunku, a nie optimum AbsRel. |
| B21 | 3.2 | M1 droga: „…powyżej 40 m myli się o 25–31% i w każdej pogodzie zaniża odległość, o 18–21%.” | `.md:599–600` | Zakres −18 do −21% dotyczy **tylko aut powyżej 40 m**, a zdanie może sugerować wszystkie odległości. To było już w wersji 3. |
| B22 | 3.2 | Przyczyna zaniżania M1 droga: „Możliwe więc, że droga lekko opada albo że kamera jest odrobinę pochylona, czego nie uwzględnia kalibracja. W obu przypadkach horyzont leży niżej, niż zakładamy…” | `.md:600–604` | Z tekstu wypadło zastrzeżenie z `.md:603–604`: dopasowana prosta przewiduje −25% przy 60 m, czyli więcej niż −18% w tabeli, więc „nie wyjaśnia wszystkiego”. Rozważyć przywrócenie. |
| B23 | 3.2 | LiDAR: „W gęstej mgle LiDAR dał co najmniej trzy punkty tylko dla 47% znalezionych aut powyżej 40 m, a w dobrej pogodzie dla 62%.” | tabela 3.2, `results/stf/test_A.csv` (22/47 i 90/146) | Sens bez zmian, doprecyzowane, co znaczy „zwraca wynik”. |
| B24 | 3.2 | YOLO: „w każdej pogodzie pomija on głównie auta mocno zasłonięte (74–94% pominiętych)”. | `.md:705` | Claude potwierdził na `results/stf/test_A.csv`: occluded ≥ 2 wśród pominiętych to 78 / 94 / 74 / 90% (dobra / lekka mgła / gęsta mgła / śnieg). Według suplementu STF poziom 2 to >40%, a `scripts/check_stf.py:55` opisuje poziom 3 jako „unknown”, choć według suplementu to >80%. |
| B25 | 3.3 | „Zgodnie z założeniami projektu bierzemy tylko sekwencje nagrane w dzień, żeby wpływ pogody nie mieszał się z wpływem ciemności.” | `docs/Plan implementacji.md:131–133` („porównywalna pora dnia (propozycja: tylko dzień)”), `.md:775–776` | Uzasadnienie lekko rozwinięte. |
| B26 | 3.3 | „Tabela obejmuje wszystkie auta do 80 m razem, a podział na odległości pokażemy przy wynikach douczania.” Wyjaśniono znak: „+33 oznacza, że sieć podaje odległość średnio o 33% za dużą”. | `results/shift/val_A.log` | Zapowiedź prezentacji dopisał Claude. |
| B27 | 3.4 | Porównanie tylko metod kamerowych: „LiDAR jest punktem odniesienia, dlatego porównujemy tu tylko metody, które korzystają z samej kamery.” Kolejność na KITTI: UniDepth V2 6,9%, M1 wysokość 9,4%, Depth Anything V2 11,2%. | tabela 3.1 | — |
| B28 | 3.4 | Kontrast: „na zdjęciach STF gęsta mgła obniża kontrast obrazu o mniej więcej 30%, a mgła w SHIFT o około połowę.” | `.md:679–680` (27% i 48%), `docs/Plan implementacji v2.md:55–56` (32% i 54%) | Dwa źródła się różnią i nie ma skryptu w `scripts/`. To było już w wersji 3. |
| B29 | 3.4 | Nowy akapit: „Do wyjaśnienia zostają dwie sprawy: skąd bierze się błąd sieci zależny od odległości oraz czy geometria oparta na położeniu auta na drodze zaniża odległości na STF przez niedokładną kalibrację kamery.” | `.md:592–593`, `.md:600–604`, `.md:818–820` | **Rozjazd z `.md`.** Według `.md:600–602` przyczyną zaniżania jest opadająca droga albo pochylona kamera, a nie niedokładna kalibracja. Według `.md:818–820` przyczyny błędu zależnego od odległości szukamy w wysokości kamery STF (1,24 m wobec 1,65 m w KITTI) i w uzupełnianiu brzegów (odbicie zamiast powtórzenia krawędzi). |
| B30 | 3.4 | „Po trzecie”: 8 klatek nocnych, 15,6% → 15,1% i 12,9% → 13,2%, jedna klatka dobrej pogody na liście `rain`. „W teście końcowym wymienimy wszystkie te klatki.” | `.md:353–359` | `.md:812` mówi o wymianie **5** klatek, a `.md:353–359` wymienia 9. To było już w wersji 3. |
| B31 | 4.1 | „mamy… pierwsze douczone warianty, każdy na razie po jednym przebiegu”; „douczenie na mgle i deszczu pomaga we mgle z symulatora, ale na prawdziwych zdjęciach z STF nie daje wyraźnej przewagi nad wariantem A”. | `.md:652–659`, `.md:788–789` | Usunięto „na razie” przed „wyraźnej przewagi”. Uwaga: w gęstej mgle C jest **gorszy** od A o 2,2 punktu, a przedział (od 1,2 do 4,3) nie obejmuje zera (`.md:647`). Sformułowanie „nie daje przewagi” jest łagodne. |
| B32 | 4.3 | Wariant D: „Poza testem zostaje tylko 35 klatek z gęstą mgłą i 104 z lekką, dlatego sieć uczyłaby się na śniegu i deszczu, a druga jej wersja… dla kontroli na dobrej pogodzie.” | `.md:826–832` | Skrócone. |

---

## C. Usunięta treść merytoryczna

| # | Rozdz. | Co usunięto | Powód |
|---|---|---|---|
| C1 | 3.2 | Cały akapit o szybkości: „Na laptopie z procesorem Apple M5, dla obrazu 1920×1024, YOLO potrzebuje 124 ms na klatkę, nasza sieć 189 ms, a obliczenie z LiDAR-u 2 ms. Daje to około 8 klatek na sekundę dla M1 i M3 oraz 3,2 klatki na sekundę dla M2.” | Na prośbę z komentarza. Liczby są w `results/stf/evaluate_A.txt` i `.md:580–581`. Plan wymienia „liczbę klatek na sekundę” wśród miar (`docs/Plan implementacji.md:150–151`), więc trzeba ją pokazać w tabelach końcowych. |
| C2 | 4.2 | „…a różnice sprawdzimy tak samo jak w tym sprawozdaniu, losując całe nagrania.” | Skrócenie. Bootstrap po nagraniach nadal jest w planie (`.md:801`). |
| C3 | 4.2 | „Obecne 400 klatek zostaną w teście i podamy je też osobno.” | Skrócenie. Jest w `.md:813–814`. |
| C4 | 4.2 | Numery klatek KITTI „(na przykład 101–500)” → „na większej liczbie nowych klatek z części walidacyjnej”. | Skrócenie. Jest w `.md:815`. |
| C5 | 4.2 | Nazwy list STF dla części dev (`train_clear_day`, `val_clear_day`) i „zaniżanie przez M1 drogę” → „czy wpływa na niego uzupełnianie brzegów obrazu i czy kalibracja kamery jest dokładna”. | **Rozjazd z `.md`.** `.md:818–820` mówi, że na części dev sprawdzimy przyczynę błędu zależnego od odległości (wysokość kamery STF 1,24 m wobec 1,65 m, uzupełnianie odbiciem). „Dokładność kalibracji” to sformułowanie Claude'a (por. B29). |
| C6 | 4.2 | Colab i Dysk Google z punktu o powtarzalności. | Skrócenie. Jest w `.md:821–822` i w planie v2, 5.6. |
| C7 | 4.2 | Z 13.01: „z liczbą aut i nagrań i z przedziałami”, „w podziale na pogodę” przy wykryciach, „sekwencja SHIFT we mgle”. | Skrócenie (`.md:801–806`). |
| C8 | 4.3 | Wariant D: liczba nagrań (8), opis D-dobra / D-zła (600 klatek) i zdanie o gęstej mgle jako warunku spoza uczenia. | Skrócenie (`.md:826–832`). |
| C9 | 4.3 | Wzór D0: „log d = a + b · log d̂” → „Prosta poprawka odległości podawanych przez sieć”. | Skrócenie (`.md:831–832`). |

---

## D. Twierdzenia, które padły tylko w odpowiedziach na komentarze

Te treści są w wątkach komentarzy (z prefiksem „Claude:”), a nie w tekście sprawozdania. Warto je sprawdzić, bo zespół mógł się na nich oprzeć.

| # | Komentarz (cytowany fragment) | Twierdzenie | Źródło / status |
|---|---|---|---|
| D1 | „Sama kamera LiDAR-u nie zastąpi…” | LiDAR różni się od etykiet o 3,3% na KITTI i 3,5–6,4% na STF. | Tabele 3.1 i 3.2, OK. |
| D2 | Pytanie o dokładność GT | Mapa głębi SHIFT zgadza się z ramkami 3D do ok. 1 m; mediana LiDAR − etykieta 0,24 m (KITTI) i 0,30–0,38 m (STF). | `.md:318`, `:307–308`, `:384–387`. |
| D3 | Zamazywanie zdjęć STF | „Licencja STF dotyczy… badań i nauki, a przy publikacji zdjęć wymaga, żeby ludzi i tablic nie dało się rozpoznać.” | `.md:339–340`, `docs/Plan implementacji.md:194–195`. Plik `terms_of_use` w repo autorów sprawdzono tylko pobieżnie. |
| D4 | Próg 0,25 | 0,25 to domyślny próg Ultralytics. „W repo nie ma porównania z innymi progami.” | Dokumentacja Ultralytics. Brak porównania potwierdzony w `scripts/`. |
| D5 | Wzór na najbliższą ścianę | Wzór zgadza się z `nearest_face` w `three_methods.py:60–62`. | OK. |
| D6 | Liczba aut KITTI | „wszystkich do 80 m jest 384” | `results/kitti/val_A.log` („384 labelled vehicles within 80 m”). |
| D7 | Uzupełnianie brzegów | Zamiana czarnych pasów na powtórzony obraz obniżyła błąd A w gęstej mgle z 16,2% do 13,0%. | `.md:736`, `:747`. |
| D8 | YOLO we mgle | Mocno zasłonięte auta (occluded ≥ 2) to 34% oznaczonych w dobrej pogodzie i 17% we mgle. | **Nowe wyliczenie Claude'a** z `results/stf/test_A.csv` (tabela główna; lekka i gęsta mgła po 17%, śnieg 33%). Nie ma go w `.md`. |
| D9 | Tabela SHIFT bez podziału na odległości | „we mgle powyżej 40 m jest tylko 19 aut” | `.md:486`, `:505–506`. |
| D10 | Nocne klatki SHIFT | „plan implementacji nie przewiduje osobnych wyników dla nocy” | `docs/Plan implementacji.md:228`. |
| D11 | Odwołania [1]–[9] | „licencja STF i tak wymaga cytowania artykułu [1]” | Nie sprawdzono w repo. Do potwierdzenia w warunkach STF. |

---

## E. Inne rzeczy zauważone przy okazji (poza tekstem sprawozdania)

- **Udostępnianie dokumentu Google:** do ustawienia tylko dla zespołu.
- **Zdjęcia STF w historii gita:** historia gita do uporządkowania; decyzja w [Weryfikacji](../Weryfikacja%20po%20sprawozdaniu%202.md), rozdz. 5.
- **Legendy rysunków:** na rysunku 3 jest „najbliższa ściana”, a na rysunku 4 „horyzont w wierszu 239”. Tekst używa teraz „najbliższego punktu” i „pikseli od góry”, a podpis rysunku 4 wyjaśnia słowo „wiersz”.
- **Odwołania [1]–[9]** dodano w tekście: [1] STF, [2] KITTI, [3] SHIFT, [4] Depth Anything V2, [5] UniDepth V2, [6] Depth Pro, [7] Virtual KITTI 2, [8] Stein i in. (wzór M1 droga), [9] YOLO26.
