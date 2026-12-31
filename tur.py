#!/usr/bin/env python3
"""
Stopplister per tur: planlagt tid, forsinkelse og opphold på hver holdeplass (bare Nobina).

  data/turidag/ÅÅÅÅ-MM-DD-TT.json   dagens turer, delt på avgangstimen. Loggeren fyller dem ut fra SIRI-ET (avvik.py)
  data/tur/ÅÅÅÅ-MM-DD.json          hele dagen fra Enturs arkiv, dagen etter (arkiv.py). Ligger i DAGER dager

Format: {"q": [[quay, navn], …], "m": [[[quay-indeks …], [minutter etter avgang …]], …],
         "t": {tur-id: [mønster, avgang i minutter etter midnatt, [forsinkelse s, opphold s, …]]}}
Forsinkelsen gjelder ankomst (avgang på første holdeplass). null = ikke målt, "x" = innstilt stopp.
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

import operatorer
from oppsett import UTELATTE_LINJER

DATA = Path(__file__).resolve().parent / "data"
IDAG, ARKIV = DATA / "turidag", DATA / "tur"
DAGER = 30
_filer, _endret, _navn = {}, set(), None


def navn(quay):
    global _navn
    if _navn is None:
        try:
            _navn = json.loads((DATA / "meta" / "stopp.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _navn = {}
    x = _navn.get("NSR:Quay:" + quay)
    return x[0] if x else ""


def med(linje, operator_ref):
    return linje not in UTELATTE_LINJER and operatorer.fra_ref(operator_ref, "OST", linje) in operatorer.TATT_MED


def sek(a, b):
    return round((a - b).total_seconds()) if a and b else None


def stopp(quay, plan_ank, plan_avg, ank, avg, innstilt, forste, midnatt):
    """[quay, planlagt minutt etter midnatt, forsinkelse, opphold] for én holdeplass, eller None uten planlagt tid."""
    plan = (plan_avg or plan_ank) if forste else (plan_ank or plan_avg)
    if not plan:
        return None
    vis = plan_avg or plan_ank
    d = o = None
    if innstilt:
        d = "x"
    else:
        d = sek(avg, plan_avg) if forste else sek(ank, vis) if ank else sek(avg, vis)
        o = None if forste else sek(avg, ank)
        if d is not None and abs(d) >= 3300:           # forskjøvet en hel time i Enturs data
            d = o = None
        if o is not None and not 0 <= o < 3300:
            o = None
    return [quay.replace("NSR:Quay:", ""), round((vis - midnatt).total_seconds() / 60), d, o]


def pakk(turer):
    q, qi, m, mi, t = [], {}, [], {}, {}
    for id_, st in sorted(turer.items()):
        for s in st:
            if s[0] not in qi:
                qi[s[0]] = len(q)
                q.append([s[0], navn(s[0])])
        start = st[0][1]
        k = (tuple(qi[s[0]] for s in st), tuple(s[1] - start for s in st))
        if k not in mi:
            mi[k] = len(m)
            m.append([list(k[0]), list(k[1])])
        t[id_] = [mi[k], start, [v for s in st for v in s[2:4]]]
    return {"q": q, "m": m, "t": t}


def pakk_ut(obj):
    ut = {}
    for id_, (mi, start, v) in obj["t"].items():
        qs, off = obj["m"][mi]
        ut[id_] = [[obj["q"][a][0], start + b, v[2 * i], v[2 * i + 1]] for i, (a, b) in enumerate(zip(qs, off))]
    return ut


def skriv(sti, turer):
    sti.parent.mkdir(parents=True, exist_ok=True)
    tmp = sti.with_suffix(".tmp")
    tmp.write_text(json.dumps(pakk(turer), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(sti)


def _iso(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone().replace(tzinfo=None) if s else None
    except ValueError:
        return None


def registrer(sj, dato, linje, operator_ref, kall):
    """Tar vare på målte tider for en tur fra SIRI-ET. kall = [{quay, ank, avg, fank, favg, innstilt}] i rekkefølge."""
    if not any(c.get("fank") or c.get("favg") for c in kall) or not med(linje, operator_ref):
        return
    midnatt = datetime.fromisoformat(dato)
    st = [stopp(c["quay"], _iso(c["ank"]), _iso(c["avg"]), _iso(c.get("fank")), _iso(c.get("favg")),
                c["innstilt"], i == 0, midnatt) for i, c in enumerate(kall)]
    st = [s for s in st if s]
    if len(st) < 2:
        return
    id_ = sj.rsplit("ServiceJourney:", 1)[-1]
    n = (dato, f"{st[0][1] // 60 % 24:02d}")
    if n not in _filer:
        try:
            _filer[n] = pakk_ut(json.loads((IDAG / f"{n[0]}-{n[1]}.json").read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError):
            _filer[n] = {}
    gml = _filer[n].get(id_)
    if gml and [s[0] for s in gml] == [s[0] for s in st]:      # behold målinger som har falt ut av strømmen
        st = [[s[0], s[1], g[2] if s[2] is None else s[2], g[3] if s[3] is None else s[3]] for s, g in zip(st, gml)]
    if gml != st:
        _filer[n][id_] = st
        _endret.add(n)


def lagre():
    for n in sorted(_endret):
        skriv(IDAG / f"{n[0]}-{n[1]}.json", _filer[n])
    _endret.clear()


def rydd(i_dag):
    """Sletter dagsfiler eldre enn DAGER dager, og timefilene når dagen har kommet fra arkivet."""
    n = 0
    for p in ARKIV.glob("????-??-??.json"):
        if p.stem < (i_dag - timedelta(days=DAGER + 1)).isoformat():
            p.unlink(); n += 1
    for p in IDAG.glob("????-??-??-??.json"):
        d = p.stem[:10]
        if (ARKIV / f"{d}.json").exists() or d < (i_dag - timedelta(days=5)).isoformat():
            p.unlink(); n += 1
    return n
