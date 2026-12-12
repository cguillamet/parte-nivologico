"""
Descarga METAR de la estación SAWH (Aeropuerto de Ushuaia) desde la API
oficial de aviationweather.gov y los guarda en una base SQLite sin duplicados.

Es la misma estación que muestra Windy (windy.com/station/ad-SAWH).

Uso:
    python metar_sawh.py                  # últimas 48 h, estación SAWH
    python metar_sawh.py --hours 72 --ids SAWH,SAWE

Cada corrida también exporta metar_web.json (todos los reportes de SAWH en la
base, agrupados por día) para subir en la pestaña "Datos" del Parte Nivológico.
En Jupyter: exportar_web() lo regenera sin descargar nada.

La API solo guarda unos pocos días hacia atrás, así que corrérlo al menos
una vez por día (cron / tarea programada) para ir armando el histórico.
"""

from __future__ import annotations  # compatibilidad con Python 3.7/3.8

import argparse
import json
import re
import sqlite3
import urllib.request
from datetime import datetime, timedelta, timezone

API_URL = "https://aviationweather.gov/api/data/metar"
DB_PATH = "nieve.db"
KT_TO_MS = 0.514444  # 1 nudo = 0,514444 m/s
WEB_JSON = "metar_web.json"  # archivo para subir a la página
TZ_LOCAL = timezone(timedelta(hours=-3))  # Ushuaia, sin horario de verano

SCHEMA = """
CREATE TABLE IF NOT EXISTS metar (
    station        TEXT NOT NULL,
    report_time    TEXT NOT NULL,   -- UTC ISO 8601
    temp_c         REAL,
    dewp_c         REAL,
    rh_pct         REAL,            -- humedad relativa calculada
    wind_dir_deg   INTEGER,         -- NULL si es variable (VRB)
    wind_ms        REAL,
    gust_ms        REAL,
    visib          TEXT,            -- en millas terrestres; "6+" = >= 10 km
    pressure_hpa   REAL,
    weather        TEXT,            -- fenómenos: SN, -SN, BLSN, RA, SHSN...
    is_snow        INTEGER,         -- 1 si hay nieve en el reporte
    is_rain        INTEGER,
    cloud_cover    TEXT,
    clouds_json    TEXT,
    pp_remark      TEXT,            -- código PPxxx del RMK, sin interpretar
    raw            TEXT,
    downloaded_at  TEXT,
    PRIMARY KEY (station, report_time)
);
"""


