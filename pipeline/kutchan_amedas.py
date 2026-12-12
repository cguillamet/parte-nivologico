#!/usr/bin/env python3
"""
Baja las observaciones de la estación AMeDAS de Kutchan (倶知安, n.º 16217) del
servicio meteorológico de Japón (JMA), las guarda en nieve.db y genera
amedas_web.json para subir a la página del parte.

- Fuente: https://www.jma.go.jp/bosai/amedas/data/point/16217/AAAAMMDD_HH.json
  (bloques de 3 h con valores cada 10 min). El JMA solo publica unos 9 días,
  así que hay que correrlo al menos una vez por día para no perder datos.
- Se guarda un registro por hora (el valor de cada hora en punto).
- Campos que usa la página: temp, rh, dewp, dir, wind, gust, pres,
  pp (precipitación de la hora, mm), hs (altura de nieve, cm) y wx.
  wx es un código tipo METAR armado a partir de la precipitación y la
  temperatura (la AMeDAS no informa el tipo de precipitación), para que la
  página pueda contar las horas con nieve.

Uso:  python3 kutchan_amedas.py          (últimos 9 días)
      python3 kutchan_amedas.py --dias 3
En Jupyter: from kutchan_amedas import run; run()
"""
import argparse
import json
import math
import sqlite3
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ESTACION = "16217"          # Kutchan
ESTACION_ID = "KUTCHAN"     # tiene que coincidir con ESTACION.id de la página
JST = timezone(timedelta(hours=9))
URL = "https://www.jma.go.jp/bosai/amedas/data/point/{st}/{ymd}_{hh:02d}.json"

CARPETA = Path(__file__).resolve().parent
DB = CARPETA / "nieve.db"
SALIDA = CARPETA / "amedas_web.json"


# ------------------------------------------------------------------ descarga
INTENTOS = 4                 # pedidos por bloque antes de darlo por perdido
ESPERAS = (5, 20, 60)        # segundos entre intentos


def _get(url):
    """Baja un bloque; reintenta si se corta, tarda demasiado o el JMA da error 5xx/429.
    Un 404 (bloque no publicado) se devuelve enseguida, sin reintentar."""
    req = urllib.request.Request(url, headers={"User-Agent": "proyecto-avalanchas (uso personal)"})
    for i in range(INTENTOS):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            error = e
        except (urllib.error.URLError, OSError, ValueError) as e:   # timeout, conexión cortada, JSON trunco
            error = e
        if i < INTENTOS - 1:
            espera = ESPERAS[min(i, len(ESPERAS) - 1)]
            print(f"  intento {i + 1}/{INTENTOS} falló ({error}); reintento en {espera} s")
            time.sleep(espera)
    raise error


