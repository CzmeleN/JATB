# Raport 04

## Progress

- Wytrenowaliśmy algorytm NEAT. Teraz przejeżdza pierwszą mapę w 29s. 
- Zdebugowaliśmy input który dostawaliśmy od TMInterface. 
- W celu ułatwienia treningu wprowadziliśmy normalizacje danych przekazywanych do bota
- Polepszyliśmy hiperparametry w NEAT, dzięki temu mamy około 10 gatunków przy 150 osobnikach
- Dodaliśmy hack który pozwala na natychmiastowy restart po ukończeniu całej trasy
- Dodaliśmy przyśpieszenie czasu gry i uczymy boty na 6 instancjach gry na 8 krotnym przyśpieszeniu czasu
- Dodaliśmy zczytywanie checkpointów przejechanych oraz preprocessing checkpointów - dystansy do najbliższych
- Na podstawie informacji jaki jest należyty checkpoint w centerline dodaliśmy zamrożenie progressu jeśli został ominięty
- Dodaliśmy nowy input handler bazujący na danych o checkpointach
  
### Oba modele są w stanie przejechać A01-White

nagrania jak jeździ teraz NEAT:

- przyśpieszenie 1x gry:

https://github.com/user-attachments/assets/c3cedc26-a113-47ae-b54a-04553ffdbe68

- przyśpieszenie 4x gry:

https://github.com/user-attachments/assets/c340e950-ecbd-45da-a993-8d9b4d33f3e3

nagranie jak jeździ teraz DQN:

https://github.com/user-attachments/assets/16f53c81-391e-41ef-b19c-0cc4380507a5

## Plany na przyszłość

- wytrenowanie modeli na pozostałych mapach
- udoskonalenia pozwalające nam na dokładniejszą walidację przejazdu na mapach z kilkoma okrążeniami
- pauzowanie gry z czekaniem na wynik z modelu i porównanie z podejściem real-time
