// Ricaci petition counter. Serves /api/count; everything else goes to the static site.
// Stores only day + petition type + province (il) + a number. No personal data, no IPs.
const TYPES = new Set(["bina", "kaldirim", "rampa", "otobus", "diger", "takip"]);
const json = (body, status = 200, extra = {}) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json; charset=utf-8", ...extra } });

let ready;
const init = db => (ready ??= db.exec(
  "CREATE TABLE IF NOT EXISTS counts (day TEXT NOT NULL, type TEXT NOT NULL, il TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, type, il))"
).catch(e => { ready = null; throw e; }));

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname !== "/api/count") return env.ASSETS.fetch(req);
    if (!env.DB) return json({ error: "no db" }, 503);
    await init(env.DB);

    if (req.method === "GET") {
      const row = await env.DB.prepare("SELECT COALESCE(SUM(n), 0) AS total FROM counts").first();
      return json({ total: row.total }, 200, { "cache-control": "public, max-age=60" });
    }
    if (req.method === "POST") {
      let b = {};
      try { b = await req.json(); } catch {}
      const type = TYPES.has(b.type) ? b.type : "diger";
      const il = typeof b.il === "string" ? b.il.trim().slice(0, 24) : "";
      const day = new Date().toISOString().slice(0, 10);
      await env.DB.prepare(
        "INSERT INTO counts (day, type, il, n) VALUES (?1, ?2, ?3, 1) ON CONFLICT (day, type, il) DO UPDATE SET n = n + 1"
      ).bind(day, type, il).run();
      return json({ ok: true });
    }
    return json({ error: "method" }, 405);
  },
};
