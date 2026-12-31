#!/usr/bin/env python3
"""
Lagrer antall besøk per dag. Nettsiden teller ett besøk i Abacus (gratis, anonym teller) hver gang den åpnes.
Her hentes tallene for de siste dagene og lagres i data/meta/besok.csv, så de ikke går tapt om telleren
forsvinner. Skriver web/besok.json. kilde: "teller" = telt, "manuell" = lagt inn for hånd.
"""
import csv
import json
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROT = Path(__file__).resolve().parent
FIL = ROT / "data" / "meta" / "besok.csv"
UT = ROT / "web" / "besok.json"
API = "https://abacus.jasoncameron.dev/get/busslogg-ostfold/besok-"


def hent(dato):
    try:
        req = urllib.request.Request(API + dato, headers={"User-Agent": "busslogg"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return int(json.load(r)["value"])
    except urllib.error.HTTPError as e:
        if e.code == 404:      # ingen besøk telt den dagen
            return None
        raise


def main():
    dager = {}
    if FIL.exists():
        with FIL.open(encoding="utf-8") as fh:
            dager = {r["dato"]: (int(r["antall"]), r["kilde"]) for r in csv.DictReader(fh)}
    naa = datetime.now(ZoneInfo("Europe/Oslo"))
    try:
        for i in range(3):
            d = (naa - timedelta(days=i)).strftime("%Y-%m-%d")
            n = hent(d)
            gammel = dager.get(d)
            # Tall lagt inn for hånd og høyere tall vi alt har lagret, overskrives aldri
            if n is not None and (gammel is None or gammel[1] == "teller" and n > gammel[0]):
                dager[d] = (n, "teller")
    except Exception as e:
        print("Fikk ikke hentet besøkstall:", e)
    FIL.parent.mkdir(parents=True, exist_ok=True)
    with FIL.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["dato", "antall", "kilde"])
        for d in sorted(dager):
            w.writerow([d, *dager[d]])
    UT.parent.mkdir(exist_ok=True)
    UT.write_text(json.dumps({"dager": [[d, *dager[d]] for d in sorted(dager)]}, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
