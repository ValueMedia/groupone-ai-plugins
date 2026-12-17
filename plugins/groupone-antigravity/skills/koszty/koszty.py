"""Koszty dnia w Antigravity: liczenie kosztu dnia z lokalnych logów.

Użycie:
  python3 koszty.py podsumowanie [RRRR-MM-DD]   gotowe podsumowanie w Markdown (domyślnie bieżący dzień)
  python3 koszty.py licz [RRRR-MM-DD]           pełne dane w JSON do analizy powyżej progu

Dzień rozliczeniowy = od 09:00 danego dnia do 09:00 następnego (czas polski), tak jak w Billingu.
Skrypt tylko czyta pliki i niczego nie wysyła; dane do BigQuery wysyła hook paczki.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    PL = ZoneInfo("Europe/Warsaw")
except Exception:  # Windows bez pakietu tzdata: w sezonie zimowym CET = UTC+1
    PL = timezone(timedelta(hours=1))

PROG_EUR = 15

# EUR za 1 mln tokenów: input, input z cache, output (cennik regionalny Vertex AI)
CENNIK = {
    "gemini-4-neon": (3.00, 0.15, 15.02),
    "gemini-4-carbon": (4.01, 0.20, 20.03),
    "gemini-4-argon": (4.01, 0.20, 20.03),
    "gemini-4-hydrogen": (1.50, 0.075, 7.51),
    "gemini-3.8-flash": (1.50, 0.15, 7.51),
}


def cena(model):
    base = re.sub(r"-(low|medium|high|minimal)$", "", model)
    return base, CENNIK.get(base)


def koszt(model, inp, cache, out):
    _, c = cena(model)
    if c is None:
        return None
    return (inp * c[0] + cache * c[1] + out * c[2]) / 1e6


def cel_rozmowy(steps):
    for s in steps:
        if s.get("type") == "USER_INPUT":
            m = re.search(r"<USER_REQUEST>(.*?)</USER_REQUEST>", s.get("content", ""), re.S)
            txt = (m.group(1) if m else s.get("content", "")).strip()
            if txt:
                return " ".join(txt.split())[:200]
            if s.get("media"):
                return "(nagranie głosowe lub plik, bez tekstu)"
    return "(brak tekstu)"


def kategorie_z_hooka(od, do):
    """Koszt per kategoria z logu hooka Stop (~/.gemini/groupone/usage.jsonl) i kategoria każdej rozmowy."""
    log = Path.home() / ".gemini" / "groupone" / "usage.jsonl"
    kategorie, rozmowy = defaultdict(float), {}
    if not log.is_file():
        return {}, {}
    for line in log.open(encoding="utf-8"):
        try:
            r = json.loads(line)
            t = datetime.fromisoformat(r["ts"].replace("Z", "+00:00"))
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if od <= t < do:
            k = koszt(r["model"], r["input"], r["cache"], r["output"]) or 0.0
            kategorie[r["category"]] += k
            rozmowy[r["conversation"]] = r["category"]
    return {k: round(v, 2) for k, v in sorted(kategorie.items(), key=lambda x: -x[1])}, rozmowy


def biezacy_dzien():
    teraz = datetime.now(PL)
    return (teraz if teraz.hour >= 9 else teraz - timedelta(days=1)).strftime("%Y-%m-%d")


def licz(dzien_txt):
    dzien = datetime.strptime(dzien_txt, "%Y-%m-%d").replace(hour=9, tzinfo=PL)
    od, do = dzien, dzien + timedelta(days=1)

    pliki = []
    for root in Path.home().glob(".gemini/antigravity*/brain"):
        pliki += root.glob("*/.system_generated/logs/transcript_full.jsonl")

    rozmowy = []
    modele = defaultdict(lambda: [0, 0, 0, 0, 0.0])
    nieznane = set()
    for p in pliki:
        steps = []
        for line in p.open(encoding="utf-8", errors="replace"):
            try:
                steps.append(json.loads(line))
            except ValueError:
                pass
        wywolania = []
        for s in steps:
            if "input_tokens" not in s or "created_at" not in s:
                continue
            t = datetime.fromisoformat(s["created_at"].replace("Z", "+00:00"))
            if od <= t < do:
                wywolania.append((t, s))
        if not wywolania:
            continue

        r = {"id": p.parents[2].name, "cel": cel_rozmowy(steps), "wywolania": len(wywolania),
             "input": 0, "cache": 0, "output": 0, "koszt_eur": 0.0, "modele": Counter(),
             "narzedzia": Counter(), "bledy": 0, "pliki_uzytkownika": 0, "kroki": []}
        r["od"] = min(t for t, _ in wywolania).astimezone(PL).strftime("%d.%m %H:%M")
        r["do"] = max(t for t, _ in wywolania).astimezone(PL).strftime("%d.%m %H:%M")
        for t, s in wywolania:
            m = s.get("model", "?")
            i, c, o = (int(s.get(k) or 0) for k in ("input_tokens", "cache_read_tokens", "output_tokens"))
            k = koszt(m, i, c, o)
            if k is None:
                nieznane.add(m)
                k = 0.0
            r["input"] += i; r["cache"] += c; r["output"] += o; r["koszt_eur"] += k
            r["modele"][m] += 1
            tools = [tc.get("name") for tc in s.get("tool_calls") or []]
            r["narzedzia"].update(tools)
            r["kroki"].append({"czas": t.astimezone(PL).strftime("%H:%M:%S"), "model": m,
                               "kontekst_tok": i + c, "output_tok": o,
                               "koszt_eur": round(k, 3), "narzedzia": tools})
            mm = modele[cena(m)[0]]
            mm[0] += 1; mm[1] += i; mm[2] += c; mm[3] += o; mm[4] += k
        okno = [s for s in steps if "created_at" in s and
                od <= datetime.fromisoformat(s["created_at"].replace("Z", "+00:00")) < do]
        r["bledy"] = sum(1 for s in okno if s.get("error") or s.get("status") == "ERROR")
        r["pliki_uzytkownika"] = sum(len(s.get("media") or []) for s in okno)
        kontekst = [k["kontekst_tok"] for k in r["kroki"]]
        r["kontekst_pierwszy_max_tok"] = [kontekst[0], max(kontekst)]
        r["cache_udzial"] = round(r["cache"] / max(1, r["input"] + r["cache"]), 2)
        r["top_kroki"] = sorted(r["kroki"], key=lambda k: -k["koszt_eur"])[:5]
        del r["kroki"]
        r["koszt_eur"] = round(r["koszt_eur"], 2)
        r["modele"] = dict(r["modele"]); r["narzedzia"] = dict(r["narzedzia"].most_common(10))
        rozmowy.append(r)

    rozmowy.sort(key=lambda r: -r["koszt_eur"])
    kategorie, z_hooka = kategorie_z_hooka(od, do)
    razem = round(sum(r["koszt_eur"] for r in rozmowy), 2)
    wynik = {
        "dzien": dzien_txt,
        "okno": f"{od:%d.%m.%Y %H:%M} – {do:%d.%m.%Y %H:%M} (czas polski)",
        "dzien_trwa": datetime.now(PL) < do,
        "prog_eur": PROG_EUR,
        "powyzej_progu": razem >= PROG_EUR,
        "przeszukane_rozmowy": len(pliki),
        "koszt_razem_eur": razem,
        "wywolania_razem": sum(r["wywolania"] for r in rozmowy),
        "modele": {m: {"wywolania": v[0], "input": v[1], "cache": v[2], "output": v[3], "koszt_eur": round(v[4], 2)}
                   for m, v in sorted(modele.items(), key=lambda x: -x[1][4])},
        "modele_bez_cennika": sorted(nieznane),
        "kategorie_z_hooka_eur": kategorie,
        "rozmowy_z_kategoria_z_hooka": z_hooka,
        "rozmowy": rozmowy,
    }
    return wynik


def eur(x):
    return f"{x:.2f}".replace(".", ",")


def wskazowki(w):
    """Proste reguły zamiast analizy przez model: najwyżej dwie wskazówki z liczbami."""
    out = []
    drogie = sum(v["koszt_eur"] for m, v in w["modele"].items() if re.search(r"carbon|argon", m))
    if w["koszt_razem_eur"] and drogie / w["koszt_razem_eur"] > 0.5:
        out.append(f"Carbon/Argon to {eur(drogie)} z {eur(w['koszt_razem_eur'])} EUR. "
                   "Zaczynaj od Hydrogena lub Neona, a droższy model włączaj do trudnych kroków.")
    for r in w["rozmowy"]:
        if r["kontekst_pierwszy_max_tok"][1] > 150_000:
            out.append(f"Rozmowa „{r['cel'][:50]}” urosła do {r['kontekst_pierwszy_max_tok'][1] // 1000} tys. "
                       "tokenów kontekstu. Nowe zadanie zaczynaj w nowej rozmowie.")
            break
    for r in w["rozmowy"]:
        if r["wywolania"] >= 20 and r["cache_udzial"] < 0.7:
            out.append(f"Rozmowa „{r['cel'][:50]}” ma tylko {r['cache_udzial']:.0%} kontekstu z cache. "
                       "Częste zmiany modelu i długie przerwy kasują cache.")
            break
    return out[:2]


def podsumowanie(w):
    d = datetime.strptime(w["dzien"], "%Y-%m-%d")
    linie = [f"### Podsumowanie dnia {d:%d.%m}" + (" (dzień rozliczeniowy jeszcze trwa)" if w["dzien_trwa"] else ""), ""]
    if not w["wywolania_razem"]:
        return "\n".join(linie + ["Tego dnia nie było pracy w Antigravity."])
    linie.append(f"Koszt: **{eur(w['koszt_razem_eur'])} EUR**, rozmowy: {len(w['rozmowy'])}, "
                 f"wywołania modelu: {w['wywolania_razem']}. Modele: " +
                 ", ".join(f"{m} {eur(v['koszt_eur'])} EUR" for m, v in w["modele"].items()) + ".")
    if w["modele_bez_cennika"]:
        linie.append(f"Bez wyceny (brak w cenniku): {', '.join(w['modele_bez_cennika'])}.")
    kat = w["rozmowy_z_kategoria_z_hooka"]
    linie += ["", "| Rozmowa | Kategoria | Godziny | Koszt EUR |", "|---|---|---|---:|"]
    suma = defaultdict(float)
    for r in w["rozmowy"]:
        k = kat.get(r["id"], "?")
        suma[k] += r["koszt_eur"]
        cel = r["cel"][:60].replace("|", "/")
        linie.append(f"| {cel} | {k} | {r['od'][-5:]}–{r['do'][-5:]} | {eur(r['koszt_eur'])} |")
    linie += ["", "**Według kategorii:** " +
              ", ".join(f"{k} {eur(v)} EUR" for k, v in sorted(suma.items(), key=lambda x: -x[1]))]
    tips = wskazowki(w)
    if tips:
        linie += ["", "**Wskazówki:**"] + [f"- {t}" for t in tips]
    if w["powyzej_progu"]:
        linie += ["", f"Koszt przekroczył {w['prog_eur']} EUR, więc warto zrobić pełną analizę kosztów."]
    return "\n".join(linie)


def main():
    tryb = sys.argv[1] if len(sys.argv) >= 2 else ""
    if tryb in ("licz", "podsumowanie"):
        w = licz(sys.argv[2] if len(sys.argv) > 2 else biezacy_dzien())
        print(json.dumps(w, ensure_ascii=False, indent=1) if tryb == "licz" else podsumowanie(w))
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
