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
├── pipeline/                      descarga de datos → nieve.db → Supabase
│   ├── kutchan_amedas.py          AMeDAS Kutchan (JMA) → amedas_web.json
│   ├── metar_sawh.py              METAR SAWH (aviationweather.gov) → metar_web.json
│   ├── subir_supabase.py          sube esos JSON a Supabase sin duplicar
│   ├── .env.example               modelo del .env con la clave (el .env no se sube)
│   ├── instalar_corrida_kutchan.sh  programa la corrida 7:20 y 19:20 (macOS)
│   └── instalar_corrida_metar.sh    programa la corrida 7:15 y 19:15 (macOS)
├── web/                           lo que publica GitHub Pages
│   ├── index.html                 la página del parte (Resumen, Pronóstico, Perfiles, Tests, Datos)
│   ├── config.js                  URL y clave pública de Supabase
│   └── supabase-backend.js        lectura/escritura en Supabase y login por mail
├── supabase/
│   ├── schema.sql                 tablas, permisos y bucket de fotos
│   └── migracion_desde_claude.sql tests y resumen que estaban en la página de Claude
├── .github/workflows/pages.yml    publica web/ en cada cambio de main
├── notebooks/
│   └── exploracion_metar.ipynb    exploración y gráficos de los METAR
└── docs/
    ├── formatos.md                formato de los JSON que lee la página
    └── puesta-en-marcha.md        pasos para Supabase y GitHub Pages (una vez)
```

## Cómo funciona

1. Los scripts de `pipeline/` bajan las observaciones, las guardan en
   `nieve.db` (SQLite) sin duplicar, exportan un JSON y lo suben a Supabase.
2. El JMA y aviationweather.gov guardan solo unos días, así que los scripts
   corren dos veces por día para no perder datos.
3. La página (`web/`) se publica en GitHub Pages y lee todo de Supabase:
   cualquiera la ve sin cuenta.
4. Las personas autorizadas entran con su mail (sin contraseña) y cargan
   tests, perfiles y fotos, y editan el resumen. Todo queda en Supabase,
   **no en este repositorio**.
5. Cada cambio que se fusiona en `main` se publica solo.

La primera vez hay que seguir [docs/puesta-en-marcha.md](docs/puesta-en-marcha.md).
La misma `index.html` sigue funcionando como página de Claude: si la abre
Claude usa su base; fuera de Claude usa Supabase.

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

`nieve.db`, los JSON generados (`*_web.json`), los logs y `pipeline/.env`
(con la clave secreta de Supabase) quedan solo en la máquina de cada uno (ver `.gitignore`): son datos que cambian todo el tiempo y
cada uno los regenera corriendo los scripts.

## Fuentes de datos

- JMA, AMeDAS: https://www.jma.go.jp/bosai/amedas/
- METAR: https://aviationweather.gov/
- Pronóstico: Windy (misma fuente para Kutchan y Ushuaia)

## Cómo colaborar

Ver [CONTRIBUTING.md](CONTRIBUTING.md).
