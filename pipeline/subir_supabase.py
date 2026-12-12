#!/usr/bin/env python3
"""
Sube las observaciones de amedas_web.json (o metar_web.json) a Supabase, en la
colección `metar` que lee la página. Suma los reportes nuevos sin duplicar,
igual que el botón "Importar" de la pestaña Datos.

Necesita pipeline/.env (no va al repositorio) con:
    SUPABASE_URL=https://xxxx.supabase.co
    SUPABASE_SERVICE_KEY=sb_secret_...   (Project Settings → API Keys → Secret keys)

Uso:  python3 subir_supabase.py                    (sube amedas_web.json)
      python3 subir_supabase.py metar_web.json
kutchan_amedas.py lo llama solo al final de cada corrida si existe el .env.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
CAMPOS = ["t", "temp", "dewp", "rh", "dir", "wind", "gust", "pres", "wx", "snow", "rain", "pp", "hs", "raw"]


def config():
    env = CARPETA / ".env"
    if env.exists():
        for linea in env.read_text(encoding="utf-8").splitlines():
            if "=" in linea and not linea.lstrip().startswith("#"):
                k, v = linea.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_KEY")
    return (url.rstrip("/"), key) if url and key else (None, None)


def configurado():
    return config()[0] is not None


def _pedido(metodo, ruta, cuerpo=None, extra=None):
    url, key = config()
    headers = {"apikey": key, "Content-Type": "application/json"}
    if key.startswith("eyJ"):              # clave vieja (service_role, JWT); la nueva sb_secret_ va solo en apikey
        headers["Authorization"] = f"Bearer {key}"
    headers.update(extra or {})
    datos = json.dumps(cuerpo, ensure_ascii=False).encode() if cuerpo is not None else None
    req = urllib.request.Request(f"{url}/rest/v1/{ruta}", data=datos, headers=headers, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            texto = r.read().decode()
            return json.loads(texto) if texto.strip() else None
    except urllib.error.HTTPError as e:
        raise SystemExit(f"ERROR Supabase {e.code}: {e.read().decode()[:300]}")


def subir(archivo=CARPETA / "amedas_web.json"):
    if not configurado():
        print("  Supabase: falta pipeline/.env; no se sube nada")
        return 0
    j = json.loads(Path(archivo).read_text(encoding="utf-8"))
    estacion = j.get("estacion") or "KUTCHAN"
    generado = j.get("generado")
    pref = estacion.lower() + "_"

    # lo que ya está en la base, para sumar sin duplicar
    q = urllib.parse.urlencode({"select": "id,data", "coleccion": "eq.metar", "id": f"like.{pref}*"})
    previos = {f["id"]: f["data"] for f in (_pedido("GET", f"docs?{q}") or [])}

    filas, nuevos = [], 0
    for d in j.get("dias", []):
        fecha, id_ = d.get("fecha"), pref + str(d.get("fecha"))
        prev = previos.get(id_, {}).get("reportes", [])
        por_t = {r["t"]: r for r in prev if r.get("t")}
        antes = len(por_t)
        for r in d.get("reportes", []):
            if r and r.get("t"):
                por_t[r["t"]] = {k: r.get(k) for k in CAMPOS}
        reps = sorted(por_t.values(), key=lambda r: r["t"])
        if id_ in previos and reps == prev:
            continue
        filas.append({"coleccion": "metar", "id": id_,
                      "data": {"estacion": estacion, "fecha": fecha, "reportes": reps, "actualizado": generado}})
        nuevos += len(reps) - antes

    for i in range(0, len(filas), 50):
        _pedido("POST", "docs?on_conflict=coleccion,id", filas[i:i + 50],
                {"Prefer": "resolution=merge-duplicates,return=minimal"})
    print(f"  Supabase: {nuevos} reportes nuevos en {len(filas)} días")
    return len(filas)


if __name__ == "__main__":
    subir(Path(sys.argv[1]) if len(sys.argv) > 1 else CARPETA / "amedas_web.json")
