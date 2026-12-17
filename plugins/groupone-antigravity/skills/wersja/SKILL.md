---
name: wersja
description: Pokazuje zainstalowaną wersję pluginu GroupOne i jego skille. Uruchamiaj, gdy użytkownik wpisze /wersja albo zapyta, jaką ma wersję pluginu GroupOne lub czy ma aktualną.
---

# Wersja pluginu GroupOne

1. Przeczytaj `plugin.json` z katalogu pluginu, czyli dwa poziomy nad tym plikiem (`<katalog_skilla>/../../plugin.json`). Weź pola `version` i `displayName`.
2. Wypisz nazwy katalogów w `<katalog_skilla>/../` (to lista skilli).
3. Odpowiedz krótko, bez innych narzędzi i bez zaglądania do sieci:

```
GroupOne: <displayName>, wersja <version>
Skille: /<skill>, /<skill>, …
Aktualizacja: uruchom ponownie linię instalacyjną z README i zrestartuj Antigravity.
```
