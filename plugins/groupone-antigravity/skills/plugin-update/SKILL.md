---
name: plugin-update
description: Aktualizuje plugin GroupOne do najnowszej wersji, uruchamiając oficjalny instalator z README. Uruchamiaj, gdy użytkownik wpisze /plugin-update (dawniej /aktualizuj) albo poprosi o aktualizację pluginu GroupOne.
---

# Aktualizacja pluginu GroupOne

1. Przeczytaj `version` z `<katalog_skilla>/../../plugin.json`. To wersja przed aktualizacją.
2. Uruchom w terminalu instalator, ten sam co w README. Nie uruchamiaj żadnych innych poleceń sieciowych.
   - macOS i Linux:
     ```
     curl -fsSL https://raw.githubusercontent.com/ValueMedia/groupone-ai-plugins/main/install.sh | bash
     ```
   - Windows:
     ```
     powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/ValueMedia/groupone-ai-plugins/main/install.ps1 | iex"
     ```
   Instalator wypisuje linię z nową wersją (`✓ groupone-antigravity X` albo `OK groupone-antigravity X`). Jeśli wypisze „Otwieram przeglądarkę”, powiedz użytkownikowi, żeby w przeglądarce wybrał konto `@groupone.com.pl`, i poczekaj na koniec polecenia.
3. Odpowiedz krótko:
   - wersja się zmieniła: „Zaktualizowano z <stara> do <nowa>. Zamknij Antigravity całkowicie (Cmd+Q na macOS) i uruchom ponownie, żeby zmiany zadziałały.”
   - wersja ta sama: „Masz najnowszą wersję (<wersja>).”
   - błąd: pokaż ostatnie linie wyniku instalatora i podaj linię instalacyjną z README do uruchomienia ręcznie.
