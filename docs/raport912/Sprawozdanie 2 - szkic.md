# Sprawozdanie 2: szacowanie odległości do pojazdów z pojedynczej kamery w trudnych warunkach pogodowych

Łukasz Kubik, Paweł Mroczek. Wizja komputerowa, projekt. Termin: 9 grudnia 2026 r.

> **Szkic z 6 grudnia 2026 r.** Wszystkie liczby pochodzą z kodu w repozytorium
> [`fogrange-monocular-vehicle-distance`](https://github.com/kjubig/fogrange-monocular-vehicle-distance).
> Miejsca oznaczone **[DO UZUPEŁNIENIA]** czekają na dane albo decyzję zespołu. Na slajdzie 10 prezentacji 1
> ten termin nazwano „Prezentacja 2”, a w ustaleniach z 3 listopada mowa o sprawozdaniu do 23:59.
> **[DO UZUPEŁNIENIA: potwierdzić formę oddania z prowadzącą.]**

## 1. Cel i pytanie

Chcemy wiedzieć, jak daleko jest auto przed nami, mając tylko obraz z jednej kamery, także we mgle, w deszczu
i w śniegu. Porównujemy trzy sposoby pomiaru odległości i sprawdzamy, jak pogarsza je zła pogoda.

Główny wkład projektowy to dostrojenie (douczenie) sieci głębi Depth Anything V2 Metric na symulowanych obrazach
z mgłą i deszczem. Sprawdzamy hipotezę: **sieć douczona na symulowanej złej pogodzie myli się mniej w złej pogodzie
niż sieć gotowa i niż sieć douczona tak samo długo, ale na dobrej pogodzie.** Wynik negatywny też jest wynikiem.

Ten etap obejmuje (slajd 10 prezentacji 1, termin 9.12):

| Zaplanowane na 9.12 | Stan |
| --- | --- |
| Sieci głębi na KITTI | zrobione: Depth Anything V2 Metric i Depth Pro (rozdział 8.1) |
| STF: wyniki pogoda × odległość | **czeka na dostęp do zbioru** (rozdział 6.3) |
| SHIFT: podział na uczenie i walidację | zrobione (rozdział 6.2) |
| Z planu na 5.01: douczenie wariantów B i C, test na KITTI | zrobione przed terminem (rozdziały 7 i 8) |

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

Wysokość kamery: KITTI 1,65 m (z opisu zbioru), SHIFT 1,6 m (z etykiet).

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

**Druga sieć, do porównania: Depth Pro** (Apple, `apple/DepthPro-hf`). Duża sieć, która przyjmuje ogniskową kamery.
Podajemy jej prawdziwą ogniskową z kalibracji, a jej wynik zamieniamy na metry tak samo jak w kodzie autorów.
Nie douczamy jej. Plan zakładał UniDepth V2, ale jego instalacji nie udało się przeprowadzić (rozdział 10).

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

**Ważne zastrzeżenie:** ramki 3D w KITTI i STF oznaczano z pomocą tego samego LiDAR-u. W dobrej pogodzie M3 wypada
więc prawie idealnie z samej konstrukcji pomiaru. Ciekawe jest dopiero, ile traci we mgle. SHIFT nie ma LiDAR-u,
więc tam M3 nie liczymy.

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

Auto, które w ponad 30% leży poza obrazem albo jest zasłonięte, nie wchodzi do tabeli głównej. Jego najbliższa
ściana jest niewidoczna, więc żadna metoda nie może jej zmierzyć. Pozostałe auta są w plikach CSV i w tabelach
pomocniczych.

- **KITTI:** obcięcie podaje etykieta (liczba od 0 do 1).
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
| Seeing Through Fog (STF) | prawdziwa mgła, śnieg, deszcz i dobra pogoda | ramki 3D z LiDAR-u | główny test | czeka na dostęp |

Wpływ pogody i douczenia porównujemy zawsze **w obrębie jednego zbioru**, bo zbiory mają różne kamery.

### 6.1 KITTI 3D Object

- Prawdziwe zdjęcia z Karlsruhe, kamera 1242×375 pikseli na wysokości 1,65 m, LiDAR Velodyne HDL-64.
- Etykiety ma tylko 7481 klatek części treningowej. Używamy popularnego podziału na 3712 klatek „train”
  i 3769 „val”, w którym obie części pochodzą z różnych nagrań.
- Pobieramy tylko potrzebne klatki bezpośrednio z oficjalnych archiwów (41 GB w całości), czytając z nich wybrane
  pliki. Wzięliśmy pierwsze 100 klatek z listy train i pierwsze 100 z listy val.
- **Ustawienia metod wybieraliśmy wyłącznie na train**, a val użyliśmy do liczb końcowych.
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
- **Stan: czekamy na akceptację.** Mamy tylko dwie przykładowe klatki z publicznego repozytorium autorów (dobra
  pogoda i śnieg), bez etykiet. **[DO UZUPEŁNIENIA: stan rejestracji u obu osób.]**
- Gdy dostaniemy dane, ten sam skrypt oceny policzy dla STF tabele pogoda × odległość dla M1, M2 (A, B, C) i M3.
  Douczone sieci są gotowe.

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

### 8.1 KITTI, dobra pogoda: trzy metody i dwie sieci głębi

100 klatek z listy val, 344 oznaczone auta. AbsRel, w nawiasie błąd ze znakiem. M2 to Depth Anything V2 (A)
ze wspólną postacią obrazu.

| Odległość | Aut | YOLO znalazł | M1 droga | M1 wysokość | M2 sieć (A) | Depth Pro | M3 LiDAR |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0–20 m | 121 | 92% | 10,3% (+4) | 11,7% (+8) | 10,8% (+6) | 7,7% (−3) | 3,6% (+2) |
| 20–40 m | 143 | 89% | 21,5% (+5) | 8,3% (+3) | 11,4% (+4) | 14,1% (−12) | 3,6% (−2) |
| ponad 40 m | 80 | 85% | 19,6% (−6) | 7,6% (0) | 11,7% (+3) | 17,9% (−16) | 2,3% (−2) |
| wszystkie | 344 | 89% | 17,0% (+2) | 9,4% (+4) | 11,2% (+5) | 12,6% (−10) | 3,3% (0) |

| Miara (wszystkie odległości) | M1 droga | M1 wysokość | M2 sieć (A) | M3 LiDAR |
| --- | --- | --- | --- | --- |
| RMSE | 9,4 m | 3,5 m | 5,3 m | 2,8 m |
| Auta z błędem < 10% | 43% | 67% | 56% | 91% |
| δ < 1,25 | 75% | 94% | 90% | 96% |

- **LiDAR jest najdokładniejszy** (3%), czego należało się spodziewać, bo etykiety powstały z jego pomocą.
- **M1 wysokość jest stabilna** (8–12%) i nie psuje się z odległością.
- **M1 droga** jest dobra blisko i dwa razy gorsza powyżej 20 m: daleko jeden piksel to kilka metrów, a droga nie jest
  idealnie płaska.
- **Sieć głębi** myli się o około 11% na każdym dystansie i lekko zawyża.
- **Depth Pro** jest lepszy blisko, ale coraz bardziej zaniża dalej. Nasza sieć nie odstaje więc od innej
  nowoczesnej sieci. Depth Anything V2 Metric uczono na symulowanej kopii KITTI, a Depth Pro nie widział podobnych
  scen, więc porównanie nie jest w pełni równe.
- Na części train (417 aut) wyniki były podobne: 14,7%, 8,8%, 11,6% i 3,7%.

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
ze zwracaniem całe sekwencje (2000 losowań, przedział obejmuje 95% wyników):

| Porównanie (0–80 m) | Różnica AbsRel | Przedział 95% | Wniosek |
| --- | --- | --- | --- |
| SHIFT mgła, C − B | −11,9 p.p. | od −18,8 do −5,9 | C lepszy |
| SHIFT mgła, C − A | −18,2 p.p. | od −33,3 do −8,4 | C lepszy |
| SHIFT deszcz, C − B | −0,3 p.p. | od −1,3 do +0,4 | bez różnicy |
| SHIFT dobra pogoda, C − B | +0,3 p.p. | od −1,9 do +2,1 | bez różnicy |
| KITTI, C − A | +0,7 p.p. | od −0,9 do +2,2 | bez różnicy |
| KITTI, B − A | +1,4 p.p. | od −0,1 do +2,8 | bez wyraźnej różnicy |

### 8.3 KITTI: czy douczenie zepsuło dobrą pogodę?

Te same 100 klatek val, 306 dopasowanych aut. AbsRel M2:

| Odległość | Aut | A | B | C | M1 wysokość |
| --- | --- | --- | --- | --- | --- |
| 0–20 m | 111 | 10,8% (+6) | 9,8% (+4) | 8,9% (+1) | 11,7% |
| 20–40 m | 127 | 11,4% (+4) | 14,4% (+8) | 14,4% (+3) | 8,3% |
| ponad 40 m | 68 | 11,7% (+2) | 13,8% (+6) | 12,2% (+4) | 7,6% |
| wszystkie | 306 | 11,2% (+5) | 12,6% (+6) | 11,9% (+2) | 9,4% |

Nie zepsuło: różnice między wariantami mieszczą się w rozrzucie próby (tabela w rozdziale 8.2).

### 8.4 Wniosek na tym etapie

Na danych z symulatora hipoteza się potwierdza: douczenie na symulowanej mgle zmniejsza błąd we mgle wyraźnie
bardziej niż tyle samo douczenia na dobrej pogodzie, i nie psuje dobrej pogody na prawdziwych zdjęciach. Czy to
przenosi się na prawdziwą mgłę, rozstrzygnie dopiero test na STF.

## 9. Co poszło nie tak i jak to poprawiliśmy

| Problem | Objaw | Poprawka |
| --- | --- | --- |
| Sieć głębi nie zna kamery | gotowa sieć 61% błędu na SHIFT, douczona na SHIFT 43% na KITTI | wspólna ogniskowa 1000 pikseli (rozdział 4.2) |
| Sieć korzysta z położenia w pionie | pas 742 wierszy: 30% błędu, kwadrat 518: 7% | pas 518 wierszy z horyzontem w wierszu 239 |
| M1 droga przy horyzoncie | 1478 m zamiast 65 m | ograniczenie do 80 m |
| Auta ucięte przez krawędź obrazu | błąd 23–46% blisko, nawet dla LiDAR-u (28%) | tabela główna bez aut obciętych w ponad 30% |
| Zasłonięte auta w etykietach SHIFT | w korku auto widoczne tylko jako skrawek dachu; około 40% błędu do 20 m we wszystkich metodach | widoczność z porównania ramki 2D z rzutem ramki 3D (rozdział 5.3); błąd A do 20 m spadł z 40,7% do 19,0% |

Ostatni przypadek pokazuje, że wynik na kilku sekwencjach bardzo zależy od tego, które akurat wypadły. Dlatego przy
każdej liczbie podajemy liczbę aut i sprawdzamy rozrzut.

## 10. Odstępstwa od planu

- **Depth Pro zamiast UniDepth V2** jako druga sieć. UniDepth nie ma pakietu w PyPI, a instalację z repozytorium
  autorów zablokowały ustawienia uprawnień narzędzia, którym pracowaliśmy. Depth Pro plan wymieniał jako opcję.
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

## 11. Ograniczenia

- Douczanie i test w złej pogodzie są na razie wyłącznie na danych z symulatora. Mgła w CARLA to prosty filtr.
- Mała próba: mgła i deszcz to po 6 sekwencji walidacyjnych.
- Jeden przebieg douczania na wariant, jedno ziarno losowe, bez strojenia ustawień.
- Używamy małej wersji sieci (24,8 mln parametrów).
- W KITTI LiDAR posłużył do zrobienia etykiet, więc M3 jest w dobrej pogodzie uprzywilejowany.

## 12. Co dalej

1. **STF**, gdy przyjdzie akceptacja: wczytywanie danych, tabele dobra kontra zła pogoda dla M1, M2 (A, B, C) i M3,
   także odsetek aut, dla których LiDAR we mgle nie ma wystarczająco punktów.
2. Jeśli wynik na STF będzie niejednoznaczny: więcej sekwencji mgły w douczaniu.
3. Na prezentację końcową (13.01): tabele końcowe, film z odległościami nad autami, README.
4. Przed publikacją rysunków z STF: zamazanie ludzi i tablic rejestracyjnych.

## 13. Jak odtworzyć wyniki

Kod i instrukcje są w README repozytorium. Najważniejsze polecenia:

```bash
.venv/bin/python scripts/fetch_kitti.py 200
```

```bash
.venv/bin/python scripts/evaluate.py kitti val 100 A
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

Testy bez danych (wzory metod, przygotowanie obrazu, reguła zasłoniętych aut) uruchamia GitHub po każdej zmianie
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
- Piccinelli i in.: *UniDepth*, CVPR 2024 (planowana druga sieć).
- **[DO UZUPEŁNIENIA: źródła z przeglądu literatury z prezentacji 1, slajd 11.]**
