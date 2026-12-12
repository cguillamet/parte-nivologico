# Cómo trabajamos

Somos dos personas, cada una con su cuenta de GitHub y de Claude. Para no
pisarnos:

1. **Antes de empezar,** traé lo último: `git pull`.
2. **Cada cambio en su rama,** con un nombre que diga qué es:
   `git switch -c perfiles-por-zona`.
3. **Commits chicos** y con mensaje claro: `Agrega desplegable de zonas`.
4. **Subí la rama y abrí un Pull Request** en GitHub. El otro lo mira y lo
   aprueba (o comenta), y recién ahí se fusiona con `main`.
5. `main` siempre tiene que funcionar: es lo que se publica.

## Trabajando con Claude

Cada uno conecta su GitHub a su cuenta de Claude y le pide los cambios sobre
este repo. Claude no comparte chats ni memoria entre cuentas, así que lo
importante (decisiones, pendientes, formato de datos) se anota acá, en
`README.md` o en `docs/`, para que el otro lo vea.

## Convenciones

- Código, comentarios y textos de la página en castellano.
- Horas guardadas en UTC; la página las muestra en hora local.
- Si cambia el formato de un JSON, actualizar `docs/formatos.md` y la página
  en el mismo Pull Request.
- Nada de claves ni contraseñas en el repositorio.
