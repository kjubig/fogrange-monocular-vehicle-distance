# Sprawozdanie 2: szacowanie odległości do pojazdów z pojedynczej kamery w trudnych warunkach pogodowych

Łukasz Kubik, Paweł Mroczek. Wizja komputerowa, projekt. Termin: 9 grudnia 2026 r.

> **Stan na 8 grudnia 2026 r.** Liczby pochodzą z kodu w repozytorium
> [`fogrange-monocular-vehicle-distance`](https://github.com/kjubig/fogrange-monocular-vehicle-distance);
> polecenia do każdej tabeli są w rozdziale 13.
> Na slajdzie 10 prezentacji 1 ten termin nazwano „Prezentacja 2”, a w ustaleniach z 3 listopada mowa
> o sprawozdaniu do 23:59.

**W skrócie.** Porównaliśmy trzy sposoby mierzenia odległości do aut: geometrię (M1), sieć głębi (M2) i LiDAR
(M3). Liczyliśmy na trzech zbiorach: KITTI (dobra pogoda), SHIFT (symulator) i Seeing Through Fog (prawdziwa mgła,
śnieg i deszcz). Sieć głębi douczyliśmy na symulowanej mgle i deszczu. **Na symulatorze douczenie wyraźnie pomaga
we mgle** (błąd 34% → 16%), a **na prawdziwej mgle nie daje zysku** wobec sieci gotowej (w gęstej mgle 15,1%
wobec 13,0%). Powód wydaje się prosty: prawdziwa mgła w dzień prawie nie pogarsza gotowej sieci, więc douczenie
nie ma czego naprawiać. Tyle samo douczenia na dobrej pogodzie z symulatora szkodzi na prawdziwych zdjęciach,
wyraźnie we mgle, a dane ze złą pogodą większość tej szkody znoszą. Każdy wariant douczyliśmy raz, więc różnice
między wariantami nie obejmują losowości douczania (rozdział 11). Na STF bez LiDAR-u najlepiej wypada prosta
geometria z wysokości ramki (w dobrej pogodzie i lekkiej mgle); w śniegu i gęstej mgle nie różni się istotnie od
gotowej sieci. Na KITTI najdokładniejsza bez LiDAR-u jest inna gotowa sieć, UniDepth V2 (błąd 7% wobec 11% naszej
sieci); na STF policzymy ją w następnym etapie. Po drodze znaleźliśmy i poprawiliśmy usterkę w przygotowaniu obrazów STF, która zawyżała
błąd sieci we mgle (rozdział 9); wniosek się przez nią nie zmienił.

## 1. Cel i pytanie

Chcemy wiedzieć, jak daleko jest auto przed nami, mając tylko obraz z jednej kamery, także we mgle, w deszczu
i w śniegu. Porównujemy trzy sposoby pomiaru odległości i sprawdzamy, jak pogarsza je zła pogoda.

Główny wkład projektowy to dostrojenie (douczenie) sieci głębi Depth Anything V2 Metric na symulowanych obrazach
z mgłą i deszczem. Sprawdzamy hipotezę: **sieć douczona na symulowanej złej pogodzie myli się mniej w złej pogodzie
niż sieć gotowa i niż sieć douczona tak samo długo, ale na dobrej pogodzie.** Wynik negatywny też jest wynikiem.

Ten etap obejmuje (slajd 10 prezentacji 1, termin 9.12):

| Zaplanowane na 9.12 | Stan |
| --- | --- |
| Sieci głębi na KITTI | zrobione: Depth Anything V2 Metric, UniDepth V2 i dodatkowo Depth Pro (rozdział 8.1) |
| STF: wyniki pogoda × odległość | zrobione: 400 klatek, 4 rodzaje pogody (rozdziały 6.3 i 8.4) |
| SHIFT: podział na uczenie i walidację | zrobione (rozdział 6.2) |
| Z planu na 5.01: douczenie wariantów B i C, test na KITTI i STF | zrobione przed terminem (rozdziały 7 i 8) |

## 2. Przebieg pomiaru w skrócie

Każda klatka przechodzi tę samą drogę. Wszystkie trzy metody dostają **te same ramki** z detektora, więc
porównujemy sposób liczenia odległości, a nie jakość wykrywania.

```mermaid
flowchart LR
    I[Obraz z kamery] --> Y[YOLO: ramki aut]
    Y --> M1[M1 geometria: wzór kamery]
    Y --> M2[M2 sieć głębi: mediana mapy głębi w środku ramki]
    Y --> M3[M3 LiDAR: mediana punktów w środku ramki]
    I --> N[Sieć głębi: mapa głębi całego obrazu] --> M2
    L[Chmura punktów LiDAR] --> M3
    M1 & M2 & M3 --> D[Dopasowanie do oznaczonych aut]
    G[Etykiety 3D: prawdziwa odległość] --> D
    D --> E[Błąd w podziale na pogodę i odległość]
```

## 3. Wykrywanie aut: YOLO

- **Model:** YOLO26m (Ultralytics), wagi uczone na zbiorze COCO. Bez douczania.
- **Klasy:** z 80 klas COCO bierzemy trzy: `car`, `truck`, `bus`.
- **Ustawienia:** obraz skalowany do 1280 pikseli szerokości, próg pewności 0,25.
- **Wynik:** prostokątna ramka (ang. *bounding box*) `x1, y1, x2, y2` w pikselach i klasa dla każdego auta.

Detektor jest wspólny dla wszystkich metod. Jeśli YOLO nie znajdzie auta, żadna metoda go nie zmierzy. Dlatego
skuteczność wykrywania podajemy osobno (rozdział 5.4).

## 4. Trzy metody pomiaru odległości

Wszystkie metody korzystają z modelu kamery otworkowej. Kalibracja kamery daje macierz projekcji P (3×4), z której
bierzemy:

- **f:** ogniskową w pikselach (`P[1,1]`); mówi, ile pikseli zajmuje na obrazie przedmiot o danej wielkości;
- **c_y:** wiersz obrazu, przez który przechodzi oś optyczna (`P[1,2]`). Dla poziomo ustawionej kamery to linia horyzontu.

Punkt (X, Y, Z) w układzie kamery (X w prawo, Y w dół, Z do przodu) trafia na obraz w miejsce
u = f · X / Z + c_x, v = f · Y / Z + c_y. Głębia Z to **odległość wzdłuż osi kamery**, i taką odległość mierzymy.

### 4.1 M1: YOLO + geometria

Dwie odmiany; obie liczą się bez żadnej sieci, wyłącznie z ramki i kalibracji.

**Odmiana „droga”: z dolnej krawędzi ramki.** Zakładamy, że droga jest płaska, a kamera pozioma i zawieszona
na wysokości H. Dolna krawędź ramki to miejsce, gdzie koła stykają się z drogą, czyli punkt o współrzędnej Y = H.
Ze wzoru na rzut v = f · H / Z + c_y wychodzi:

```math
Z = \frac{f \cdot H}{y_{\text{dół}} - c_y}
```

Im bliżej horyzontu leży dół ramki, tym mniejszy mianownik i tym dalej auto. Przy horyzoncie jeden piksel oznacza
kilka metrów, a w mianowniku pojawia się liczba bliska zeru. Na części treningowej KITTI dawało to wartości
rzędu 1478 m zamiast 65 m. Dlatego wynik **ograniczamy do 80 m** (tyle sięga sieć głębi), a ramki z dołem nad
horyzontem nie dostają wyniku.

Wysokość kamery: KITTI 1,65 m (z opisu zbioru), SHIFT 1,6 m (z etykiet), STF 1,24 m (z opisu czujników autorów;
oznaczone auta stoją na y = 1,24–1,26 m).

**Odmiana „wysokość”: z wysokości ramki.** Auto o typowej wysokości h zajmuje na obrazie h_ramki pikseli:

```math
Z = \frac{f \cdot h_{\text{klasy}}}{h_{\text{ramki}}}, \qquad h_{\text{ramki}} = y_2 - y_1
```

Typowe wysokości: auto 1,52 m, ciężarówka 2,6 m, autobus 3,2 m. W etykietach KITTI auta mają średnio 1,53 m,
furgonetki 2,2 m, a ciężarówki 3,4 m. YOLO nazywa furgonetki i ciężarówki tak samo (`truck`), więc dla tej klasy
bierzemy wartość pośrednią. Inne zestawy wysokości dawały na części treningowej KITTI większy błąd.

**Słabe strony:** odmiana „droga” psuje się na pochyłej drodze i przy przechyle kamery, a odmiana „wysokość”
przy nietypowych autach i przy ramkach uciętych albo zasłoniętych.

### 4.2 M2: sieć głębi

**Co to jest.** Sieć głębi z jednej kamery (ang. *monocular depth estimation*) dostaje zwykły obraz RGB i zwraca
mapę głębi: dla każdego piksela odległość w metrach. Uczy się tego z bardzo wielu obrazów, dla których znano
prawdziwą głębię. Wnioskuje z wielkości znanych przedmiotów, perspektywy, zasłaniania i tekstur.

**Nasz model: Depth Anything V2 Metric Outdoor, wersja Small.**

| Cecha | Wartość |
| --- | --- |
| Budowa | koder DINOv2 ViT-S (transformer dzielący obraz na kwadraty 14×14 pikseli) i dekoder DPT, który składa mapę głębi |
| Liczba parametrów | 24,8 mln |
| Na czym uczony | Virtual KITTI 2: symulowana kopia scen KITTI z dokładną głębią |
| Zasięg | do 80 m |
| Wejście | obraz o wysokości 518 pikseli |
| Parametry kamery | **nie dostaje ich** |
| Źródło | `depth-anything/Depth-Anything-V2-Metric-Outdoor-Small-hf` (Hugging Face) |

Wybraliśmy wersję Small, bo da się ją douczyć na laptopie, a całe porównanie A, B i C wymaga kilku douczeń.

**Odległość auta z mapy głębi: obszar w środku ramki.** Mapa głębi ma odległość dla każdego piksela, a my
potrzebujemy jednej liczby na auto. Bierzemy:

1. **środkowe 40% ramki**, czyli prostokąt o 40% szerokości i 40% wysokości ramki, o tym samym środku (żółty
   prostokąt na rysunku 1). Brzegi ramki zawierają drogę, tło za autem i sąsiednie auta, a środek to prawie
   wyłącznie tył lub bok auta;
2. **medianę** głębi pikseli w tym obszarze. Mediana nie zmienia się, gdy kilka pikseli trafi w tło albo szybę,
   przez którą sieć „widzi” dalej.

Na części treningowej KITTI sprawdziliśmy obszary od 20% do 100% ramki. Błąd zmieniał się od 11,6% do 12,3%,
czyli mniej niż różnice między próbkami, więc zostało 40%.

![Rysunek 1](rysunki/obszar_ramki.png)

*Rysunek 1. Jedno auto z klatki KITTI 000008, prawdziwa odległość 18,5 m. (a) Ramka YOLO (biała), jej środkowe 40%
(żółte) i 59 punktów LiDAR-u, które w nie trafiły. (b) Mapa głębi z sieci dla tego samego fragmentu. (c) Rozkład
głębi pikseli w żółtym obszarze. Mediana daje M2 = 19,2 m, punkty LiDAR-u M3 = 18,8 m, a geometria
M1 droga = 17,7 m i M1 wysokość = 18,5 m.*

**Problem kamery i wspólna postać obrazu.** Sieć nie wie, jaką kamerą zrobiono zdjęcie. Uczy się, jak duże są
przedmioty w danej odległości i w którym miejscu obrazu jest droga, dla kamery z danych treningowych. Na innej
kamerze wszystkie odległości wychodzą przeskalowane. Bez poprawki gotowa sieć zawyżała odległości na SHIFT około
dwukrotnie (61% błędu w dobrej pogodzie), a sieć douczona na SHIFT zaniżała je o połowę na KITTI (43% błędu).

Dlatego przed podaniem do sieci każdy obraz sprowadzamy do tej samej postaci (funkcja `prepare`
w `scripts/depth_networks.py`), takiej jak obrazy, na których sieć się uczyła:

1. **wspólna ogniskowa:** skalujemy obraz tak, żeby ogniskowa wynosiła 1000 pikseli. Tyle mają obrazy Virtual KITTI 2
   po zmniejszeniu do wysokości 518 pikseli (725 · 518 / 375 ≈ 1000);
2. **wspólne położenie horyzontu:** wycinamy pas o wysokości 518 wierszy tak, żeby horyzont wypadł w wierszu 239.
   Tam leży w klatkach KITTI po tym samym przeskalowaniu (173 · 518 / 375 ≈ 239). Brakujące wiersze uzupełniamy
   powtórzeniem krawędzi obrazu.

Drugi krok okazał się konieczny. Sama wspólna ogniskowa nie wystarczyła, bo sieć uczyła się wyłącznie na obrazach
o wysokości 518 wierszy i korzysta też z tego, jak wysoko w obrazie leży dany punkt. Pas wyższy niż 518 wierszy dawał
błąd 30% na klatkach, na których sieć miała 7% przy właściwej wysokości.

Mapę głębi z pasa skalujemy z powrotem do rozmiaru zdjęcia. Wiersze, których sieć nie widziała (bardzo wysoko
albo bardzo nisko w obrazie), zostają puste i nie wchodzą do mediany.

**Czarne brzegi obrazów STF.** Kamera STF ma wąski kąt widzenia w pionie, więc jej obraz po sprowadzeniu do
ogniskowej 1000 pikseli ma tylko 435 wierszy zamiast 518, a po odcięciu czarnych brzegów (niżej) 402 wiersze.
Brakujące wiersze (po poprawce 37 u góry i 79 u dołu, czyli 22% wejścia sieci; na KITTI 0–2%) uzupełniamy
powtórzeniem krawędzi obrazu. Zdjęcia STF są jednak wyprostowane z dystorsji obiektywu, przez co mają czarne,
łukowate brzegi: wiersze 0–32 i 979–1023 są w każdej klatce częściowo czarne, a skrajne w 80–92%. W pierwszej
wersji to te czarne wiersze trafiały do uzupełnienia i sieć widziała czarne pasy na około 16% obrazu, czego nie
spotkała ani w uczeniu, ani na KITTI i SHIFT. Teraz do sieci idą tylko wiersze 33–978, a uzupełnienie powtarza
prawdziwy obraz. Wpływ tej poprawki na wyniki opisujemy w rozdziałach 8.4 i 9.

![Rysunek 2](rysunki/wspolna_postac_obrazu.png)

*Rysunek 2. Wspólna postać obrazu. Po lewej zdjęcia z kamer KITTI i SHIFT z horyzontem (żółta linia), po prawej to,
co dostaje sieć: ogniskowa 1000 pikseli, 518 wierszy, horyzont w wierszu 239. Z obrazu SHIFT odcinamy górę nieba i dół obrazu
z maską samochodu.*

| Gotowa sieć (A), błąd odległości do aut | Bez poprawki | Ze wspólną postacią obrazu |
| --- | --- | --- |
| KITTI, dobra pogoda | 11,5% | 11,2% |
| SHIFT, dobra pogoda | 60,8% | 12,5% |
| SHIFT, deszcz | 91,4% | 19,5% |
| SHIFT, mgła | 135,4% | 39,9% |

*Pomiar z próby na 200 klatkach SHIFT (etap 5). Na KITTI nic się nie zmienia, bo to „domowa” kamera sieci.*

**Druga sieć, do porównania: UniDepth V2** (Piccinelli i in., 2025) w wersji Small (`lpiccinelli/unidepth-v2-vits14`),
tej samej wielkości co nasza. W przeciwieństwie do Depth Anything przyjmuje parametry kamery: dostaje cały obraz bez
zmian i prawdziwą macierz kamery z kalibracji. Nie douczamy jej. Nie ma jej w PyPI, więc instalujemy kod autorów
przypięty do jednej wersji (rozdział 13). Z listy zależności pomijamy `triton` i `xformers`: pierwszej kod nie używa,
a druga tylko przyspiesza liczenie na kartach NVIDIA. Na laptopie sieć liczy w pełnej precyzji, a autorzy na kartach
NVIDIA w połówkowej, więc wyniki mogą się różnić od tamtych na poziomie zaokrągleń.

**Dodatkowo Depth Pro** (Apple, `apple/DepthPro-hf`). Duża sieć, która przyjmuje ogniskową kamery. Podajemy jej
prawdziwą ogniskową z kalibracji, a jej wynik zamieniamy na metry tak samo jak w kodzie autorów. Nie douczamy jej.

**Wiersz pomocniczy `m2_scaled`.** Sieć bez wiedzy o kamerze może mylić się o stały czynnik. Dla porównania
podajemy też wynik po jednym wspólnym mnożniku dla całego przebiegu (mediana stosunku prawda / oszacowanie).
To nie jest metoda do użycia w praktyce, bo mnożnik wylicza się z prawdziwych odległości. Pokazuje tylko, ile błędu
zostaje po usunięciu stałej skali.

### 4.3 M3: LiDAR

LiDAR mierzy odległość laserem i daje chmurę punktów 3D. Punkty przenosimy do układu kamery i rzutujemy na obraz
(dla KITTI: x = P2 · R0_rect · Tr_velo_to_cam · X, z plików kalibracji). Bierzemy punkty, które:

- leżą co najmniej 1 m przed kamerą;
- trafiają w **środkowe 40% ramki**, czyli w ten sam obszar co M2.

Odległość auta to **mediana głębi Z tych punktów**. Gdy trafią mniej niż 3 punkty, metoda nie daje wyniku
(dla dalekich aut zdarza się to częściej, bo punkty LiDAR-u rozchodzą się z odległością).

Na części treningowej sprawdziliśmy też większe obszary i 10. percentyl zamiast mediany. Percentyl lepiej trafia
w tył typowego auta, ale częściej łapie słup albo inne auto stojące przed mierzonym, więc średni błąd rośnie.

W STF używamy LiDAR-u Velodyne HDL-64 (najsilniejsze odbicie) i kalibracji autorów w formacie KITTI.

**Ważne zastrzeżenie:** ramki 3D w KITTI i STF oznaczano z pomocą tego samego LiDAR-u. W dobrej pogodzie M3 wypada
więc prawie idealnie z samej konstrukcji pomiaru. W STF jest jeszcze jeden skutek: ramkę 3D dostało tylko to auto,
które LiDAR widział. Auta, których LiDAR nie widział (np. dalekie we mgle), mają tylko ramkę 2D i nie wchodzą do
żadnej tabeli, więc M3 jest oceniany wyłącznie tam, gdzie już zadziałał. SHIFT nie ma LiDAR-u, więc tam M3 nie
liczymy.

## 5. Prawdziwa odległość i sposób oceny

### 5.1 Prawdziwa odległość (GT)

Etykiety podają ramkę 3D auta: środek (x, y, z), wymiary (wysokość, szerokość w, długość l) i obrót wokół osi
pionowej (yaw). Wszystkie trzy metody widzą **powierzchnię** auta, a nie jego środek. Dlatego za prawdę bierzemy
odległość wzdłuż osi kamery do **najbliższej ściany** ramki:

```math
d_{\text{GT}} = z - |\sin(yaw)| \cdot \frac{l}{2} - |\cos(yaw)| \cdot \frac{w}{2}
```

Dla auta jadącego przed nami (yaw = 90°) to środek minus pół długości, dla auta stojącego bokiem (yaw = 0°)
środek minus pół szerokości. Bierzemy auta od 0 do 80 m przed kamerą.

### 5.2 Dopasowanie ramek YOLO do etykiet

Każdą ramkę YOLO łączymy z co najwyżej jedną etykietą tak, żeby suma pokrycia wszystkich par była największa
(algorytm węgierski, `scipy.optimize.linear_sum_assignment`). Para liczy się, gdy ramki pokrywają się co najmniej
w połowie (IoU ≥ 0,5, czyli część wspólna przez sumę). Etykiety bez pary to auta, których YOLO nie znalazł.
Ramki YOLO bez pary (fałszywe wykrycia albo auta bez etykiety) nie wchodzą do błędu odległości.

### 5.3 Które auta są w tabeli głównej

Auto, które w ponad 30% leży poza obrazem, nie wchodzi do tabeli głównej. Jego najbliższa ściana jest
niewidoczna, więc żadna metoda nie może jej zmierzyć. Pozostałe auta są w plikach CSV i w tabelach pomocniczych.

- **KITTI i STF:** obcięcie podaje etykieta (liczba od 0 do 1). Auta zasłonięte przez inne zostają w tabeli
  głównej. Gdyby je odrzucić jak w SHIFT, błąd A na STF zmieniłby się nieznacznie (dobra pogoda 14,2% → 14,0%,
  gęsta mgła 13,0% → 12,3%).
- **SHIFT:** etykiety nie podają ani obcięcia, ani zasłonięcia, a ramka 2D obejmuje tylko widoczną część auta.
  Liczymy to sami: rzutujemy pełną ramkę 3D na obraz i porównujemy z ramką 2D z etykiety. Jeśli widoczna ramka jest
  węższa albo niższa od pełnej o ponad 30%, auto nie wchodzi do tabeli głównej (rozdział 9).

### 5.4 Miary

Dla każdego dopasowanego auta mamy oszacowanie d̂ i prawdę d.

| Miara | Wzór / znaczenie |
| --- | --- |
| AbsRel (główna) | średnia z \|d̂ − d\| / d: typowy błąd w procentach odległości |
| Błąd ze znakiem (bias) | średnia z (d̂ − d) / d: plus oznacza, że metoda pokazuje za daleko |
| RMSE | pierwiastek ze średniej (d̂ − d)², w metrach |
| Odsetek aut z błędem < 10% | ile aut zmierzono z dokładnością lepszą niż 10% |
| δ < 1,25 | odsetek aut, dla których max(d̂/d, d/d̂) < 1,25 |
| Skuteczność wykrywania | odsetek oznaczonych aut, które YOLO znalazł (IoU ≥ 0,5) |
| Klatki na sekundę | szybkość metody razem z YOLO, na laptopie (Apple M5, GPU przez MPS) |

Wszystko liczymy osobno dla przedziałów **0–20 m, 20–40 m i ponad 40 m** oraz dla każdej pogody, i przy każdej
liczbie podajemy, ile aut się na nią składa.

## 6. Zbiory danych

| Zbiór | Pogoda | Prawdziwa odległość | Rola | Ile używamy |
| --- | --- | --- | --- | --- |
| KITTI 3D Object | dobra, prawdziwe zdjęcia | ramki 3D z LiDAR-u | uruchomienie i dopracowanie metod; czy douczenie nie psuje dobrej pogody | 200 klatek (0,6 GB) |
| SHIFT | symulator: dobra, deszcz, mgła | ramki 3D i dokładna głębia z symulatora | douczenie B i C, walidacja | 2400 klatek (1,4 GB) |
| Seeing Through Fog (STF) | prawdziwa mgła, śnieg, deszcz i dobra pogoda | ramki 3D z LiDAR-u | główny test | 400 klatek (1,4 GB) |

Wpływ pogody i douczenia porównujemy zawsze **w obrębie jednego zbioru**, bo zbiory mają różne kamery.

### 6.1 KITTI 3D Object

- Prawdziwe zdjęcia z Karlsruhe, kamera 1242×375 pikseli na wysokości 1,65 m, LiDAR Velodyne HDL-64.
- Etykiety ma tylko 7481 klatek części treningowej. Używamy popularnego podziału na 3712 klatek „train”
  i 3769 „val”, w którym obie części pochodzą z różnych nagrań.
- Pobieramy tylko potrzebne klatki bezpośrednio z oficjalnych archiwów (41 GB w całości), czytając z nich wybrane
  pliki. Wzięliśmy pierwsze 100 klatek z listy train i pierwsze 100 z listy val.
- **Ustawienia metod wybieraliśmy na train**, a val miał służyć tylko do liczb końcowych. Jedno zastrzeżenie:
  w etapie 5 na tych samych 100 klatkach val zobaczyliśmy, że sieć douczona na SHIFT zaniża odległości na KITTI,
  co doprowadziło do wspólnej postaci obrazu (rozdział 4.2). Klatki val nie są więc całkiem „nieoglądane”. Na wynik
  końcowy planujemy świeże klatki val (rozdział 12).
- Sprawdzenie danych: wszystkie klatki dają się wczytać, a dla 242 aut mediana różnicy między LiDAR-em a etykietą
  wynosi 0,24 m (99% aut poniżej 1 m).
- Gotowe kopie KITTI (TensorFlow Datasets, Ultralytics, Kaggle) odrzuciliśmy, bo nie mają LiDAR-u, a kopia
  Ultralytics ma tylko ramki 2D.

### 6.2 SHIFT

- Symulator CARLA: obrazy 1280×800 (ogniskowa 640 pikseli, horyzont w wierszu 400), ramki 2D i 3D oraz dokładne
  mapy głębi. Pogodę (zachmurzenie, deszcz, mgła) i porę dnia ustawia symulator.
- Oficjalne serwery od stycznia 2026 r. nie działają, więc korzystamy z nieoficjalnej kopii na Hugging Face
  (`KevinConnorLee/SHIFT`). Zgadza się z opisem z artykułu (3000 sekwencji treningowych po 500 klatek, 10 klatek
  na sekundę), a mapy głębi zgadzają się z ramkami 3D z dokładnością do około 1 m. Kopia nie ma map głębi dla części
  walidacyjnej ani LiDAR-u.
- Głębia jest zapisana w trzech kanałach PNG (24 bity na 1000 m):
  d = (R + 256 · G + 65 536 · B) / (256³ − 1) · 1000 m.
- Licencja: źródła autorów podają CC BY-SA 4.0 albo CC BY-NC-SA 4.0. Przyjmujemy ostrzejszą, czyli tylko użytek
  niekomercyjny.
- Bierzemy tylko sekwencje dzienne i co 20. klatkę (25 na sekwencję, jedna na 2 sekundy jazdy). Pogodę dzielimy na
  trzy grupy: dobra (bezchmurnie i zachmurzenie), deszcz, mgła.

| Lista | Skąd | Sekwencje | Klatki | Do czego |
| --- | --- | --- | --- | --- |
| B | SHIFT train | 24 w dobrej pogodzie | 600 | douczenie wariantu B |
| C | SHIFT train | 12 we mgle, 12 w deszczu | 600 | douczenie wariantu C |
| holdout | SHIFT train, inne sekwencje | 12 dobra, 6 mgła, 6 deszcz | 600 | śledzenie douczania (gęsta głębia) |
| val | SHIFT val | 12 dobra, 6 mgła, 6 deszcz | 600 | odległość do aut (etykiety 3D) |

### 6.3 Seeing Through Fog (STF)

- Prawdziwe nagrania z jazd po Europie Północnej: kamera 1920×1024, dwa LiDAR-y, ramki 2D i 3D w formacie
  podobnym do KITTI, znaczniki pogody. Około 13,5 tys. oznaczonych klatek, w tym około 1 tys. lekkiej mgły,
  1 tys. gęstej mgły i 4 tys. śniegu lub deszczu. Kamera 1,24 m nad drogą.
- Pobranie wymaga rejestracji z akceptacją autorów. Warunki: tylko badania i nauka, bez przekazywania danych dalej,
  zamazanie ludzi i tablic rejestracyjnych na publikowanych obrazach. Każda osoba z zespołu rejestruje się osobno.
- **Pobieranie.** Po zalogowaniu strona zbioru daje listę linków ważnych 5 dni. Cały zbiór ma około 650 GB
  w archiwach zip podzielonych na części. Spis plików leży na końcu ostatniej części, więc, tak jak dla KITTI,
  czytamy najpierw spis, a potem tylko wybrane pliki: lewą kamerę (8-bitowe PNG), LiDAR HDL-64 i etykiety
  (`scripts/fetch_stf.py`). 400 klatek to 1,4 GB i około 4 minut pobierania. Linki zawierają tymczasowy klucz
  dostępu, więc trzymamy je poza repozytorium (folder `database/`).
- **Skąd wiadomo, jaka jest pogoda.** Według suplementu artykułu STF (rozdziały 1.1 i 1.2) pogodę każdej klatki
  oznaczyli ludzie, wybierając jedną z pięciu wartości: bezchmurnie, deszcz, lekka mgła, gęsta mgła, śnieg. Klatki,
  w których oznaczenie szybko się zmieniało wzdłuż nagrania, autorzy odrzucili jako niepewne. Nie ma progu
  widoczności: granicę między lekką a gęstą mgłą wyznacza ocena człowieka. Z tych oznaczeń autorzy zrobili listy
  w folderze `splits/` repozytorium, a my z nich korzystamy. W zbiorze jest też 1500 klatek ze sztucznej mgły
  w hali (komora mgłowa), ale mają one tylko ramki 2D, więc nie trafiają do naszych tabel. Obejrzeliśmy po kilka
  klatek z każdej grupy: we mgle widać prawdziwą mgłę na drodze. Listy autorów nie są jednak całkiem rozłączne:
  lista `rain` nie dzieli się na dzień i noc i ma klatki wspólne z innymi listami. W naszej próbce 8 klatek grupy
  „śnieg lub deszcz” jest też na listach nocnych (2 na `snow_night`, 2 na `test_clear_night`, 4 na
  `val_clear_night`, te ostatnie z 3 lutego 2018 r., 21:37–21:48), a 1 klatka dobrej pogody jest też na liście
  `rain`. To 9 z 400 klatek. Bez 8 klatek nocnych błąd gotowej sieci w grupie „śnieg lub deszcz” spada z 15,6%
  do 15,1%, a błąd M1 wysokość rośnie z 12,9% do 13,2%, więc wnioski się nie zmieniają. Klatka dobrej pogody ma
  jedno oznaczone auto, którego YOLO nie znalazł, więc nie wpływa na błędy odległości. W teście końcowym
  wymienimy wszystkie te klatki.
- **Wybór klatek.** Bierzemy listy pogody przygotowane przez autorów (folder `splits/` ich repozytorium), dzienne
  (poza listą `rain`, która nie ma podziału na dzień i noc), i z każdej grupy 100 klatek z etykietami, losowanych ze
  stałym ziarnem:

| Grupa | Listy autorów | Klatek na liście | Nagrań na liście | Wzięliśmy klatek |
| --- | --- | --- | --- | --- |
| dobra | `test_clear_day` (część testowa autorów) | 1005 | 95 | 100 |
| lekka mgła | `light_fog_day` | 633 | 79 | 100 |
| gęsta mgła | `dense_fog_day` | 572 | 29 | 100 |
| śnieg lub deszcz | `snow_day`, `rain` | 2293 + 282 | 379 + 59 | 100 |

Śnieg i deszcz łączymy w jedną grupę, tak jak autorzy zbioru. 400 klatek pochodzi ze 180 różnych nagrań.
Wszystkie klatki gęstej mgły pochodzą z dwóch dni (8 i 29 października 2018 r., 18 nagrań, w 17 z nich są auta
w tabeli głównej, a 3 nagrania dają 68% aut), więc ta grupa opisuje raczej dwa konkretne dni z mgłą niż gęstą mgłę
w ogóle.

- **Etykiety** mają kolumny KITTI (klasa, obcięcie, zasłonięcie, ramka 2D, wymiary, położenie, obrót) i kilka
  dodatkowych. Pojazdy to klasy `PassengerCar`, `LargeVehicle` i `Vehicle`. Część pojazdów ma tylko ramkę 2D
  (wysokość −1), więc nie ma prawdziwej odległości i nie wchodzi do tabel.
- **Sprawdzenie danych** (`scripts/check_stf.py`): wszystkie 400 klatek daje się wczytać. Dla w pełni widocznych
  aut porównaliśmy medianę punktów LiDAR-u w środku ramki z odległością z etykiety:

| Grupa | Pojazdy z ramką 3D | Pojazdy tylko z ramką 2D | Różnica LiDAR – etykieta (mediana) | Poniżej 1 m |
| --- | --- | --- | --- | --- |
| dobra | 476 | 249 | 0,36 m | 86% |
| lekka mgła | 191 | 145 | 0,30 m | 92% |
| gęsta mgła | 181 | 104 | 0,38 m | 82% |
| śnieg lub deszcz | 292 | 152 | 0,32 m | 86% |

Kamera, LiDAR, kalibracja i etykiety pasują do siebie. Pojedyncze auta różnią się o 30–45 m, gdy w środek ramki
trafia coś innego niż auto. Od 34% do 43% pojazdów ma tylko ramkę 2D.

- **Obrazy z STF** zostają poza repozytorium, dopóki nie zamażemy na nich ludzi i tablic rejestracyjnych.

## 7. Douczanie sieci głębi: warianty A, B i C

| Wariant | Co to jest |
| --- | --- |
| A | Depth Anything V2 Metric Outdoor Small bez zmian |
| B (kontrola) | A douczony na 600 klatkach SHIFT w dobrej pogodzie |
| C | A douczony na 600 klatkach SHIFT we mgle i w deszczu (pół na pół) |

B i C startują z tej samej sieci i mają identyczne ustawienia, tylko inne klatki. Wariant B pokazuje, ile daje sam
dodatkowy trening na obrazach SHIFT. Różnica między C i B to korzyść z danych ze złą pogodą. B i C to różne sceny,
więc nie twierdzimy, że różni je wyłącznie pogoda.

**Przepis** (`scripts/finetune.py`), według kodu autorów sieci:

- obraz i mapa głębi w tej samej wspólnej postaci co przy ocenie (rozdział 4.2), z której wycinamy losowy kwadrat
  518×518 i w połowie przypadków odbijamy go w poziomie;
- funkcja straty SiLog na pikselach z głębią od 0,001 do 80 m, gdzie g = log d − log d̂:

```math
L = \sqrt{\overline{g^2} - 0{,}5 \cdot \bar{g}^2}
```

- optymalizator AdamW: krok uczenia 5·10⁻⁶ dla kodera i 5·10⁻⁵ dla dekodera, malejący do zera
  ((1 − krok/kroki)^0,9), regularyzacja 0,01;
- 1000 kroków po 4 obrazy (każda klatka użyta średnio około 7 razy), stałe ziarno losowości;
- około 45 minut na wariant na laptopie (Apple M5).

Przebieg douczania, błąd gęstej głębi (AbsRel po pikselach do 80 m) na 100 klatkach `holdout`:

| Krok | B: dobra | B: deszcz | B: mgła | C: dobra | C: deszcz | C: mgła |
| --- | --- | --- | --- | --- | --- | --- |
| 0 (A) | 19,1% | 22,3% | 19,2% | 19,1% | 22,3% | 19,2% |
| 200 | 14,6% | 13,8% | 24,8% | 15,8% | 14,8% | 18,5% |
| 400 | 14,6% | 14,8% | 24,0% | 13,1% | 13,9% | 14,7% |
| 600 | 12,3% | 12,8% | 19,7% | 13,3% | 13,1% | 14,6% |
| 800 | 11,7% | 13,2% | 18,9% | 12,2% | 12,7% | 15,3% |
| 1000 | 11,3% | 12,9% | 18,3% | 12,8% | 13,2% | 16,0% |

W obu wariantach bierzemy sieć z ostatniego kroku, bez wybierania najlepszego momentu, żeby B i C były traktowane
tak samo.

## 8. Wyniki

### 8.1 KITTI, dobra pogoda: trzy metody i trzy sieci głębi

100 klatek z listy val, 344 oznaczone auta. AbsRel, w nawiasie błąd ze znakiem. M2 to Depth Anything V2 (A)
ze wspólną postacią obrazu. UniDepth V2 i Depth Pro to gotowe sieci do porównania (rozdział 4.2), liczone na tych
samych ramkach YOLO.

| Odległość | Aut | YOLO znalazł | M1 droga | M1 wysokość | M2 sieć (A) | UniDepth V2 | Depth Pro | M3 LiDAR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0–20 m | 121 | 92% | 10,3% (+4) | 11,7% (+8) | 10,8% (+6) | 6,5% (−5) | 7,7% (−3) | 3,6% (+2) |
| 20–40 m | 143 | 89% | 21,5% (+5) | 8,3% (+3) | 11,4% (+4) | 6,7% (−3) | 14,1% (−12) | 3,6% (−2) |
| ponad 40 m | 80 | 85% | 19,6% (−6) | 7,6% (0) | 11,7% (+3) | 7,9% (−2) | 17,9% (−16) | 2,3% (−2) |
| wszystkie | 344 | 89% | 17,0% (+2) | 9,4% (+4) | 11,2% (+5) | 6,9% (−3) | 12,6% (−10) | 3,3% (0) |

| Miara (wszystkie odległości) | M1 droga | M1 wysokość | M2 sieć (A) | UniDepth V2 | M3 LiDAR |
| --- | --- | --- | --- | --- | --- |
| RMSE | 9,4 m | 3,5 m | 5,3 m | 3,6 m | 2,8 m |
| Auta z błędem < 10% | 43% | 67% | 56% | 81% | 91% |
| δ < 1,25 | 75% | 94% | 90% | 95% | 96% |

- **LiDAR jest najdokładniejszy** (3%), czego należało się spodziewać, bo etykiety powstały z jego pomocą.
- **M1 wysokość jest stabilna** (8–12%) i nie psuje się z odległością.
- **M1 droga** jest dobra blisko i dwa razy gorsza powyżej 20 m: daleko jeden piksel to kilka metrów, a droga nie jest
  idealnie płaska.
- **Sieć głębi** myli się o około 11% na każdym dystansie i lekko zawyża.
- **UniDepth V2 jest najdokładniejszą metodą bez LiDAR-u** (6,9%, na każdym dystansie 6–8%) i lekko zaniża. Wobec
  naszej sieci (A) to o 4,4 punktu mniej (przedział z losowania klatek: od 3,0 do 5,9), a wobec M1 wysokość o 2,5
  punktu mniej (od 1,3 do 3,7). Sieć ma tę samą wielkość co nasza. Możliwe przyczyny, niesprawdzone: dostaje
  macierz kamery, a uczono ją także na prawdziwych nagraniach z samochodów (m.in. Waymo, Argoverse2, A2D2).
- **Depth Pro** jest lepszy blisko, ale coraz bardziej zaniża dalej; w sumie wypada podobnie jak nasza sieć.
- **Żadnej z trzech sieci nie uczono na prawdziwym KITTI** (według list danych w ich artykułach). Depth Anything V2
  Metric douczono na Virtual KITTI 2, symulowanej kopii KITTI. Depth Pro też widział Virtual KITTI 2 i inne
  symulowane sceny drogowe (tabela 15 jego artykułu). UniDepth V2 uczono na 23 zbiorach bez KITTI.
- Na części train (417 aut) wyniki były podobne: 14,7%, 8,8%, 11,5% i 3,7%; UniDepth V2 ma tam 7,5%.

### 8.2 SHIFT: pogoda × odległość, warianty A, B, C

600 klatek z części walidacyjnej SHIFT. AbsRel M2, w nawiasie błąd ze znakiem. Obok dwie odmiany geometrii, które
nie wymagają uczenia.

| Pogoda | Odległość | Aut | A | B | C | M1 wysokość |
| --- | --- | --- | --- | --- | --- | --- |
| dobra | 0–20 m | 158 | 19,0% (+16) | 9,0% (+7) | 12,3% (+11) | 19,4% |
| dobra | 20–40 m | 150 | 13,2% (−5) | 11,7% (+3) | 11,4% (+2) | 12,5% |
| dobra | ponad 40 m | 179 | 22,3% (−10) | 14,6% (+1) | 12,7% (0) | 11,4% |
| deszcz | 0–20 m | 44 | 23,0% (+10) | 17,6% (+10) | 14,9% (+11) | 8,8% |
| deszcz | 20–40 m | 64 | 24,9% (−22) | 10,7% (+5) | 10,8% (+4) | 14,5% |
| deszcz | ponad 40 m | 74 | 45,2% (−45) | 11,2% (−1) | 12,2% (−4) | 10,8% |
| mgła | 0–20 m | 58 | 32,6% (+33) | 16,7% (+16) | 9,5% (+8) | 17,1% |
| mgła | 20–40 m | 62 | 39,2% (+39) | 38,8% (+39) | 20,6% (+20) | 14,3% |
| mgła | ponad 40 m | 19 | 18,9% (+15) | 22,6% (+22) | 17,4% (+14) | 23,2% |

Wszystkie odległości razem:

| Pogoda | Aut | YOLO znalazł | M1 droga | M1 wysokość | M2: A | M2: B | M2: C |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dobra | 657 | 74% | 12,7% | 14,4% | 18,4% | 11,9% | 12,2% |
| deszcz | 248 | 73% | 10,0% | 11,6% | 32,7% | 12,6% | 12,3% |
| mgła | 249 | 56% | 9,1% | 16,7% | 33,7% | 27,4% | **15,5%** |

![Rysunek 3](../../results/shift/val_variants.png)

*Rysunek 3. Błąd odległości do aut (0–80 m) na walidacji SHIFT dla trzech wariantów sieci i geometrii M1 wysokość.*

- **We mgle pomaga tylko douczenie na złej pogodzie.** C zmniejsza błąd gotowej sieci z 34% do 16%, a B (tyle samo
  treningu, dobra pogoda) tylko do 27%.
- **W deszczu i w dobrej pogodzie B i C są równie dobre** i oba dużo lepsze od A. Tu pomaga samo oswojenie sieci
  z obrazami z symulatora, a nie pogoda w danych.
- **Gotowa sieć myli się w dwie strony:** we mgle zawyża (+33%), w deszczu zaniża (−24%, powyżej 40 m aż −45%).
- **YOLO we mgle nie widzi dalekich aut:** powyżej 40 m znajduje 18% oznaczonych aut wobec 54% w dobrej pogodzie.
  Wiersz „mgła, ponad 40 m” opiera się więc na 19 autach.
- **Geometria wygrywa na SHIFT**, bo miasta w symulatorze są płaskie, a kamera idealnie pozioma. Na prawdziwych
  drogach (KITTI) M1 droga ma 17%, więc tej przewagi nie należy przenosić na rzeczywistość.

**Na ile pewne są różnice.** Auta z jednej sekwencji są do siebie podobne, więc różnice sprawdziliśmy, losując
ze zwracaniem całe sekwencje (2000 losowań, przedział obejmuje 95% wyników; `scripts/bootstrap.py shift val`
i `scripts/bootstrap.py kitti val`, gdzie losujemy pojedyncze klatki):

| Porównanie (0–80 m) | Różnica AbsRel | Przedział 95% | Wniosek |
| --- | --- | --- | --- |
| SHIFT mgła, C − B | −11,8 p.p. | od −18,8 do −6,1 | C lepszy |
| SHIFT mgła, C − A | −18,1 p.p. | od −33,3 do −8,4 | C lepszy |
| SHIFT deszcz, C − B | −0,2 p.p. | od −1,3 do +0,4 | bez różnicy |
| SHIFT dobra pogoda, C − B | +0,3 p.p. | od −1,8 do +2,2 | bez różnicy |
| KITTI, C − A | +0,7 p.p. | od −1,0 do +2,2 | bez różnicy |
| KITTI, B − A | +1,3 p.p. | od −0,1 do +2,8 | bez wyraźnej różnicy |

### 8.3 KITTI: czy douczenie zepsuło dobrą pogodę?

Te same 100 klatek val, 306 dopasowanych aut. AbsRel M2:

| Odległość | Aut | A | B | C | M1 wysokość |
| --- | --- | --- | --- | --- | --- |
| 0–20 m | 111 | 10,8% (+6) | 9,8% (+4) | 8,9% (+1) | 11,7% |
| 20–40 m | 127 | 11,4% (+4) | 14,4% (+8) | 14,4% (+3) | 8,3% |
| ponad 40 m | 68 | 11,7% (+2) | 13,8% (+6) | 12,2% (+4) | 7,6% |
| wszystkie | 306 | 11,2% (+5) | 12,6% (+6) | 11,9% (+2) | 9,4% |

Nie zepsuło: różnice między wariantami mieszczą się w rozrzucie próby (tabela w rozdziale 8.2).

### 8.4 STF, prawdziwa zła pogoda: pogoda × odległość

400 klatek (po 100 na grupę pogody, rozdział 6.3), 1135 oznaczonych pojazdów z ramką 3D do 80 m, z czego 833
w tabeli głównej (obcięte najwyżej w 30%) i dopasowanych do ramki YOLO. Te same klatki i te same ramki YOLO dla
wszystkich metod i wariantów. Wszystkie liczby M2 są po poprawce czarnych brzegów obrazu (rozdział 4.2); wyniki
sprzed poprawki podajemy w rozdziale 9.

**Tabela 1. Trzy metody, gotowa sieć (A).** AbsRel, w nawiasie błąd ze znakiem w procentach. „YOLO znalazł” to
odsetek oznaczonych aut, które detektor wykrył. Przy M3 w nawiasie kwadratowym: dla ilu dopasowanych aut LiDAR dał
co najmniej 3 punkty.

| Pogoda | Odległość | Aut | YOLO znalazł | M1 droga | M1 wysokość | M2 sieć (A) | M3 LiDAR |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dobra | 0–20 m | 52 | 85% | 10,3% (0) | 11,6% (+9) | 18,6% (+17) | 4,7% [100%] |
| dobra | 20–40 m | 123 | 69% | 17,4% (−8) | 11,6% (+7) | 10,7% (+5) | 6,0% [98%] |
| dobra | ponad 40 m | 146 | 74% | 26,2% (−18) | 11,0% (+3) | 15,6% (−14) | 6,0% [62%] |
| lekka mgła | 0–20 m | 19 | 100% | 9,0% (−1) | 10,1% (+2) | 17,5% (+15) | 2,1% [100%] |
| lekka mgła | 20–40 m | 58 | 95% | 18,1% (−7) | 12,3% (−2) | 13,0% (+9) | 1,5% [98%] |
| lekka mgła | ponad 40 m | 85 | 85% | 25,3% (−19) | 11,5% (+2) | 18,3% (−16) | 6,5% [52%] |
| gęsta mgła | 0–20 m | 34 | 92% | 8,6% (0) | 19,8% (+9) | 16,7% (+17) | 3,4% [97%] |
| gęsta mgła | 20–40 m | 68 | 88% | 22,1% (−5) | 14,3% (+6) | 10,9% (+3) | 4,3% [93%] |
| gęsta mgła | ponad 40 m | 47 | 87% | 24,6% (−18) | 16,1% (+9) | 13,2% (−12) | 1,2% [47%] |
| śnieg lub deszcz | 0–20 m | 43 | 93% | 10,9% (−6) | 10,6% (+9) | 15,4% (+15) | 3,2% [100%] |
| śnieg lub deszcz | 20–40 m | 76 | 79% | 23,0% (−11) | 15,0% (+5) | 11,3% (−5) | 7,4% [99%] |
| śnieg lub deszcz | ponad 40 m | 82 | 69% | 31,3% (−21) | 12,2% (+5) | 19,6% (−16) | 7,7% [61%] |

Wszystkie odległości razem (0–80 m):

| Pogoda | Aut | YOLO znalazł | M1 droga | M1 wysokość | M2 sieć (A) | M3 LiDAR |
| --- | --- | --- | --- | --- | --- | --- |
| dobra | 321 | 74% | 20,2% | **11,3%** | 14,2% | 5,8% [82%] |
| lekka mgła | 162 | 90% | 20,8% | **11,6%** | 16,3% | 3,5% [74%] |
| gęsta mgła | 149 | 89% | 19,8% | 16,1% | **13,0%** | 3,5% [79%] |
| śnieg lub deszcz | 201 | 77% | 23,7% | **12,9%** | 15,6% | 6,4% [84%] |

Pogrubienie: najlepsza metoda bez LiDAR-u.

| Miara (0–80 m) | dobra | lekka mgła | gęsta mgła | śnieg lub deszcz |
| --- | --- | --- | --- | --- |
| M2 (A): RMSE | 8,1 m | 10,6 m | 6,3 m | 9,6 m |
| M2 (A): auta z błędem < 10% | 45% | 43% | 46% | 40% |
| M1 wysokość: auta z błędem < 10% | 60% | 60% | 48% | 55% |
| M3: auta z błędem < 10% | 90% | 94% | 96% | 84% |

Szybkość na laptopie (Apple M5, GPU przez MPS, obraz 1920×1024): YOLO 124 ms na klatkę, sieć głębi 189 ms,
LiDAR 2 ms. Daje to około 8 klatek na sekundę dla M1 i M3 oraz 3,2 dla M2.

Co widać:

- **Prawdziwa mgła w dzień prawie nie szkodzi gotowej sieci.** Błąd A wynosi 14,2% w dobrej pogodzie, 16,3%
  w lekkiej mgle, 15,6% w śniegu lub deszczu, a w gęstej mgle 13,0%, czyli nawet mniej niż w dobrej pogodzie.
  To zupełnie inaczej niż w symulatorze, gdzie mgła podwajała błąd (18% → 34%). Część przedziałów w gęstej mgle
  wypada lepiej, prawdopodobnie dlatego, że auta w tych nagraniach są bliżej i mniej zasłonięte (średnio 33 m wobec
  38 m w dobrej pogodzie), ale na pewno tego nie wiemy.
- **Błąd sieci zależy od odległości, w każdej pogodzie:** blisko zawyża o 15–17%, daleko zaniża o 12–16%. Jeden
  wspólny mnożnik nic nie daje (mnożnik 1,01). To nie jest więc zła skala, tylko błąd zależny od odległości.
  Przypuszczamy, że wspólna postać obrazu nie usuwa w pełni różnicy między kamerą STF (ogniskowa 2356 pikseli,
  wąski kąt w pionie) a kamerą, na której uczono sieć. Tego nie sprawdzaliśmy.
- **M1 wysokość jest najlepszą metodą bez LiDAR-u w dobrej pogodzie i w lekkiej mgle:** A − M1 wysokość to
  +2,8 punktu (przedział od +1,6 do +4,0) i +4,7 (od +1,2 do +8,4), losując nagrania jak niżej. W śniegu
  (+2,7, od −0,7 do +5,5) i w gęstej mgle (−3,2, od −6,6 do +1,5) różnica nie jest istotna. W gęstej mgle M1
  wysokość psuje się blisko (19,8%); możliwe, że winne są mniej dokładne ramki YOLO przy zamazanych krawędziach aut,
  ale tego nie sprawdzaliśmy.
- **M1 droga** jest dobra do 20 m (9–11%), a dalej dwa razy gorsza niż na KITTI (25–31%) i stale zaniża
  (−18 do −21% powyżej 40 m). Dół oznaczonych aut leży tym niżej pod kamerą, im dalej stoi auto. Prosta dopasowana
  do etykiet (1040 pojazdów do 80 m, ucięcie najwyżej 0,3) to y = 1,21 + 0,0073 · z metra zamiast stałych 1,24 m.
  Droga lekko opada albo kamera jest odrobinę pochylona, więc horyzont leży niżej, niż zakłada kalibracja.
  Kierunek zgadza się z zaniżaniem, ale sama ta prosta przewiduje przy 60 m około −25%, więcej niż −18% w tabeli,
  więc nie wyjaśnia wszystkiego. Dokładniej sprawdzimy to w następnym etapie.
- **M3 LiDAR** ma 1–8% błędu i we mgle się nie pogarsza. Te liczby są jednak zawyżone przez sposób oznaczania:
  ramkę 3D dostało tylko auto, które LiDAR widział. Mgła ujawnia się gdzie indziej: powyżej 40 m LiDAR daje wynik
  tylko dla 47–62% wykrytych aut, najmniej w gęstej mgle. W dodatku 34–43% pojazdów ma tylko ramkę 2D i nie ma ich
  w żadnej tabeli.
- **YOLO znajduje we mgle więcej oznaczonych aut niż w dobrej pogodzie** (89–90% wobec 74%). Nie znaczy to, że
  mgła pomaga detektorowi: YOLO pomija głównie auta mocno zasłonięte, a w dobrej pogodzie (miasto, zaparkowane
  auta) jest ich więcej (rozdział 8.6).

**Tabela 2. Warianty sieci A, B, C.** AbsRel M2, w nawiasie błąd ze znakiem w procentach. Te same auta co
w tabeli 1.

| Pogoda | Odległość | Aut | A | B | C |
| --- | --- | --- | --- | --- | --- |
| dobra | 0–20 m | 52 | 18,6% (+17) | 20,5% (+19) | **16,8%** (+15) |
| dobra | 20–40 m | 123 | **10,7%** (+5) | 16,7% (+15) | 13,0% (+9) |
| dobra | ponad 40 m | 146 | 15,6% (−14) | 13,0% (+1) | **12,2%** (−5) |
| dobra | wszystkie | 321 | 14,2% (−2) | 15,6% (+9) | **13,3%** (+4) |
| lekka mgła | 0–20 m | 19 | 17,5% (+15) | 22,6% (+23) | **16,7%** (+17) |
| lekka mgła | 20–40 m | 58 | **13,0%** (+9) | 31,0% (+28) | 22,2% (+19) |
| lekka mgła | ponad 40 m | 85 | 18,3% (−16) | 13,5% (+2) | **11,8%** (−5) |
| lekka mgła | wszystkie | 162 | 16,3% (−3) | 20,8% (+14) | **16,1%** (+6) |
| gęsta mgła | 0–20 m | 34 | **16,7%** (+17) | 23,2% (+23) | 18,9% (+19) |
| gęsta mgła | 20–40 m | 68 | **10,9%** (+3) | 21,7% (+21) | 14,7% (+12) |
| gęsta mgła | ponad 40 m | 47 | 13,2% (−12) | 15,3% (+13) | **13,1%** (+4) |
| gęsta mgła | wszystkie | 149 | **13,0%** (+1) | 20,0% (+19) | 15,1% (+11) |
| śnieg lub deszcz | 0–20 m | 43 | **15,4%** (+15) | 21,1% (+21) | 17,9% (+18) |
| śnieg lub deszcz | 20–40 m | 76 | **11,3%** (−5) | 19,2% (+11) | 15,8% (+6) |
| śnieg lub deszcz | ponad 40 m | 82 | 19,6% (−16) | 14,6% (+1) | **14,4%** (−3) |
| śnieg lub deszcz | wszystkie | 201 | **15,6%** (−5) | 17,7% (+9) | 15,7% (+5) |

![Rysunek 4](../../results/stf/test_variants.png)

*Rysunek 4. Błąd odległości do aut (0–80 m) na STF dla trzech wariantów sieci, geometrii M1 wysokość i LiDAR-u M3.*

**Na ile pewne są różnice.** Tak samo jak dla SHIFT: losujemy ze zwracaniem całe nagrania (nagranie to klatki
o tej samej dacie i godzinie startu), 2000 losowań, przedział obejmuje 95% wyników. Wszystkie odległości razem
(`scripts/bootstrap.py stf test`).

| Pogoda (nagrań) | C − A | C − B | B − A |
| --- | --- | --- | --- |
| dobra (45) | −0,9 p.p. (od −2,2 do +0,2) | **−2,4** (od −3,2 do −1,6) | +1,4 (od −0,1 do +2,8) |
| lekka mgła (36) | −0,3 (od −2,9 do +3,7) | **−4,8** (od −6,2 do −3,2) | **+4,5** (od +1,2 do +8,8) |
| gęsta mgła (17) | **+2,2** (od +1,2 do +4,3) | **−4,9** (od −6,3 do −3,6) | **+7,0** (od +5,1 do +10,1) |
| śnieg lub deszcz (74) | +0,1 (od −2,0 do +2,3) | **−2,1** (od −3,3 do −1,0) | +2,2 (od −0,5 do +5,1) |

Pogrubione: przedział nie obejmuje zera. Minus oznacza, że pierwszy wariant myli się mniej.

- **C nie jest lepszy od gotowej sieci w żadnej pogodzie.** W dobrej pogodzie, lekkiej mgle i śniegu różnica
  mieści się w rozrzucie, a w gęstej mgle C jest o 2,2 punktu *gorszy* (na 17 nagraniach).
- **B, czyli douczenie na dobrej pogodzie z symulatora, szkodzi na prawdziwych zdjęciach we mgle:** +4,5 punktu
  w lekkiej i +7 w gęstej mgle. W dobrej pogodzie (+1,4) i w śniegu (+2,2) przedział sięga zera.
- **C znosi większą część tej szkody:** jest lepszy od B w każdej pogodzie, o 2–5 punktów, najbardziej we mgle.
  Na SHIFT we mgle C był lepszy od B o 12 punktów. Ta część wyniku przenosi się więc na prawdziwą mgłę.
  Zastrzeżenie: B i C douczyliśmy po jednym razie, a przedziały obejmują tylko losowość próby, nie douczania.
  Czy różnica 2–5 punktów przetrwa douczanie z innym ziarnem, jeszcze nie wiemy (rozdział 12).
- **Co właściwie zmienia douczenie.** Gotowa sieć zaniża dalekie auta (błąd ze znakiem od −12 do −16% powyżej 40 m),
  a zawyża bliskie. Douczone sieci przesuwają wszystkie odległości w górę (mnożnik wyrównujący: A 1,01, C 0,95,
  B 0,89). Dlatego C pomaga daleko (w trzech grupach pogody o 3–7 punktów), a szkodzi w przedziale 20–40 m (o 2–9
  punktów), gdzie A już zawyżał. Średnio wychodzi na zero. Douczenie na SHIFT zmienia więc przede wszystkim to,
  jak sieć ocenia odległość na tej kamerze, a nie to, jak radzi sobie z mgłą.

### 8.5 Wniosek na tym etapie

**Hipoteza potwierdziła się na symulatorze, ale nie na prawdziwej mgle.**

- Na SHIFT douczenie na symulowanej mgle zmniejsza błąd we mgle o połowę (34% → 16%) i wyraźnie bardziej niż
  tyle samo douczenia na dobrej pogodzie. Na KITTI nie psuje dobrej pogody.
- Na STF wariant C nie jest lepszy od gotowej sieci w żadnej pogodzie, a w gęstej mgle jest o 2 punkty gorszy.
- Wariant kontrolny B pokazuje, co się dzieje: samo douczanie na obrazach z symulatora szkodzi na prawdziwych
  zdjęciach STF, a dodanie mgły i deszczu do tych danych większość tej szkody znosi. Przewaga danych ze złą pogodą
  nad danymi z dobrej pogody (C wobec B) jest prawdziwa także na STF. Nie wystarcza jednak, żeby pokonać sieć gotową.

Najważniejsza przyczyna wydaje się prosta: **prawdziwa mgła w dzień z nagrań STF prawie nie pogarsza gotowej
sieci** (13–16% błędu wobec 14% w dobrej pogodzie), więc douczenie nie ma czego naprawiać. Mgła STF w dzień
jest dla obrazu dużo słabsza niż mgła w SHIFT: kontrast obrazu spada o 27% (0,37 → 0,27), a w SHIFT
o 48% (0,41 → 0,21). Kontrast to odchylenie standardowe jasności obrazu w skali szarości podzielone przez średnią
jasność, uśrednione po klatkach (w STF tylko wiersze 33–978, bez czarnych pasów; porównujemy gęstą mgłę z dobrą
pogodą). Samo odchylenie standardowe spada w obu zbiorach podobnie, o około 35%, bo mgła w SHIFT mocno rozjaśnia
obraz. Do tego liczymy tylko
auta z ramką 3D, czyli te, które widział LiDAR, a więc raczej bliższe i lepiej widoczne. Wniosek dotyczy więc
takiej mgły i takich aut. Główny błąd sieci na STF zależy od odległości i jest taki sam w każdej pogodzie. Inne możliwe przyczyny, niesprawdzone: mgła w CARLA to
prosty filtr, który wygląda inaczej niż prawdziwa mgła, a 600 klatek z symulatora wystarcza, żeby sieć przesunęła
się w stronę symulatora.

Na STF bez LiDAR-u najlepiej wypada geometria z wysokości ramki (M1 wysokość, 11–12%) w dobrej pogodzie i lekkiej
mgle. W śniegu i w gęstej mgle M1 wysokość i gotowa sieć nie różnią się istotnie. Na KITTI w dobrej pogodzie
najdokładniejsza bez LiDAR-u jest gotowa sieć UniDepth V2 (6,9%), której na STF jeszcze nie liczyliśmy.

### 8.6 Sprawdzenie, czy wynik nie jest skutkiem błędu

Wynik na STF przeczy temu, co widzieliśmy na SHIFT, więc sprawdziliśmy, czy nie jest skutkiem błędu po naszej
stronie.

1. **Czy douczone sieci to właściwe pliki.** Przeliczyliśmy walidację SHIFT siecią z plików B i C, które posłużyły
   do testu na STF. Wyniki zgadzają się z rozdziałem 8.2 z dokładnością do 0,1 punktu (mgła: A 33,7%, B 27,4%,
   C 15,5%). Pliki nie są zamienione ani nieaktualne.
2. **Czy grupy pogody są dobre.** Pogodę oznaczali ludzie (rozdział 6.3), a na obejrzanych klatkach mgła i śnieg
   są widoczne. 9 z 400 klatek jest też na innej liście pogody albo na liście nocnej (rozdział 6.3); wszystkie
   z grupy „śnieg lub deszcz” albo dobrej, więc nie dotyczą mgły. Klatki z komory mgłowej nie wchodzą do tabel.
3. **Czy to wina detektora.** Błąd odległości liczymy tylko dla aut, które YOLO znalazł, więc pominięte auta go
   nie podnoszą. YOLO pomija głównie auta mocno zasłonięte (ponad 40%): to 74–94% pominiętych aut w każdej pogodzie,
   także w dobrej. Dodatkowo policzyliśmy sieć na **ramkach z etykiet** zamiast ramek YOLO:

| Pogoda | A, ramki YOLO | A, ramki z etykiet, te same auta | A, ramki z etykiet, auta pominięte przez YOLO | A, ramki z etykiet, wszystkie auta | C, ramki z etykiet, wszystkie auta |
| --- | --- | --- | --- | --- | --- |
| dobra | 14,2% (321) | 15,1% | 30,7% (114) | 19,2% (435) | 17,3% |
| lekka mgła | 16,3% (162) | 16,6% | 43,5% (18) | 19,3% (180) | 18,5% |
| gęsta mgła | 13,0% (149) | 13,4% | 32,0% (19) | 15,5% (168) | 15,9% |
| śnieg lub deszcz | 15,6% (201) | 16,1% | 28,9% (59) | 19,0% (260) | 17,6% |

   Tabela pochodzi z `scripts/label_boxes.py`. Ramki YOLO dają sieci tak samo dobre miejsce do pomiaru jak ramki
   z etykiet. Auta, których YOLO nie znalazł,
   są trudne także dla sieci z idealną ramką (29–44% błędu). Na wszystkich autach razem C wypada nieco lepiej
   od A w trzech grupach pogody (o 1–2 punkty), a w gęstej mgle tak samo, więc i bez YOLO douczenie nie daje
   wyraźnego zysku. Poza tym A, B i C zawsze dostają te same ramki, więc detektor nie może tłumaczyć różnic
   między wariantami.
4. **Czy przygotowanie obrazu jest poprawne.** Tu znaleźliśmy usterkę: czarne brzegi obrazów STF trafiały do
   sieci (rozdziały 4.2 i 9). Poprawiliśmy ją i przeliczyliśmy wszystkie wyniki STF. Tabele w rozdziale 8.4 są
   już po poprawce. Wniosek o wariancie C się nie zmienił.

## 9. Co poszło nie tak i jak to poprawiliśmy

| Problem | Objaw | Poprawka |
| --- | --- | --- |
| Sieć głębi nie zna kamery | gotowa sieć 61% błędu na SHIFT, douczona na SHIFT 43% na KITTI | wspólna ogniskowa 1000 pikseli (rozdział 4.2) |
| Sieć korzysta z położenia w pionie | pas 742 wierszy: 30% błędu, kwadrat 518: 7% | pas 518 wierszy z horyzontem w wierszu 239 |
| M1 droga przy horyzoncie | 1478 m zamiast 65 m | ograniczenie do 80 m |
| Auta ucięte przez krawędź obrazu | błąd 23–46% blisko, nawet dla LiDAR-u (28%) | tabela główna bez aut obciętych w ponad 30% |
| Zasłonięte auta w etykietach SHIFT | w korku auto widoczne tylko jako skrawek dachu; około 40% błędu do 20 m we wszystkich metodach | widoczność z porównania ramki 2D z rzutem ramki 3D (rozdział 5.3); błąd A do 20 m spadł z 40,7% do 19,0% |
| Mało punktów LiDAR-u na autach w STF | próg 10 punktów przeniesiony z KITTI: żadne auto nie przeszło sprawdzenia danych | próg 3 punktów, taki sam jak w M3; kamera STF ma 1920 pikseli szerokości, więc dalekie auto dostaje 3–9 punktów |
| Pojazdy bez ramki 3D w STF | 34–43% pojazdów ma tylko ramkę 2D (wysokość −1) | nie wchodzą do tabel, liczymy je osobno (rozdział 6.3) |
| Czarne brzegi obrazów STF w uzupełnieniu do 518 wierszy | sieć widziała czarne pasy na 16% obrazu; błąd A w gęstej mgle 16,2%, a do 20 m 23,8% | do sieci idą tylko wiersze 33–978 (rozdział 4.2); błąd A w gęstej mgle 13,0%, do 20 m 16,7% |

Usterkę z czarnymi brzegami znaleźliśmy, szukając przyczyny słabego wyniku wariantu C (rozdział 8.6), czyli na
klatkach testowych STF. To poprawka błędu technicznego (czarne piksele na wejściu sieci), a nie dobór ustawień pod
wynik, ale test posłużył tu do decyzji i to odnotowujemy. Dalsze decyzje o przygotowaniu obrazu podejmujemy na
klatkach STF spoza testu (rozdział 12). Pierwsza wersja tabel STF miała usterkę w sobie. Zmiana błędu M2 (0–80 m) po poprawce:

| Pogoda | A przed | A po | B przed | B po | C przed | C po |
| --- | --- | --- | --- | --- | --- | --- |
| dobra | 14,2% | 14,2% | 16,3% | 15,6% | 13,3% | 13,3% |
| lekka mgła | 17,3% | 16,3% | 23,4% | 20,8% | 17,4% | 16,1% |
| gęsta mgła | 16,2% | 13,0% | 25,0% | 20,0% | 17,1% | 15,1% |
| śnieg lub deszcz | 15,9% | 15,6% | 19,4% | 17,7% | 16,0% | 15,7% |

Poprawka pomaga wszystkim wariantom, najbardziej w gęstej mgle, gdzie przy małym kontraście czarne pasy najbardziej
myliły sieć. Przed poprawką wyglądało, że mgła pogarsza gotową sieć o 2–3 punkty. Po poprawce widać, że w dużej
części była to nasza usterka. Wniosek o wariancie C się nie zmienił: przed poprawką był o 1 punkt gorszy od A
w gęstej mgle, po poprawce o 2 punkty.

Przypadek zasłoniętych aut w SHIFT pokazuje, że wynik na kilku sekwencjach bardzo zależy od tego, które akurat wypadły. Dlatego przy
każdej liczbie podajemy liczbę aut i sprawdzamy rozrzut.

## 10. Odstępstwa od planu

- **UniDepth V2 później, niż zakładał plan.** Nie ma go w PyPI, a w etapie 3 jego instalację z repozytorium autorów
  odłożyliśmy i jako drugą sieć policzyliśmy Depth Pro, który plan wymieniał jako opcję. UniDepth V2 doliczyliśmy
  przed oddaniem tego sprawozdania, na razie tylko na KITTI. Depth Pro zostaje jako dodatkowe porównanie. Na STF
  nie policzyliśmy jeszcze żadnej z tych dwóch sieci (rozdział 12).
- **Wspólna postać obrazu** zamiast samego wyrównania skali po fakcie: błąd zależał od odległości, więc jeden
  mnożnik go nie usuwał.
- **Własna krótka pętla douczania** na wersji sieci z biblioteki `transformers` zamiast kodu `metric_depth` autorów.
  Przepis jest ten sam.
- **Douczanie na laptopie, nie na Colabie**, bo mała wersja sieci uczy się wystarczająco szybko. Dziennik w CSV
  zamiast Weights & Biases.
- **SHIFT z nieoficjalnej kopii**, bo oficjalne serwery nie działają. Śledzenie douczania na odłożonych sekwencjach
  części treningowej, bo kopia nie ma głębi dla części walidacyjnej.
- **Mniej danych, niż zakładał pierwotny plan:** 200 klatek KITTI i 600 klatek na wariant. Zgodnie z zasadą
  dobierania liczby klatek na bieżąco: tyle wystarczyło, żeby różnica między B i C była wyraźna.
- **STF: próbka 400 klatek, tylko w dzień**, po 100 z każdej grupy pogody, z list autorów zbioru. Śnieg i deszcz
  w jednej grupie, tak jak u autorów. Noc pominęliśmy, bo douczanie na SHIFT też obejmowało tylko dzień,
  a porównanie pogody mieszałoby się z porą dnia.

## 11. Ograniczenia

- Douczanie odbyło się wyłącznie na danych z symulatora. Mgła w CARLA to prosty filtr.
- Mała próba: na SHIFT mgła i deszcz to po 6 sekwencji walidacyjnych, a na STF gęsta mgła to 17 nagrań
  (na liście autorów jest ich w sumie 29).
- W STF ramkę 3D mają tylko auta, które widział LiDAR. Wynik M3 jest więc zawyżony, a dalekie auta we mgle,
  których LiDAR nie widział, nie trafiają do żadnej tabeli. Skuteczności YOLO nie da się przez to porównać między
  rodzajami pogody.
- Każdy zbiór ma inną kamerę, a sieć nie zna kamery. Wyników M2 nie porównujemy więc między zbiorami, tylko
  w obrębie jednego zbioru.
- Jeden przebieg douczania na wariant, jedno ziarno losowe, bez strojenia ustawień. Przedziały w rozdziałach 8.2
  i 8.4 obejmują losowość próby, ale nie losowość douczania.
- Część decyzji zapadła na danych, które miały służyć tylko do oceny: KITTI val (etap 5) i test STF (usterka
  czarnych brzegów, rozdział 9).
- Używamy małej wersji sieci (24,8 mln parametrów).
- W KITTI LiDAR posłużył do zrobienia etykiet, więc M3 jest w dobrej pogodzie uprzywilejowany.

## 12. Dalsze plany

**Co oddajemy teraz.** Wszystko, co plan przewidywał na 9.12, jest zrobione (tabela w rozdziale 1). Ponad plan
mamy już główną część etapu na 5.01: douczone warianty B i C, porównane z A na SHIFT, KITTI i STF (rozdziały 7
i 8). Na oddanie projektu (13.01) plan z prezentacji 1 przewiduje:

1. Tabele końcowe: pogoda × odległość dla M1, M2 (A, B, C, UniDepth V2 i Depth Pro) i M3, z liczbą aut, nagrań i przedziałami.
2. Skuteczność wykrywania i fałszywe wykrycia w podziale na pogodę. Pojazdy STF z samą ramką 2D liczymy jako
   „do pominięcia”, nie jako fałszywe wykrycia.
3. Film z odległościami nad autami (sekwencja SHIFT we mgle i nagranie KITTI; klatki STF tylko po zamazaniu ludzi
   i tablic rejestracyjnych).
4. README z wynikami i poleceniami do każdej tabeli.

**Co poprawimy przed tabelami końcowymi** (wnioski z tego etapu):

1. **Powtórzenia douczania.** B i C po dwa dodatkowe przebiegi z innym ziarnem losowości. Podamy średnią i rozrzut,
   żeby było wiadomo, czy różnice C − B i C − A przetrwają inne douczenie.
2. **Większy i czystszy test STF.** Wymiana 5 klatek z list nocnych albo z dwiema pogodami (rozdział 6.3) i więcej
   klatek, przede wszystkim wszystkie dzienne klatki mgły z etykietami (633 lekkiej i 572 gęstej). Obecne 400 klatek
   zostaną w środku i podamy je też osobno.
3. **Świeże klatki KITTI val** (np. 101–500), których nie użyliśmy w etapie 5.
4. **UniDepth V2 i Depth Pro na STF**, na tym samym teście. Na KITTI UniDepth V2 jest najdokładniejszą metodą
   bez LiDAR-u, więc najważniejsze będzie, czy ta przewaga utrzyma się we mgle.
5. **Część STF do decyzji („dev”):** klatki z list `train_clear_day` i `val_clear_day` oraz nagrania złej pogody spoza
   testu. Na nich, a nie na teście, sprawdzimy przyczynę błędu zależnego od odległości (wysokość kamery STF 1,24 m
   wobec 1,65 m w KITTI; uzupełnianie brzegów obrazu odbiciem zamiast powtórzenia krawędzi).
6. **Powtarzalność:** przypięte wersje bibliotek, zapis ramek YOLO do pliku (wszystkie warianty i komputery liczą na
   tych samych ramkach), instrukcja uruchomienia na Colabie z danymi na Dysku Google.

**Co jeszcze rozważamy** (zależnie od czasu i po uzgodnieniu z prowadzącą):

1. **Wariant D: douczenie na prawdziwej złej pogodzie** z STF, z LiDAR-em jako wzorcem głębi (tylko piksele,
   w które trafił punkt, po odfiltrowaniu odbić od mgły). Problem: po odłożeniu nagrań testowych zostaje tylko
   35 klatek gęstej mgły (8 nagrań) i 104 lekkiej. Dlatego rozważamy wersję z kontrolą jak przy B i C: D-dobra
   (douczenie na 600 klatkach `train_clear_day`, czyli samo poznanie kamery STF) i D-zła (600 klatek śniegu i deszczu
   z nagrań spoza testu). Gęsta mgła byłaby dla D warunkiem, którego nie było w uczeniu. Najprostsza wersja bez
   douczania (D0): poprawka odległości log d = a + b · log d̂ dobrana na `train_clear_day`, która pokaże, ile błędu
   to stała cecha kamery.
2. Rozszerzenia z opisu projektu: połączenie M1 i M2 oraz KITTI ze sztuczną mgłą.

## 13. Jak odtworzyć wyniki

Kod i instrukcje są w README repozytorium. Najważniejsze polecenia:

```bash
.venv/bin/python scripts/fetch_kitti.py 200
```

```bash
.venv/bin/python scripts/evaluate.py kitti val 100 A
```

UniDepth V2 (rozdział 4.2) instaluje się osobno, z kodu autorów przypiętego do jednej wersji, bez `triton` i `xformers`:

```bash
uv pip install --python .venv/bin/python einops timm wandb
```

```bash
uv pip install --python .venv/bin/python --no-deps "unidepth @ git+https://github.com/lpiccinelli-eth/UniDepth@8d8cfe4c7ee15297099983607febf0d4f32eb3d6"
```

```bash
.venv/bin/python scripts/evaluate.py kitti val 100 unidepth
```

```bash
.venv/bin/python scripts/fetch_shift.py 24
```

```bash
.venv/bin/python scripts/finetune.py C 1000
```

```bash
.venv/bin/python scripts/evaluate.py shift val 600 C
```

```bash
.venv/bin/python scripts/compare_variants.py shift val
```

STF (najpierw zapisać listę linków ze strony zbioru do `database/stf.json`):

```bash
.venv/bin/python scripts/fetch_stf.py 100
```

```bash
.venv/bin/python scripts/check_stf.py
```

```bash
.venv/bin/python scripts/evaluate.py stf test 400 C
```

```bash
.venv/bin/python scripts/compare_variants.py stf test
```

Przedziały z losowania nagrań (rozdziały 8.2 i 8.4) i sieć na ramkach z etykiet (rozdział 8.6):

```bash
.venv/bin/python scripts/bootstrap.py stf test
```

```bash
.venv/bin/python scripts/label_boxes.py
```

Testy bez danych (wzory metod, przygotowanie obrazu, reguła zasłoniętych aut, wczytywanie etykiet STF,
losowanie przedziałów) uruchamia GitHub po każdej zmianie
w repozytorium.

## 14. Źródła

- Geiger, Lenz, Stiller, Urtasun: *Vision meets Robotics: The KITTI Dataset*, IJRR 2013;
  [KITTI 3D Object](https://www.cvlibs.net/datasets/kitti/eval_object.php?obj_benchmark=3d).
- Sun i in.: *SHIFT: A Synthetic Driving Dataset for Continuous Multi-Task Domain Adaptation*, CVPR 2022;
  [arXiv:2206.08367](https://arxiv.org/abs/2206.08367).
- Bijelic i in.: *Seeing Through Fog Without Seeing Fog*, CVPR 2020;
  [zbiór](https://light.princeton.edu/datasets/automated_driving_dataset/).
- Yang i in.: *Depth Anything V2*, NeurIPS 2024;
  [model metryczny](https://huggingface.co/depth-anything/Depth-Anything-V2-Metric-Outdoor-Small-hf).
- Bochkovskii i in.: *Depth Pro: Sharp Monocular Metric Depth in Less Than a Second*, 2024;
  [model](https://huggingface.co/apple/DepthPro-hf).
- Ultralytics YOLO26, [dokumentacja](https://docs.ultralytics.com/).
- Cabon, Murray, Humenberger: *Virtual KITTI 2*, 2020.
- Piccinelli i in.: *UniDepthV2: Universal Monocular Metric Depth Estimation Made Simpler*, 2025;
  [arXiv:2502.20110](https://arxiv.org/abs/2502.20110), [kod](https://github.com/lpiccinelli-eth/UniDepth),
  [model](https://huggingface.co/lpiccinelli/unidepth-v2-vits14). Kod i wagi na licencji CC BY-NC 4.0, czyli tylko
  do użytku niekomercyjnego. Pierwsza wersja: Piccinelli i in., *UniDepth*, CVPR 2024.
- Przegląd literatury z prezentacji 1 (za [Opisem projektu](../Opis%20projektu.md)):
  [Evaluation of Metric Monocular Depth Estimation Models Under Adverse Weather (ISPRS 2026)](https://isprs-annals.copernicus.org/articles/XI-2-2026/473/2026/),
  [md4all (Gasperini i in., ICCV 2023)](https://openaccess.thecvf.com/content/ICCV2023/html/Gasperini_Robust_Monocular_Depth_Estimation_under_Challenging_Conditions_ICCV_2023_paper.html),
  [WeatherDepth](https://arxiv.org/html/2310.05556), [Depth Anything AC](https://arxiv.org/abs/2507.01634),
  [Multifog KITTI (Mai i in., Sensors 2021)](https://mdpi-res.com/d_attachment/sensors/sensors-21-06711/article_deploy/sensors-21-06711-v2.pdf),
  [RoboDepth / KITTI-C (NeurIPS 2023)](https://ar5iv.labs.arxiv.org/html/2310.15171).
- Repozytorium STF z listami pogody i kalibracją:
  [princeton-computational-imaging/SeeingThroughFog](https://github.com/princeton-computational-imaging/SeeingThroughFog).
