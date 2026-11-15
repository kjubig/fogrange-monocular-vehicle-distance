# Etap 3: druga sieć głębi jako punkt odniesienia

Stan na 16 listopada 2026. Gałąź `second-network`. Krok 3 z [planu implementacji](Plan%20implementacji.md).

## Cel

Sprawdzić, jak nasza sieć (Depth Anything V2 Metric, wariant A) wypada na tle innej gotowej sieci głębi, zanim
zaczniemy ją dostrajać.

## Co zrobiliśmy

- Nowy plik `scripts/depth_networks.py`: jedna funkcja `load_network(nazwa)` zwraca sieć, która z obrazu robi mapę
  głębi w metrach. Nazwy: `A` (gotowy Depth Anything V2), `B` i `C` (wersje dostrojone, powstaną w etapie 6)
  oraz `depthpro`.
- `scripts/evaluate_kitti.py` przyjmuje nazwę sieci jako trzeci argument i zapisuje wynik do
  `results/kitti/<lista>_<sieć>.csv`.
- Depth Pro policzony na tych samych 100 klatkach walidacyjnych KITTI co wariant A.

Polecenie:

```bash
.venv/bin/python scripts/evaluate_kitti.py val 100 depthpro
```

## Wynik (100 klatek walidacyjnych KITTI, 344 auta)

AbsRel, w nawiasie błąd ze znakiem (plus oznacza „za daleko”).

| Odległość | Aut dopasowanych | A: Depth Anything V2 | Depth Pro |
| --- | --- | --- | --- |
| 0–20 m | 111 | 10,8% (+6,6) | 7,7% (−2,7) |
| 20–40 m | 127 | 12,0% (+5,1) | 14,1% (−11,9) |
| ponad 40 m | 68 | 11,6% (+2,4) | 17,9% (−16,4) |
| wszystkie | 306 | 11,5% (+5,0) | 12,6% (−9,6) |

| Miara (wszystkie odległości) | A: Depth Anything V2 | Depth Pro |
| --- | --- | --- |
| RMSE | 5,3 m | 6,8 m |
| Auta z błędem poniżej 10% | 56% | 51% |
| δ < 1,25 | 89% | 79% |
| Klatki na sekundę (laptop, razem z YOLO) | 3,4 | 0,5 |

## Wnioski

- Obie sieci są na podobnym poziomie, około 12%. Depth Pro jest lepszy blisko, a nasza sieć daleko.
- Depth Pro **zaniża** odległości i tym mocniej, im dalej (−16% powyżej 40 m). Nasza sieć lekko **zawyża**.
- Porównanie nie jest w pełni równe. Depth Anything V2 Metric Outdoor uczono na Virtual KITTI 2, czyli na symulowanej
  kopii scen KITTI. Depth Pro nigdy nie widział niczego podobnego do KITTI.
- Depth Pro jest około siedem razy wolniejszy (2 s na klatkę na laptopie).
- Nasz punkt wyjścia do dostrajania nie odstaje więc od innej nowoczesnej sieci.

## Odstępstwa od planu

- **Depth Pro zamiast UniDepth V2.** Plan zakładał UniDepth V2 jako model odniesienia. Nie ma go w PyPI, a instalację
  z repozytorium autorów zablokowały ustawienia uprawnień narzędzia, którym pracujemy. Użyliśmy Depth Pro, który plan
  wymieniał jako model opcjonalny i który jest w bibliotece `transformers`. UniDepth V2 można dołożyć później,
  na przykład na Colabie: wystarczy dopisać go do `depth_networks.py`.
- **Depth Pro dostaje prawdziwą ogniskową.** Ta sieć potrafi sama zgadywać ogniskową kamery. Podajemy jej wartość
  z kalibracji, żeby pełniła tę samą rolę co UniDepth: sieć, która zna parametry kamery.
- KITTI ma bardzo szerokie zdjęcia (1242×375), a Depth Pro ściska każdy obraz do kwadratu 1536×1536. Tak działa
  oryginalna implementacja, ale może to tłumaczyć część błędu daleko.

## Co dalej

Etap 5: wybór scen SHIFT, pobranie wycinka i próbne dostrojenie.
