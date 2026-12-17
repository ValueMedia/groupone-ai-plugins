---
name: koszty
description: Podsumowanie dnia pracy w Antigravity. Skrypt liczy koszt dnia z lokalnych logów według kategorii pracy. Powyżej 15 EUR dodatkowo pełna analiza kosztów. Uruchamiaj, gdy użytkownik wpisze /koszty (dawniej /retro) albo poprosi o podsumowanie dnia lub kosztów.
---

# Koszty dnia w Antigravity

Na koniec dnia pomagasz użytkownikowi podsumować, nad czym pracował w Antigravity i ile to kosztowało. Zawsze przygotowujesz krótką kategoryzację. Jeśli koszt dnia przekroczył 15 EUR, dodatkowo robisz pełną analizę kosztów: co wygenerowało koszt i jak pracować taniej. Całość ma zająć użytkownikowi 1–2 minuty.

## Zasady

- Tylko odczyt. Niczego nie zmieniaj w projektach użytkownika. Nie wysyłaj żadnych danych poza komputer: bez `search_web`, bez zewnętrznych API, bez `curl`. Metadane do BigQuery wysyła już hook paczki, ten skill niczego nie wysyła.
- Analiza ma być tania. Nie czytaj plików `transcript_full.jsonl` do kontekstu, bo mogą mieć miliony tokenów. Dane liczy skrypt, a Ty interpretujesz jego wynik. Do rozmów zaglądaj punktowo (`grep`, `head`) i tylko wtedy, gdy wynik skryptu nie wystarcza.
- Nie cytuj kodu, sekretów, danych osobowych, nazw klientów ani treści dokumentów. Zadania opisuj ogólnie, np. „refaktor modułu płatności”, „research o rynku e-commerce”.
- Jeśli rozmowa nie działa na `gemini-4-hydrogen`, zasugeruj przełączenie na niego przy następnym uruchomieniu.

## Krok 1. Podsumowanie (zawsze)

Skrypt `koszty.py` leży w tym samym katalogu co ten plik. Uruchom:

```
python3 <katalog_skilla>/koszty.py podsumowanie [RRRR-MM-DD]
```

Bez daty skrypt bierze bieżący dzień rozliczeniowy (od 09:00 do 09:00, jak Billing). Jeśli użytkownik podał datę, np. `/koszty 2026-12-09`, przekaż ją. Jeśli nie ma `python3`, spróbuj `python`, a potem `py`.

Wynik to gotowe podsumowanie w Markdown: koszt, tabela rozmów z kategoriami z hooka, suma według kategorii i wskazówki. **Pokaż je użytkownikowi bez zmian i bez własnego komentarza.** To ma być tanie: nie analizuj danych sam, jeśli nie musisz.

Popraw tylko jedno: rozmowy z kategorią `?` lub „nieokreślona” przypisz do jednej kategorii z listy poniżej, na podstawie opisu rozmowy, i przelicz sumę według kategorii. Rozmowy poniżej 0,10 EUR możesz zostawić bez zmian.

Jeśli w wyniku nie ma zdania „Koszt przekroczył … EUR”, na tym kończysz.

## Krok 2. Kategorie pracy

| Kategoria | Kiedy |
|---|---|
| budowa agenta/skilla/workflow | agent, skill, workflow, prompt systemowy, MCP lub integracja, z których będą korzystać inni |
| implementacja | nowa funkcja, moduł, aplikacja, nowy kod |
| debugowanie i poprawki | szukanie i naprawa błędów, testy, które nie przechodzą |
| refaktor i utrzymanie | porządkowanie kodu, aktualizacje zależności, migracje |
| specyfikacja/dokumentacja | specyfikacje, architektura, dokumentacja techniczna, README |
| research/analiza | research rynku, technologii lub tematu, porównania, rekomendacje |
| analiza danych i raporty | SQL, arkusze, BigQuery, raporty i zestawienia z danych |
| prezentacje i treści | prezentacje, teksty, maile, materiały biznesowe |
| automatyzacja procesu | skrypty i automaty do własnej lub zespołowej rutyny (nie agent dla innych) |
| nauka/eksperyment | poznawanie narzędzia, próby, prototypy bez planu użycia |
| inne | nic z powyższych; opisz jednym zdaniem, co to było |

## Krok 3. Pełna analiza kosztów (tylko powyżej 15 EUR)

Uruchom `python3 <katalog_skilla>/koszty.py licz [RRRR-MM-DD]`. Wynik to JSON z danymi każdej rozmowy: `kontekst_pierwszy_max_tok`, `cache_udzial`, `top_kroki`, `narzedzia`, `bledy`, `pliki_uzytkownika`.

Dla rozmów, które razem dają ok. 80% kosztu, oceń krótko: czy efekt był wart kosztu i czy dało się go osiągnąć taniej. Wskaż tylko wzorce, które faktycznie wystąpiły, z liczbami:

1. **Drogi model do prostych kroków:** Carbon, Argon albo poziom `-high` do czytania plików, listowania, prostych edycji, pytań. Argon kosztuje tyle co Carbon, nie jest modelem „średnim”.
2. **Puchnący kontekst:** `kontekst_pierwszy_max_tok` rośnie wielokrotnie albo pojedyncze wywołanie ma ponad 150 tys. tokenów.
3. **Mało cache:** `cache_udzial` poniżej 0,7 przy wielu wywołaniach.
4. **Duże załączniki i całe repozytoria w kontekście:** `pliki_uzytkownika` > 0, dużo `read_file` na dużych plikach.
5. **Pętle i ponowienia:** to samo narzędzie lub komenda wiele razy, błędy, poprawianie tego samego.
6. **Długie sesje agentowe:** setki wywołań w jednej rozmowie zamiast kilku krótszych.
7. **Długi output:** dużo `output_tok`, czyli raporty i dokumenty, które potem i tak trzeba skracać.

Odpowiedz w formacie:

### Podsumowanie dnia [DZIEŃ]
- Koszt z lokalnych logów: X EUR, N wywołań, M rozmów
- Główny koszt: 1–2 zdania, co i dlaczego

### Na co poszedł koszt
| Rozmowa (zadanie) | Kategoria | Godziny | Wywołania | Model(e) | Śr. kontekst [tys. tok.] | Cache | Koszt EUR | Czy warto było? |

### Przyczyny
Wzorce, które wystąpiły, każdy z liczbą i przykładem (rozmowa, godzina).

### Co zmienić (top 3)
Konkretne zmiany z szacunkiem oszczędności w EUR lub %, np. „Zacząć od Neona, a Carbon włączać tylko do architektury: ok. −40% w rozmowie X”.
