# Formatos de datos

Los dos scripts exportan un JSON con la misma forma general, agrupado por día
local de la estación:

```json
{
  "estacion": "KUTCHAN",
  "generado": "2026-12-12T10:20:00Z",
  "dias": [
    { "fecha": "2026-12-11", "reportes": [ { "t": "2026-12-11T00:00Z", "temp": -4.1, "...": "..." } ] }
  ]
}
```

## Campos de cada reporte

| Campo  | Qué es                                   | Unidad |
|--------|------------------------------------------|--------|
| `t`    | hora del reporte                         | UTC    |
| `temp` | temperatura                              | °C     |
| `dewp` | punto de rocío                           | °C     |
| `rh`   | humedad relativa                         | %      |
| `dir`  | dirección del viento (`null` = variable) | grados |
| `wind` | viento medio                             | m/s    |
| `gust` | ráfaga                                   | m/s    |
| `pres` | presión                                  | hPa    |
| `wx`   | tiempo presente estilo METAR (`-SN`, `RA`…) | —   |
| `snow` | 1 si está nevando (no cuenta ventisca BLSN/DRSN) | — |
| `rain` | 1 si llueve                              | —      |
| `raw`  | texto original del reporte               | —      |

### Solo en Kutchan (`amedas_web.json`)

| Campo     | Qué es                         | Unidad |
|-----------|--------------------------------|--------|
| `pp`      | precipitación de la hora       | mm     |
| `hs`      | altura de nieve                | cm     |
| `nieve1h` | nieve nueva en la hora         | cm     |

La AMeDAS no informa el tipo de precipitación: `wx` se arma a partir de la
precipitación y la temperatura.

### Solo en Ushuaia (`metar_web.json`)

Lleva además `"version": 2` y `"tipo": "metar"`. Ahí `pp` es el código `PPxxx`
del RMK del METAR, sin interpretar.
