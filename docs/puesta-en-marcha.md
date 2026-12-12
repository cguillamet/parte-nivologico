# Puesta en marcha: GitHub Pages + Supabase

Se hace una sola vez. Tarda unos 20 minutos.

## 1. Supabase

1. Creá una cuenta en https://supabase.com y un proyecto nuevo (plan gratis).
   Elegí la región más cercana. La contraseña de la base guardala, pero no la
   vamos a usar.
2. En **SQL Editor**, pegá todo `supabase/schema.sql` y tocá *Run*.
3. Después pegá `supabase/migracion_desde_claude.sql` y *Run*. Así se pasan
   los 3 tests y el resumen que ya estaban cargados en la página de Claude.
4. En **Authentication → URL Configuration**, poné en *Site URL* la dirección
   de la página de GitHub Pages (paso 2), por ejemplo
   `https://tu-usuario.github.io/parte-nivologico/`. Sin esto, el link de
   login del mail no vuelve a la página.
5. Copiá estos tres datos (Supabase cambió esta pantalla en 2025):
   - **Project URL** (`https://xxxx.supabase.co`): en **Project Settings →
     Data API**, o con el botón **Connect** de arriba en el proyecto.
   - **Publishable key** (empieza con `sb_publishable_`): en **Project
     Settings → API Keys**. Va en `web/config.js`; es pública.
   - **Secret key** (empieza con `sb_secret_`): en la misma página, sección
     *Secret keys* (hay que tocar el ojo para verla). Va **solo** en
     `pipeline/.env` de la máquina que corre los scripts (copiá
     `pipeline/.env.example`). Nunca al repositorio ni a un chat.

   Si tu proyecto muestra la pestaña *Legacy API keys*, también sirven la
   `anon` (en lugar de la publishable) y la `service_role` (en lugar de la secret).

## 2. GitHub Pages

1. Subí el repositorio a GitHub.
2. En el repo: **Settings → Pages → Source: GitHub Actions**.
3. Con el próximo cambio en `main` (por ejemplo, completar `web/config.js`) se
   publica sola en `https://tu-usuario.github.io/parte-nivologico/`.
   El avance se ve en la pestaña **Actions**.

## 3. Sumar personas autorizadas

1. La persona entra a la página, toca **Entrar** y pone su mail. Le llega un
   link; al abrirlo queda con su cuenta creada, pero todavía en solo lectura.
2. En Supabase, **SQL Editor**:

   ```sql
   insert into miembros (user_id, nombre, rol)
   select id, 'Esteban', 'editor' from auth.users where email = 'mail@ejemplo.com';
   ```

   `colaborador` carga tests y edita el resumen; `editor` además importa datos
   y borra lo de cualquiera.
3. Recarga la página y ya puede cargar.

## 4. Datos de la estación

Con `pipeline/.env` completo, `kutchan_amedas.py` sube los datos a Supabase al
final de cada corrida (las dos automáticas de cada día incluidas). Para cargar
todo el histórico que ya está en `nieve.db` la primera vez:

```bash
cd pipeline
python3 kutchan_amedas.py --dias 9      # regenera amedas_web.json y lo sube
```

## La página de Claude

Sigue funcionando igual mientras prueban la nueva. Lo que se cargue ahí
después de la migración no pasa solo a Supabase: conviene dejar de usarla una
vez que la de GitHub Pages ande bien.