def fetch_metar(ids: str, hours: int) -> list[dict]:
    url = f"{API_URL}?ids={ids}&format=json&hours={hours}"
    req = urllib.request.Request(url, headers={"User-Agent": "base-nieve/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body) if body.strip() else []


def relative_humidity(t, td):
    """Magnus-Tetens."""
    if t is None or td is None:
        return None
    a, b = 17.625, 243.04
    import math
    return round(100 * math.exp(a * td / (b + td)) / math.exp(a * t / (b + t)), 1)


def nieve_cayendo(wx: str) -> bool:
    """True si el reporte tiene nieve cayendo (SN, -SHSN, +SN, RASN, SG...).

    BLSN y DRSN son nieve levantada por el viento (ventisca), no nevada,
    y VCSH/VCSN son fenómenos en las cercanías, no sobre la estación.
    """
    for tok in (wx or "").split():
        t = tok.lstrip("+-")
        if t.startswith(("BL", "DR", "VC")):
            continue
        if "SN" in t or "SG" in t:
            return True
    return False


def parse(rec: dict) -> dict:
    raw = rec.get("rawOb", "")
    wx = rec.get("wxString") or ""
    pp = re.search(r"\bPP(\d{3}|///)\b", raw)
    wdir = rec.get("wdir")
    to_ms = lambda v: round(v * KT_TO_MS, 1) if isinstance(v, (int, float)) else None
    return {
        "station": rec["icaoId"],
        "report_time": rec["reportTime"],
        "temp_c": rec.get("temp"),
        "dewp_c": rec.get("dewp"),
        "rh_pct": relative_humidity(rec.get("temp"), rec.get("dewp")),
        "wind_dir_deg": wdir if isinstance(wdir, int) else None,
        "wind_ms": to_ms(rec.get("wspd")),
        "gust_ms": to_ms(rec.get("wgst")),
        "visib": str(rec.get("visib")) if rec.get("visib") is not None else None,
        "pressure_hpa": rec.get("altim"),
        "weather": wx or None,
        "is_snow": int(nieve_cayendo(wx)),
        "is_rain": int("RA" in wx or "DZ" in wx),
        "cloud_cover": rec.get("cover"),
        "clouds_json": json.dumps(rec.get("clouds") or []),
        "pp_remark": pp.group(1) if pp else None,
        "raw": raw,
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def save(rows: list[dict], db_path: str) -> int:
    con = sqlite3.connect(db_path)
    con.execute(SCHEMA)
    cols = list(rows[0].keys()) if rows else []
    before = con.total_changes
    if rows:
        con.executemany(
            f"INSERT OR IGNORE INTO metar ({','.join(cols)}) "
            f"VALUES ({','.join(':' + c for c in cols)})",
            rows,
        )
    con.commit()
    inserted = con.total_changes - before
    con.close()
    return inserted


def exportar_web(db: str = DB_PATH, out: str = WEB_JSON, station: str = "SAWH") -> int:
    """Exporta todos los METAR de la base a un JSON agrupado por día local,
    listo para subir en la pestaña "Datos" del Parte Nivológico."""
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    filas = con.execute(
        "SELECT report_time, temp_c, dewp_c, rh_pct, wind_dir_deg, wind_ms, gust_ms,"
        " pressure_hpa, weather, is_rain, pp_remark, raw"
        " FROM metar WHERE station = ? ORDER BY report_time", (station,)
    ).fetchall()
    con.close()

    dias = {}
    for f in filas:
        utc = datetime.fromisoformat(f["report_time"].replace("Z", "+00:00").replace(" ", "T"))
        if utc.tzinfo is None:
            utc = utc.replace(tzinfo=timezone.utc)
        fecha = utc.astimezone(TZ_LOCAL).date().isoformat()
        dias.setdefault(fecha, []).append({
            "t": utc.isoformat(timespec="minutes").replace("+00:00", "Z"),
            "temp": f["temp_c"], "dewp": f["dewp_c"], "rh": f["rh_pct"],
            "dir": f["wind_dir_deg"], "wind": f["wind_ms"], "gust": f["gust_ms"],
            "pres": f["pressure_hpa"], "wx": f["weather"],
            "snow": int(nieve_cayendo(f["weather"] or "")),  # recalculado: no cuenta BLSN
            "rain": f["is_rain"], "pp": f["pp_remark"], "raw": f["raw"],
        })

    salida = {
        "version": 2,
        "tipo": "metar",
        "estacion": station,
        "generado": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "dias": [{"fecha": k, "reportes": v} for k, v in sorted(dias.items())],
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(salida, fh, ensure_ascii=False)
    print(f"{len(filas)} reportes de {len(dias)} días exportados a {out}")
    return len(filas)


def run(ids: str = "SAWH", hours: int = 48, db: str = DB_PATH, exportar: bool = True) -> int:
    """Descarga, guarda y exporta. Desde Jupyter: run() o run("SAWH,SAWE", 72)."""
    rows = [parse(r) for r in fetch_metar(ids, hours)]
    n = save(rows, db)
    print(f"{len(rows)} reportes descargados, {n} nuevos guardados en {db}")
    if exportar:
        exportar_web(db)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", default="SAWH", help="Códigos OACI separados por coma")
    ap.add_argument("--hours", type=int, default=48)
    ap.add_argument("--db", default=DB_PATH)
    args, _ = ap.parse_known_args()  # ignora los argumentos que agrega Jupyter
    run(args.ids, args.hours, args.db)


if __name__ == "__main__":
    import sys
    if "ipykernel" in sys.modules:
        # En Jupyter no se usa argparse: llamá a run() en una celda.
        print('Script cargado. Ejecutá run() o run("SAWH,SAWE", 72).')
    else:
        main()