// Eggsecutioner cloud sync — save sync, endless leaderboard, analytics beacon.
// Plain fetch against Supabase REST + the submit-score edge function.
// No service keys here — only the publishable anon key, which is safe to ship.
(function () {
  const SUPABASE_URL = 'https://uhgrjncbfxyfshtvlhlr.supabase.co';
  const ANON_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InVoZ3JqbmNiZnh5ZnNodHZsaGxyIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc4Nzk5MTEsImV4cCI6MjExMzQ1NTkxMX0.aTpIN-npNo8r1VhxDtUpj9LgmCMcYDEH8qdxAmJ0jZg';
  const TURNSTILE_SITEKEY = '0x4AAAAAAG7EmCcFr30hc3jV';

  const configured = !SUPABASE_URL.startsWith('__');

  // ---------- identity ----------
  function uuid() {
    if (crypto.randomUUID) return crypto.randomUUID();
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
      const r = (Math.random() * 16) | 0;
      return (c === 'x' ? r : (r & 0x3) | 0x8).toString(16);
    });
  }
  let clientId = localStorage.getItem('eggsecutioner-client-id');
  if (!clientId) {
    clientId = uuid();
    localStorage.setItem('eggsecutioner-client-id', clientId);
  }
  const sessionId = uuid();

  function playerName() { return localStorage.getItem('eggsecutioner-player-name') || ''; }

  const headers = {
    apikey: ANON_KEY,
    Authorization: 'Bearer ' + ANON_KEY,
    'Content-Type': 'application/json'
  };

  function post(table, body, extra) {
    if (!configured) return Promise.resolve(null);
    return fetch(`${SUPABASE_URL}/rest/v1/${table}`, {
      method: 'POST',
      headers: Object.assign({}, headers, { Prefer: 'return=minimal' }, extra || {}),
      body: JSON.stringify(body)
    }).catch(() => null);
  }

  // ---------- save sync ----------
  let syncTimer = null;
  let pendingSave = null;

  function pushSave(save) {
    if (!configured) return;
    pendingSave = {
      client_id: clientId,
      corn: save.corn | 0,
      unlocked_level: save.unlockedLevel | 0,
      stars: save.stars || {},
      weapons: save.weapons || ['egg'],
      equipped: save.equipped || 'egg',
      endless_best: save.endlessBest || 0,
      corn_collected: save.cornCollected || {},
      intro_seen: !!save.introSeen,
      updated_at: new Date().toISOString()
    };
    if (syncTimer) clearTimeout(syncTimer);
    syncTimer = setTimeout(() => {
      if (!pendingSave) return;
      fetch(`${SUPABASE_URL}/rest/v1/saves?on_conflict=client_id`, {
        method: 'POST',
        headers: Object.assign({}, headers, { Prefer: 'resolution=merge-duplicates,return=minimal' }),
        body: JSON.stringify(pendingSave)
      }).catch(() => {});
    }, 1500); // debounce: bursts of corn pickups become one write
  }

  // Returns a promise of the cloud save (or null). Caller merges.
  function pullSave() {
    if (!configured) return Promise.resolve(null);
    return fetch(`${SUPABASE_URL}/rest/v1/saves?client_id=eq.${clientId}&select=*`, { headers })
      .then((r) => (r.ok ? r.json() : null))
      .then((rows) => (rows && rows.length ? rows[0] : null))
      .catch(() => null);
  }

  // ---------- leaderboard ----------
  function fetchLeaderboard(limit, seed) {
    if (!configured) return Promise.resolve([]);
    // seed filter: daily board shows only today's seed, open board only seedless runs.
    // the column is nullable; missing column (pre-migration) degrades to unfiltered.
    let q = `${SUPABASE_URL}/rest/v1/scores?select=name,wave,kills,created_at&order=wave.desc,kills.desc,created_at.asc&limit=${limit || 10}`;
    if (seed) q += `&seed=eq.${encodeURIComponent(seed)}`;
    else q += '&seed=is.null';
    return fetch(q, { headers })
      .then((r) => (r.ok ? r.json() : []))
      .catch(() => []);
  }

  // Turnstile: invisible widget, token refreshed on demand since tokens expire (~300s).
  let turnstileWidgetId = null;
  function ensureTurnstile() {
    if (!configured || !TURNSTILE_SITEKEY || TURNSTILE_SITEKEY.startsWith('__')) return;
    if (window.turnstile && turnstileWidgetId === null && document.body) {
      const holder = document.createElement('div');
      holder.style.cssText = 'position:fixed;bottom:-200px;left:-200px;width:1px;height:1px;opacity:0.01;pointer-events:none;overflow:hidden';
      document.body.appendChild(holder);
      turnstileWidgetId = window.turnstile.render(holder, { sitekey: TURNSTILE_SITEKEY, execution: 'execute' });
    }
  }
  // api.js loads async — retry until it lands
  let turnstileTries = 0;
  (function tryInit() {
    ensureTurnstile();
    if (turnstileWidgetId === null && turnstileTries++ < 20) setTimeout(tryInit, 500);
  })();

  // Fresh token: reset + execute, then wait for the challenge to complete.
  function turnstileToken() {
    if (turnstileWidgetId === null || !window.turnstile) return Promise.resolve('');
    try {
      window.turnstile.reset(turnstileWidgetId);
      window.turnstile.execute(turnstileWidgetId);
    } catch (e) { /* already executing */ }
    return new Promise((resolve) => {
      let waited = 0;
      const poll = setInterval(() => {
        waited += 200;
        let tok = '';
        try { tok = window.turnstile.getResponse(turnstileWidgetId) || ''; } catch (e) {}
        if (tok || waited >= 6000) {
          clearInterval(poll);
          resolve(tok);
        }
      }, 200);
    });
  }

  async function submitScore(result) {
    if (!configured) return { ok: false, reason: 'offline' };
    const name = playerName();
    if (!name) return { ok: false, reason: 'no-name' };
    const token = await turnstileToken();
    return fetch(`${SUPABASE_URL}/functions/v1/submit-score`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', apikey: ANON_KEY, Authorization: 'Bearer ' + ANON_KEY },
      body: JSON.stringify({
        client_id: clientId,
        session_id: sessionId,
        name,
        wave: result.wave,
        kills: result.kills,
        duration_ms: result.durationMs,
        seed: result.seed || null,
        turnstile_token: token
      })
    })
      .then((r) => r.json().then((j) => ({ ok: r.ok && j.ok, status: r.status, error: j.error, improved: j.improved })))
      .catch(() => ({ ok: false, reason: 'network' }));
  }

  // ---------- analytics beacon ----------
  function track(event, level, data) {
    if (!configured) return;
    post('game_events', {
      client_id: clientId,
      event,
      level: (level === undefined || level === null) ? null : level,
      data: Object.assign({ session: sessionId, v: document.querySelector('meta[name="game-version"]')?.content || '' }, data || {})
    });
  }

  window.__eggCloud = {
    configured,
    clientId,
    playerName,
    setPlayerName(n) { localStorage.setItem('eggsecutioner-player-name', n); },
    pushSave,
    pullSave,
    fetchLeaderboard,
    submitScore,
    track
  };
})();
