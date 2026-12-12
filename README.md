# Parte Nivológico

Reporte del estado de la nieve para esquí de travesía: datos meteorológicos de
una estación cercana, tests de campo y perfiles nivosos cargados por personas
autorizadas, y un resumen con los problemas que podría traer el pronóstico.

- **Piloto actual:** Kutchan / Niseko (Japón), con la estación AMeDAS 16217 del
  servicio meteorológico de Japón (JMA).
- **Destino:** Ushuaia, con los METAR del aeropuerto (SAWH).

## Estructura

```
parte-nivologico/
├── pipeline/                      descarga de datos → nieve.db → JSON para la página
│   ├── kutchan_amedas.py          AMeDAS Kutchan (JMA) → amedas_web.json
│   ├── metar_sawh.py              METAR SAWH (aviationweather.gov) → metar_web.json
│   ├── instalar_corrida_kutchan.sh  programa la corrida 7:20 y 19:20 (macOS)
│   └── instalar_corrida_metar.sh    programa la corrida 7:15 y 19:15 (macOS)
├── web/
│   └── index.html                 la página del parte (Resumen, Pronóstico, Tests, Perfiles)
├── notebooks/
│   └── exploracion_metar.ipynb    exploración y gráficos de los METAR
└── docs/
    └── formatos.md                formato de los JSON que lee la página
```

## Cómo funciona

1. Los scripts de `pipeline/` bajan las observaciones, las guardan en
   `nieve.db` (SQLite) sin duplicar y exportan un JSON por día.
2. El JMA y aviationweather.gov guardan solo unos días, así que los scripts
   corren dos veces por día para no perder datos.
3. El JSON se sube a la página (`web/index.html`), que dibuja las series de
   temperatura, viento, nevadas y altura de nieve.
4. Los tests de campo, los perfiles y los textos del resumen los cargan en la
   página las personas autorizadas. Se guardan en la base de datos de la página
   publicada en Claude, **no en este repositorio**.

## Primeros pasos

Los scripts usan solo la biblioteca estándar de Python 3 (sin instalar nada):

```bash
cd pipeline
python3 kutchan_amedas.py --dias 9     # Kutchan, últimos 9 días
python3 metar_sawh.py --hours 72       # Ushuaia, últimas 72 h
```

Para que corran solos en una Mac (una sola vez):

```bash
bash pipeline/instalar_corrida_kutchan.sh
```

El notebook necesita `pandas`, `matplotlib` y `seaborn`. Ojo: su primera celda
borra `nieve.db` para empezar de cero.

## Qué no va al repositorio

`nieve.db`, los JSON generados (`*_web.json`) y los logs quedan solo en la
máquina de cada uno (ver `.gitignore`): son datos que cambian todo el tiempo y
cada uno los regenera corriendo los scripts.

## Fuentes de datos

- JMA, AMeDAS: https://www.jma.go.jp/bosai/amedas/
- METAR: https://aviationweather.gov/
- Pronóstico: Windy (misma fuente para Kutchan y Ushuaia)

## Cómo colaborar

Ver [CONTRIBUTING.md](CONTRIBUTING.md).
