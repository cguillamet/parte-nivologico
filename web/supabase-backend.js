/* =====================================================================
   Conexión de la página con Supabase.

   Ofrece la misma interfaz que la página usaba dentro de Claude
   (db.collection / db.doc, user, assets), así el resto del código no
   cambia. Todo se guarda en la tabla `docs` (ver supabase/schema.sql)
   y las fotos en el bucket `fotos`.
   ===================================================================== */
(function () {
  "use strict";
  const cfg = window.PARTE_CONFIG || {};
  if (!cfg.supabaseUrl || !cfg.supabaseAnonKey || !window.supabase) return;

  const sb = window.supabase.createClient(cfg.supabaseUrl, cfg.supabaseAnonKey);
  const nombresViejos = {};   // autores de datos migrados desde Claude

  function idNuevo() {
    const a = "abcdefghijklmnopqrstuvwxyz0123456789";
    const r = crypto.getRandomValues(new Uint8Array(20));
    return Array.from(r, x => a[x % a.length]).join("");
  }
  function error(e) {
    // la página entiende "invalid_argument" como "no tenés permiso"
    const permiso = e && (e.code === "42501" || /row-level security|permission/i.test(e.message || ""));
    const err = new Error((e && e.message) || "Error de la base");
    err.code = permiso ? "invalid_argument" : (e && e.code) || "unknown";
    return err;
  }
  function snapshot(filas) {
    return { docs: filas.map(f => ({ id: f.id, data: () => f.data })) };
  }

  async function leer(coleccion) {
    const filas = [];
    for (let desde = 0; ; desde += 1000) {     // Supabase devuelve de a 1000
      const { data, error: e } = await sb.from("docs").select("id,data")
        .eq("coleccion", coleccion).order("id").range(desde, desde + 999);
      if (e) throw error(e);
      filas.push(...data);
      if (data.length < 1000) break;
    }
    filas.forEach(f => { if (f.data && f.data.autor && f.data.autor_nombre) nombresViejos[f.data.autor] = f.data.autor_nombre; });
    return filas;
  }

  function collection(coleccion) {
    return {
      onSnapshot(cb, onErr) {
        let timer = null, vivo = true;
        const recargar = () => leer(coleccion).then(f => { if (vivo) cb(snapshot(f)); }, e => onErr && onErr(e));
        recargar();
        const canal = sb.channel("docs-" + coleccion + "-" + idNuevo())
          .on("postgres_changes", { event: "*", schema: "public", table: "docs", filter: "coleccion=eq." + coleccion },
            () => { clearTimeout(timer); timer = setTimeout(recargar, 300); })
          .subscribe();
        return () => { vivo = false; sb.removeChannel(canal); };
      },
      async add(data) {
        const id = idNuevo();
        const { error: e } = await sb.from("docs").insert({ coleccion, id, data });
        if (e) throw error(e);
        return { id };
      }
    };
  }

  function doc(ruta) {
    const i = ruta.indexOf("/");
    const coleccion = ruta.slice(0, i), id = ruta.slice(i + 1);
    return {
      async set(data) {
        const { error: e } = await sb.from("docs").upsert({ coleccion, id, data }, { onConflict: "coleccion,id" });
        if (e) throw error(e);
      },
      async delete() {
        const { data, error: e } = await sb.from("docs").delete().eq("coleccion", coleccion).eq("id", id).select("id");
        if (e) throw error(e);
        if (!data.length) throw error({ code: "42501", message: "Sin permiso para borrar" });
      }
    };
  }

  async function miembro(uid) {
    if (!uid) return null;
    const { data } = await sb.from("miembros").select("nombre,rol").eq("user_id", uid).maybeSingle();
    return data;
  }

  window.parteBackend = {
    nombre: "supabase",
    async conectar() {
      const { data: { session } } = await sb.auth.getSession();
      const uid = session ? session.user.id : null;
      const yo = await miembro(uid);
      const user = {
        email: session ? session.user.email : null,
        esMiembro: !!yo,
        async id() { return uid; },
        async canEdit() { return !!yo && yo.rol === "editor"; },
        async can(permiso) { return permiso === "data.write" ? !!yo : null; },
        async profiles(ids) {
          const out = {};
          const uuids = ids.filter(x => /^[0-9a-f-]{36}$/i.test(x));
          if (uuids.length) {
            const { data } = await sb.from("miembros").select("user_id,nombre").in("user_id", uuids);
            (data || []).forEach(m => { out[m.user_id] = { name: m.nombre }; });
          }
          ids.forEach(x => { if (!out[x] && nombresViejos[x]) out[x] = { name: nombresViejos[x] }; });
          return out;
        }
      };
      const assets = {
        async upload(blob) {
          if (!uid) throw new Error("Hay que entrar para subir fotos");
          const ruta = uid + "/" + idNuevo() + ".jpg";
          const { error: e } = await sb.storage.from("fotos").upload(ruta, blob, { contentType: blob.type || "image/jpeg" });
          if (e) throw error(e);
          return { id: ruta };
        },
        async delete(ruta) { await sb.storage.from("fotos").remove([ruta]); },
        url(ruta) { return sb.storage.from("fotos").getPublicUrl(ruta).data.publicUrl; }
      };
      return { db: { collection, doc }, user, assets };
    },
    async entrar(email) {
      const destino = location.origin + location.pathname;
      const { error: e } = await sb.auth.signInWithOtp({ email, options: { emailRedirectTo: destino } });
      if (e) throw e;
    },
    async salir() { await sb.auth.signOut(); location.reload(); }
  };
})();
