-- =====================================================================
-- Parte Nivológico · base de datos en Supabase
-- Pegar entero en Supabase → SQL Editor → Run. Se puede volver a correr.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Personas autorizadas a cargar datos
--   colaborador: carga tests y edita el resumen
--   editor:      además importa datos y borra lo de cualquiera
-- Para sumar a alguien: que entre una vez a la página con su mail y
-- después correr (cambiando mail, nombre y rol):
--   insert into miembros (user_id, nombre, rol)
--   select id, 'Esteban', 'editor' from auth.users where email = 'mail@ejemplo.com';
-- ---------------------------------------------------------------------
create table if not exists miembros (
  user_id uuid primary key references auth.users on delete cascade,
  nombre  text not null,
  rol     text not null default 'colaborador' check (rol in ('colaborador', 'editor')),
  creado  timestamptz not null default now()
);

-- ---------------------------------------------------------------------
-- Documentos de la página (misma forma que en Claude):
--   tests/<id>                 tests de campo y perfiles
--   resumen/actual             textos editados del resumen
--   metar/<estacion>_<fecha>   observaciones de un día de la estación
-- ---------------------------------------------------------------------
create table if not exists docs (
  coleccion   text not null,
  id          text not null,
  data        jsonb not null,
  autor       uuid references auth.users on delete set null default auth.uid(),
  actualizado timestamptz not null default now(),
  primary key (coleccion, id)
);

create or replace function tocar_actualizado() returns trigger language plpgsql as $$
begin new.actualizado := now(); return new; end $$;
drop trigger if exists docs_actualizado on docs;
create trigger docs_actualizado before update on docs
  for each row execute function tocar_actualizado();

-- Funciones de ayuda para los permisos
create or replace function es_miembro() returns boolean
  language sql stable security definer set search_path = public as
  $$ select exists (select 1 from miembros where user_id = auth.uid()) $$;
create or replace function es_editor() returns boolean
  language sql stable security definer set search_path = public as
  $$ select exists (select 1 from miembros where user_id = auth.uid() and rol = 'editor') $$;

-- ---------------------------------------------------------------------
-- Permisos (Row Level Security)
-- ---------------------------------------------------------------------
alter table miembros enable row level security;
alter table docs     enable row level security;

-- Cualquiera ve el parte y los nombres de quienes cargan
drop policy if exists "leer docs" on docs;
create policy "leer docs" on docs for select using (true);
drop policy if exists "leer miembros" on miembros;
create policy "leer miembros" on miembros for select using (true);

-- Tests: los miembros cargan; cada uno borra o corrige lo suyo, el editor todo
drop policy if exists "cargar tests" on docs;
create policy "cargar tests" on docs for insert
  with check (coleccion = 'tests' and es_miembro() and autor = auth.uid());
drop policy if exists "corregir tests" on docs;
create policy "corregir tests" on docs for update
  using (coleccion = 'tests' and (autor = auth.uid() or es_editor()));
drop policy if exists "borrar tests" on docs;
create policy "borrar tests" on docs for delete
  using (coleccion = 'tests' and (autor = auth.uid() or es_editor()));

-- Resumen: lo editan los miembros
drop policy if exists "editar resumen" on docs;
create policy "editar resumen" on docs for all
  using (coleccion = 'resumen' and es_miembro())
  with check (coleccion = 'resumen' and es_miembro());

-- Datos de la estación: solo editores desde la página.
-- (Los scripts de pipeline/ suben con la service key, que no pasa por estos permisos.)
drop policy if exists "importar metar" on docs;
create policy "importar metar" on docs for all
  using (coleccion = 'metar' and es_editor())
  with check (coleccion = 'metar' and es_editor());

-- Cambios en vivo: la página se entera sola cuando alguien carga algo
do $$ begin
  alter publication supabase_realtime add table docs;
exception when duplicate_object then null; end $$;

-- ---------------------------------------------------------------------
-- Fotos de los tests (bucket público: las fotos se ven sin login)
-- ---------------------------------------------------------------------
insert into storage.buckets (id, name, public)
values ('fotos', 'fotos', true)
on conflict (id) do nothing;

drop policy if exists "subir fotos" on storage.objects;
create policy "subir fotos" on storage.objects for insert
  with check (bucket_id = 'fotos' and es_miembro()
              and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "borrar fotos" on storage.objects;
create policy "borrar fotos" on storage.objects for delete
  using (bucket_id = 'fotos'
         and ((storage.foldername(name))[1] = auth.uid()::text or es_editor()));

-- ---------------------------------------------------------------------
-- Vista cómoda para analizar los tests con SQL
-- ---------------------------------------------------------------------
create or replace view tests_v with (security_invoker = true) as
select d.id,
       (d.data->>'fecha')::date           as fecha,
       d.data->>'lugar'                   as zona,
       d.data->>'sitio'                   as sitio,
       d.data->>'orientacion'             as orientacion,
       (d.data->>'inclinacion')::numeric  as inclinacion,
       (d.data->>'cota')::numeric         as cota,
       (d.data->>'hs')::numeric           as hs_cm,
       jsonb_array_length(coalesce(d.data->'capas', '[]'))       as n_capas,
       jsonb_array_length(coalesce(d.data->'estabilidad', '[]')) as n_tests_estabilidad,
       coalesce(m.nombre, d.data->>'autor_nombre') as autor,
       d.data
from docs d left join miembros m on m.user_id = d.autor
where d.coleccion = 'tests';