def bajar(dias=9):
    """Devuelve {"AAAAMMDDHHMMSS": {...}} con todas las mediciones de los últimos `dias`."""
    ahora = datetime.now(JST)
    bloque = ahora.replace(minute=0, second=0, microsecond=0, hour=ahora.hour // 3 * 3)
    desde = bloque - timedelta(days=dias)
    datos, faltan, fallidos = {}, 0, []
    b = desde
    while b <= bloque:
        url = URL.format(st=ESTACION, ymd=b.strftime("%Y%m%d"), hh=b.hour)
        try:
            datos.update(_get(url))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                faltan += 1      # bloque todavía no publicado o ya borrado
            else:
                fallidos.append(b.strftime("%d/%m %H h"))
        except Exception:
            fallidos.append(b.strftime("%d/%m %H h"))   # se agotaron los intentos: seguimos con el resto
        time.sleep(0.3)          # sin apuro: no cargar el servidor del JMA
        b += timedelta(hours=3)
    if faltan:
        print(f"  {faltan} bloques de 3 h no estaban disponibles (normal en los extremos)")
    if fallidos:
        print(f"  AVISO: no se pudieron bajar {len(fallidos)} bloques ({', '.join(fallidos)}); "
              f"se recuperan en la próxima corrida si el JMA todavía los publica")
    if not datos:
        raise SystemExit("ERROR: no se pudo bajar ningún bloque del JMA; no se actualiza amedas_web.json")
    return datos


# ------------------------------------------------------------------ conversión
def _v(d, k):
    """Valor de un elemento AMeDAS ([valor, calidad]); None si falta o es dudoso."""
    x = d.get(k)
    if not isinstance(x, list) or not x or x[0] is None:
        return None
    q = x[1] if len(x) > 1 else 0
    return x[0] if q in (0, 1, None) else None   # 0 normal, 1 casi normal


def _rocio(t, rh):
    if t is None or not rh:
        return None
    a, b = 17.625, 243.04
    g = math.log(rh / 100) + a * t / (b + t)
    return round(b * g / (a - g), 1)


def _wx(pp, temp, nieve1h):
    """Código de tiempo presente estilo METAR a partir de la precipitación y la temperatura."""
    if pp and pp > 0:
        s = "-" if pp < 1 else "+" if pp >= 3 else ""
        if temp is None or temp <= 1 or (nieve1h or 0) > 0:
            return s + "SN"
        return "-RASN" if temp <= 3 else s + "RA"
    if (nieve1h or 0) > 0:
        return "-SN"
    return None


def registro(clave, d):
    utc = datetime.strptime(clave, "%Y%m%d%H%M%S").replace(tzinfo=JST).astimezone(timezone.utc)
    temp, rh = _v(d, "temp"), _v(d, "humidity")
    pp, hs, n1h = _v(d, "precipitation1h"), _v(d, "snow"), _v(d, "snow1h")
    cod = _v(d, "windDirection")                       # 0 calma, 1 NNE … 16 N
    pres = _v(d, "normalPressure") or _v(d, "pressure")
    wx = _wx(pp, temp, n1h)
    return {
        "t": utc.strftime("%Y-%m-%dT%H:%MZ"),
        "fecha": clave[:4] + "-" + clave[4:6] + "-" + clave[6:8],   # día local de Japón
        "temp": temp, "rh": rh, "dewp": _rocio(temp, rh),
        "dir": (cod * 22.5) % 360 if cod else None,
        "wind": _v(d, "wind"), "gust": _v(d, "gust"),
        "pres": pres, "pp": pp, "hs": hs, "nieve1h": n1h,
        "wx": wx, "snow": 1 if wx and "SN" in wx else 0, "rain": 1 if wx and "RA" in wx else 0,
        "raw": f"AMeDAS {ESTACION} {clave[6:8]}/{clave[4:6]} {clave[8:10]}:{clave[10:12]} JST · "
               f"T {temp} °C · HR {rh} % · pp {pp} mm/h · HS {hs} cm · viento {_v(d, 'wind')} m/s",
    }


# ------------------------------------------------------------------ base y JSON
COLS = ["t", "fecha", "temp", "rh", "dewp", "dir", "wind", "gust", "pres", "pp", "hs", "nieve1h",
        "wx", "snow", "rain", "raw"]


def guardar(regs):
    con = sqlite3.connect(DB)
    con.execute(f"""CREATE TABLE IF NOT EXISTS amedas (
        estacion TEXT NOT NULL, {', '.join(c + ' ' + ('TEXT' if c in ('t', 'fecha', 'wx', 'raw') else 'REAL') for c in COLS)},
        PRIMARY KEY (estacion, t))""")
    con.executemany(
        f"INSERT OR REPLACE INTO amedas (estacion, {', '.join(COLS)}) VALUES (?, {', '.join('?' * len(COLS))})",
        [[ESTACION_ID] + [r[c] for c in COLS] for r in regs])
    con.commit()
    filas = con.execute(f"SELECT {', '.join(COLS)} FROM amedas WHERE estacion=? ORDER BY t", (ESTACION_ID,)).fetchall()
    con.close()
    return [dict(zip(COLS, f)) for f in filas]


def exportar(filas):
    dias = {}
    for r in filas:
        rep = {k: r[k] for k in COLS if k not in ("fecha",)}
        dias.setdefault(r["fecha"], []).append(rep)
    out = {"estacion": ESTACION_ID, "generado": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "dias": [{"fecha": f, "reportes": rs} for f, rs in sorted(dias.items())]}
    SALIDA.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def run(dias=9):
    print(f"Bajando AMeDAS {ESTACION} (Kutchan), últimos {dias} días…")
    crudo = bajar(dias)
    regs = [registro(k, d) for k, d in sorted(crudo.items()) if k[10:12] == "00"]   # una por hora
    filas = guardar(regs)
    out = exportar(filas)
    ult = filas[-1] if filas else None
    print(f"  {len(regs)} horas bajadas · {len(filas)} en nieve.db · {len(out['dias'])} días en {SALIDA.name}")
    if ult:
        print(f"  último: {ult['raw']}")
    try:                                   # si hay pipeline/.env, sube a Supabase
        import subir_supabase
        subir_supabase.subir(SALIDA)
    except SystemExit as e:
        print(f"  AVISO: no se pudo subir a Supabase ({e})")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dias", type=int, default=9)
    run(ap.parse_args().dias)