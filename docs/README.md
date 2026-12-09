# Wizja komputerowa: odległość do pojazdów

Dokumenty Łukasza Kubika i Pawła Mroczka do projektu „Szacowanie odległości do pojazdów z pojedynczej kamery
w trudnych warunkach pogodowych”. Kod i pierwsze wyniki opisuje [główne README](../README.md).

- [Opis projektu](Opis%20projektu.md): założenia z 3 listopada 2026 r., czyli metody, zbiory danych i zakres
  eksperymentu.
- [Plan implementacji](Plan%20implementacji.md): aktualny stan prac, najbliższe kroki, definicje, metody i dane.
- [Wyniki KITTI](Wyniki%20KITTI.md): etapy 1 i 2, czyli błąd trzech metod w dobrej pogodzie i sposób wyboru ustawień.
- [Etap 3: druga sieć głębi](Etap%203%20-%20druga%20sieć%20głębi.md): Depth Pro jako punkt odniesienia dla naszej sieci
  (UniDepth V2 doszedł 8 grudnia).
- [Etap 5: SHIFT i próbne dostrojenie](Etap%205%20-%20SHIFT%20i%20próbne%20dostrojenie.md): dane do dostrajania, dwa znalezione
  problemy z kamerą i wynik próby.
- [Etap 6: warianty A, B i C](Etap%206%20-%20warianty%20A%20B%20C.md): dostrojenie na 600 klatkach, porównanie na SHIFT
  i KITTI, kłopot z zasłoniętymi autami w etykietach SHIFT.
- Sprawozdanie 2, oddane 9 grudnia 2026 r.:
  - [wersja oddana (PDF)](raport912/Sprawozdanie%202%20-%20wersja%20oddana.pdf);
  - [wersja robocza](raport912/Sprawozdanie%202.md): cały projekt od początku, ze źródłem każdej liczby. Zawiera
    metody, sposób liczenia odległości z ramki, zbiory, douczanie, wyniki na KITTI i SHIFT, test na prawdziwej
    złej pogodzie (STF): tabele pogoda × odległość dla trzech metod i wariantów A, B, C, porównanie z UniDepth V2
    i Depth Pro, oraz dalsze plany.
- [Weryfikacja po sprawozdaniu 2](Weryfikacja%20po%20sprawozdaniu%202.md): czy kod, dane i metody działają tak,
  jak opisujemy, oraz lista poprawek kodu, błędów faktów i pytań do zespołu.
  Materiały źródłowe w `raport912/`:
  - [lista zmian merytorycznych w sprawozdaniu](raport912/Zmiany%20merytoryczne%20w%20sprawozdaniu%202.md);
  - [pierwotna wersja weryfikacji](raport912/Weryfikacja%20implementacji%20-%20wersja%20pierwotna.md).
- [Plan implementacji v2](Plan%20implementacji%20v2.md): propozycja planu do 5.01 i 13.01 po obu weryfikacjach.
  Co robimy, w jakiej kolejności i co odpuszczamy. Do połączenia z planem implementacji.
- [Prezentacja 1](PREZENTACJA%201/): [slajdy (PDF)](PREZENTACJA%201/Prezentacja%20WK%201.pdf)
  i [plan prezentacji](PREZENTACJA%201/Plan%20prezentacji%201.md) z 4 listopada 2026 r. Ten etap jest zakończony.
