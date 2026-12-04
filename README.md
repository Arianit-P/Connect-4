# 4 i rad med AI - Grupp 02

## Gruppmedlemmar
- Amir Eihab El Abidou (amel6385)
- Arianit Paso (arpa2015) 
- Omar Almassri (omal7554)

## Beskrivning

Detta är en implementation av spelet 4 i rad med en AI-motståndare som använder minimax-algoritmen med alpha-beta pruning. Spelet spelas på en 6x7 spelplan där användaren och AI-motståndaren turas om att placera brickor. Den första spelaren som får fyra brickor i rad (horisontellt, vertikalt eller diagonalt) vinner, medan det blir oavgjort om spelplanen blir full. AI:n utvärderar spelplanen genom att betygsätta positioner baserat på mönster av brickor för att fatta sina beslut.

## Systemkrav och förutsättningar

- Python 
- NumPy 
- Pygame 

## Installation och körning

1. Installera de nödvändiga biblioteken om du inte redan har dem:
   ```bash
   pip install numpy pygame
   ```
2. Starta spelet:
   ```bash
   python connect_four.py
   ```

## Förväntad funktionalitet

- Spelet startar med ett grafiskt gränssnitt där spelplanen visas.
- Användaren kan med musen placera sina brickor i valfri kolumn genom att trycka på vänster musknapp.
- AI-motståndaren gör automatiskt sitt drag.
- Spelet avgör automatiskt när någon får fyra i rad och visar ett meddelande om vinst.
- Om spelplanen blir full utan att någon vinner, visas ett meddelande som säger att det blev oavgjort.
- Efter att spelet är slut stängs fönstret automatiskt.
