#!/usr/bin/env python3
"""
Historikk tilbake til Nobina overtok: punktlighet per dag og linje fra Enturs månedsarkiv.

Entur har hele måneder med gjennomførte turer (siri-et/monthly) fra 2020. Skriptet henter månedene som mangler,
regner ut hver tur på samme måte som arkiv.py, og lagrer bare summene per dag og linje:

  data/historikk/ÅÅÅÅ-MM.csv   dato, linje, turer, innstilt, sum_avg, n_avg, sum_ank, n_ank, n_sent

Bare turer med Nobinas operatørkode (254) telles, så selskapene som kjørte før er ikke med.
"""
import argparse
import csv
import gzip
import io
import re
import shutil
import sys
import tempfile
import time
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

import arkiv
import operatorer
from oppsett import UTELATTE_LINJER

UT = Path(__file__).resolve().parent / "data" / "historikk"
BOTTE = "https://storage.googleapis.com/siri_et_files_data-entur-no/"
FORSTE = (2023, 7)
FELT = ["dato", "linje", "turer", "innstilt", "sum_avg", "n_avg", "sum_ank", "n_ank", "n_sent"]
TRENGS = ("lineRef", "directionRef", "operatingDate", "serviceJourneyId", "operatorRef", "extraJourney",
          "journeyCancellation", "sequenceNr", "stopCancellation", "estimated", "aimedArrivalTime", "arrivalTime",
          "aimedDepartureTime", "departureTime")


def filer(mnd):
    with urllib.request.urlopen(f"{BOTTE}?prefix=siri-et/monthly/{mnd}/OST/", timeout=60) as r:
        return re.findall(r"<Key>([^<]+\.csv\.gz)</Key>", r.read().decode())


def les(nokkel, turer):
    with tempfile.TemporaryFile() as tmp:
        with urllib.request.urlopen(BOTTE + nokkel, timeout=300) as r:
            shutil.copyfileobj(r, tmp)
        tmp.seek(0)
        pakket = tmp.read(2) == b"\x1f\x8b"                 # lagringen pakker av og til ut filen selv
        tmp.seek(0)
        fh = io.TextIOWrapper(gzip.GzipFile(fileobj=tmp) if pakket else tmp, encoding="utf-8", newline="")
        rd = csv.reader(fh)
        hode = next(rd)
        ix = [hode.index(k) for k in TRENGS]
        o, sj, d = (hode.index(k) for k in ("operatorRef", "serviceJourneyId", "operatingDate"))
        for r in rd:
            if len(r) > o and r[o] == operatorer.NOBINA_REF and r[sj]:
                turer[(r[d], r[sj])].append(dict(zip(TRENGS, [sys.intern(r[i]) for i in ix])))


def summer(turer, mnd):
    ut = defaultdict(lambda: [0] * 7)
    for (dato, _), rader in turer.items():
        if not dato.startswith(mnd):
            continue
        try:
            t = arkiv.oppsummer(rader)
        except (ValueError, KeyError, TypeError):
            continue
        if t["linje"] in UTELATTE_LINJER:
            continue
        s = ut[(dato, t["linje"])]
        s[0] += 1
        if t["innstilt"] == "1":
            s[1] += 1
            continue
        for i, k in ((2, "avgang_forsinkelse"), (4, "ankomst_forsinkelse")):
            v = t[k]
            if v not in ("", None) and abs(v) < 3300:          # forskjøvet en hel time i Enturs data
                s[i] += v
                s[i + 1] += 1
                if k == "ankomst_forsinkelse":
                    s[6] += v > 180
    return ut


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--minutter", type=float, default=30, help="start ikke på en ny måned etter så lang tid")
    a = p.parse_args()
    t0, i_dag = time.time(), date.today()
    UT.mkdir(parents=True, exist_ok=True)
    y, m = i_dag.year, i_dag.month
    while (y, m) > FORSTE:                                     # nyeste måned først
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
        mnd = f"{y}-{m:02d}"
        sti = UT / f"{mnd}.csv"
        if sti.exists():
            continue
        if time.time() - t0 > a.minutter * 60:
            print("Tiden er brukt opp, fortsetter neste gang")
            break
        try:
            nokler = filer(mnd)
            if not nokler:
                print(f"{mnd}: ikke publisert ennå")
                continue
            turer = defaultdict(list)
            for n in nokler:
                les(n, turer)
            ut = summer(turer, mnd)
            tmp = sti.with_suffix(".tmp")
            with tmp.open("w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow(FELT)
                for k, s in sorted(ut.items()):
                    w.writerow([*k, *s])
            tmp.replace(sti)
            print(f"{mnd}: {sum(s[0] for s in ut.values())} turer, {len({k[0] for k in ut})} dager, {time.time() - t0:.0f} s")
        except Exception as e:
            print(f"{mnd}: feil: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
