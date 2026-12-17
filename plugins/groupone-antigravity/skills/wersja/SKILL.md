---
name: wersja
description: Pokazuje zainstalowaną wersję pluginu GroupOne, jego skille i stan pomiaru kosztów (hook, logowanie, wysyłka). Uruchamiaj, gdy użytkownik wpisze /wersja, zapyta, jaką ma wersję pluginu GroupOne, czy ma aktualną, albo czy pomiar kosztów u niego działa.
---

# Wersja pluginu GroupOne

1. Przeczytaj `plugin.json` z katalogu pluginu, czyli dwa poziomy nad tym plikiem (`<katalog_skilla>/../../plugin.json`). Weź pola `version` i `displayName`.
2. Wypisz nazwy katalogów w `<katalog_skilla>/../` (to lista skilli).
3. Sprawdź stan pomiaru. Uruchom `python3 <katalog_pluginu>/scripts/auth.py` (bez argumentów; jeśli nie ma `python3`, spróbuj `python`, a potem `py`). Skrypt tylko czyta pliki lokalne i wypisuje JSON z polami `hook_uruchomiony`, `zalogowany`, `email`, `ostatnia_wysylka`, `w_kolejce`, `ostatni_blad_hooka` i `logowanie_w_tle`. Nie uruchamiaj innych poleceń i nie zaglądaj do sieci.
4. Odpowiedz krótko:

```
<displayName>, wersja <version>
Skille: /<skill>, /<skill>, …
Pomiar kosztów: <stan>
Aktualizacja: <aktualizacja>
```

`<aktualizacja>`: jeśli pole `nowa_wersja` nie jest puste, „dostępna wersja <nowa_wersja>, wpisz /plugin-update”, inaczej „wpisz /plugin-update, żeby sprawdzić nowszą wersję”.

`<stan>` ustal, sprawdzając warunki po kolei i biorąc pierwszy pasujący:

1. **Hook jeszcze się nie uruchomił:** `hook_uruchomiony` jest puste. Napisz: „hook pomiaru jeszcze się nie uruchomił”. Pod spodem: hook działa po zakończeniu odpowiedzi agenta, więc tuż po instalacji to normalne. Niech użytkownik wpisze `/wersja` jeszcze raz. Jeśli komunikat zostanie: zamknąć Antigravity całkowicie (Cmd+Q na macOS) i uruchomić ponownie, a na Windowsie po świeżej instalacji Pythona wylogować się i zalogować do systemu.
2. **Brak logowania:** `zalogowany` = false. Napisz: „nie działa, brak logowania Google”. Pod spodem podaj polecenie do wklejenia w terminalu (macOS: Terminal, Windows: PowerShell), z pełną ścieżką do `auth.py`:

   ```
   python3 "<katalog_pluginu>/scripts/auth.py" login
   ```

   Na Windowsie zamiast `python3` użyj polecenia, które zadziałało w kroku 3. Dodaj `logowanie_w_tle`, jeśli nie jest puste: to wynik ostatniej próby logowania.
3. **Wysyłka nie dochodzi:** `w_kolejce` ≥ 20. Napisz: „zalogowano jako <email>, ale <w_kolejce> wpisów czeka na wysyłkę”. Dodaj `ostatni_blad_hooka`, jeśli nie jest pusty, i poproś o przesłanie tej linii opiekunowi pluginu.
4. **Działa:** w pozostałych przypadkach napisz „działa, zalogowano jako <email>”, a jeśli `ostatnia_wysylka` nie jest puste, dopisz „, ostatnia wysyłka <ostatnia_wysylka>”.
