# v1.0.0 — daily seeded endless: client + cloud

# ============ cloud.js ============
cloud = open('cloud.js', encoding='utf-8').read()

# fetchLeaderboard gains a seed filter (null-seed = open play board)
old = '''  function fetchLeaderboard(limit) {
    if (!configured) return Promise.resolve([]);
    return fetch(
      `${SUPABASE_URL}/rest/v1/scores?select=name,wave,kills,created_at&order=wave.desc,kills.desc,created_at.asc&limit=${limit || 10}`,
      { headers }
    )
      .then((r) => (r.ok ? r.json() : []))
      .catch(() => []);
  }'''
new = '''  function fetchLeaderboard(limit, seed) {
    if (!configured) return Promise.resolve([]);
    // seed filter: daily board shows only today's seed, open board only seedless runs.
    // the column is nullable; missing column (pre-migration) degrades to unfiltered.
    let q = `${SUPABASE_URL}/rest/v1/scores?select=name,wave,kills,created_at&order=wave.desc,kills.desc,created_at.asc&limit=${limit || 10}`;
    if (seed) q += `&seed=eq.${encodeURIComponent(seed)}`;
    else q += '&seed=is.null';
    return fetch(q, { headers })
      .then((r) => (r.ok ? r.json() : []))
      .catch(() => []);
  }'''
assert old in cloud, 'fetchlb'
cloud = cloud.replace(old, new, 1)

# submitScore passes the seed through
old = '''        duration_ms: result.durationMs,
        turnstile_token: token'''
new = '''        duration_ms: result.durationMs,
        seed: result.seed || null,
        turnstile_token: token'''
assert old in cloud, 'submit seed'
cloud = cloud.replace(old, new, 1)
open('cloud.js', 'w', encoding='utf-8').write(cloud)
print('cloud ok')

# ============ game.js ============
src = open('game.js', encoding='utf-8').read()

# seeded RNG helper (mulberry32) next to the endless state
old = '''  const endless = { active: false, wave: 0, breakT: 0, pending: false };'''
new = '''  const endless = { active: false, wave: 0, breakT: 0, pending: false, daily: null, rng: Math.random };
  // deterministic RNG for daily runs: same date = same waves for every player
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function todaySeed() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }
  function seedToInt(s) {
    let h = 2166136261;
    for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }'''
assert old in src, 'endless state'
src = src.replace(old, new, 1)

# startEndless accepts a daily seed
old = '''  function startEndless() {
    loadLevel(0); // the barnyard is home — defend it
    endless.active = true;'''
new = '''  function startEndless(dailySeed) {
    loadLevel(0); // the barnyard is home — defend it
    endless.active = true;
    endless.daily = dailySeed || null;
    endless.rng = dailySeed ? mulberry32(seedToInt(dailySeed)) : Math.random;'''
assert old in src, 'startendless'
src = src.replace(old, new, 1)

# spawnWave uses the seeded rng for positions + shuffles composition on daily runs
old = '''      const x = Math.max(60, Math.min(W - 100, fromLeft ? px - 900 - Math.random() * 400 : px + 900 + Math.random() * 400));'''
new = '''      const x = Math.max(60, Math.min(W - 100, fromLeft ? px - 900 - endless.rng() * 400 : px + 900 + endless.rng() * 400));'''
assert old in src, 'spawn rng'
src = src.replace(old, new, 1)

old = '''    const comp = waveComposition(endless.wave);
    const W = level.width;'''
new = '''    const comp = waveComposition(endless.wave);
    if (endless.daily) {
      // daily shuffle: same wave number plays differently each day, but every
      // player on the same date faces the identical layout
      for (let i = comp.length - 1; i > 0; i--) {
        const j = Math.floor(endless.rng() * (i + 1));
        [comp[i], comp[j]] = [comp[j], comp[i]];
      }
    }
    const W = level.width;'''
assert old in src, 'comp shuffle'
src = src.replace(old, new, 1)

# daily tile on level select, next to the open endless tile
old = '''    etile.innerHTML = `<span>∞</span><span class="stars">${best ? 'best: wave ' + best : 'survive!'}</span><span class="level-name">Coop Defense</span>`;
    etile.addEventListener('click', () => { audio.ensure(); startEndless(); });
    ui.levelGrid.appendChild(etile);'''
new = '''    etile.innerHTML = `<span>∞</span><span class="stars">${best ? 'best: wave ' + best : 'survive!'}</span><span class="level-name">Coop Defense</span>`;
    etile.addEventListener('click', () => { audio.ensure(); startEndless(); });
    ui.levelGrid.appendChild(etile);
    // daily seeded run: identical waves for every player on the same date
    const dtile = document.createElement('button');
    dtile.className = 'level-tile daily-tile';
    const today = todaySeed();
    const dailyBest = (save.dailyBest && save.dailyBest.date === today) ? save.dailyBest.wave : 0;
    dtile.innerHTML = `<span>📅</span><span class="stars">${dailyBest ? 'today: wave ' + dailyBest : 'fresh seed!'}</span><span class="level-name">Daily Defense</span>`;
    dtile.addEventListener('click', () => { audio.ensure(); startEndless(today); });
    ui.levelGrid.appendChild(dtile);'''
assert old in src, 'daily tile'
src = src.replace(old, new, 1)

# daily death flow: track daily best, submit with seed, show daily board
old = '''    if (endless.active) {
      const newBest = endless.wave > (save.endlessBest || 0);
      save.endlessBest = Math.max(save.endlessBest || 0, endless.wave);
      persistSave();
      ui.deadStats.textContent = `Survived to wave ${endless.wave}${newBest ? ' — NEW BEST!' : ' (best: ' + save.endlessBest + ')'} · Kills ${kills} · Corn +${runCorn}`;
      if (window.__eggCloud) {
        window.__eggCloud.track('endless_death', levelIndex, { wave: endless.wave, kills });
        endlessSubmitFlow(endless.wave, kills, Math.round(performance.now() - (endless.runStart || performance.now())));
      }
    } else {'''
new = '''    if (endless.active) {
      const newBest = endless.wave > (save.endlessBest || 0);
      save.endlessBest = Math.max(save.endlessBest || 0, endless.wave);
      if (endless.daily) {
        if (!save.dailyBest) save.dailyBest = {};
        if (save.dailyBest.date !== endless.daily || endless.wave > save.dailyBest.wave) {
          save.dailyBest = { date: endless.daily, wave: endless.wave };
        }
      }
      persistSave();
      ui.deadStats.textContent = `Survived to wave ${endless.wave}${newBest ? ' — NEW BEST!' : ' (best: ' + save.endlessBest + ')'} · Kills ${kills} · Corn +${runCorn}${endless.daily ? ' · DAILY ' + endless.daily : ''}`;
      if (window.__eggCloud) {
        window.__eggCloud.track('endless_death', levelIndex, { wave: endless.wave, kills, daily: endless.daily });
        endlessSubmitFlow(endless.wave, kills, Math.round(performance.now() - (endless.runStart || performance.now())));
      }
    } else {'''
assert old in src, 'daily death'
src = src.replace(old, new, 1)

# submit flow carries the seed + fetches the matching board
old = '''  function endlessSubmitFlow(wave, kills, durationMs) {
    const cloud = window.__eggCloud;
    const nameRow = document.getElementById('lbNameRow');
    if (!cloud || !cloud.configured) return;
    // leaderboard always renders, submit happens if we have a name
    cloud.fetchLeaderboard(8).then((rows) => renderLeaderboard(rows, wave));
    const name = cloud.playerName();
    if (name) {
      cloud.submitScore({ wave, kills, durationMs }).then((res) => {
        if (res.ok) cloud.fetchLeaderboard(8).then((rows) => renderLeaderboard(rows, wave));
      });
    } else if (nameRow && wave >= 2) {
      // worth leaderboard-ing: offer the name prompt once per death
      nameRow.style.display = '';
    }
  }'''
new = '''  function endlessSubmitFlow(wave, kills, durationMs) {
    const cloud = window.__eggCloud;
    const nameRow = document.getElementById('lbNameRow');
    if (!cloud || !cloud.configured) return;
    const seed = endless.daily || null;
    // leaderboard always renders, submit happens if we have a name
    cloud.fetchLeaderboard(8, seed).then((rows) => renderLeaderboard(rows, wave));
    const name = cloud.playerName();
    if (name) {
      cloud.submitScore({ wave, kills, durationMs, seed }).then((res) => {
        if (res.ok) cloud.fetchLeaderboard(8, seed).then((rows) => renderLeaderboard(rows, wave));
      });
    } else if (nameRow && wave >= 2) {
      // worth leaderboard-ing: offer the name prompt once per death
      nameRow.style.display = '';
    }
  }'''
assert old in src, 'submit flow'
src = src.replace(old, new, 1)

# name-prompt submission also carries the seed
old = '''      window.__eggCloud.submitScore({ wave: endless.wave, kills, durationMs }).then(() => {
        window.__eggCloud.fetchLeaderboard(8).then((rows) => renderLeaderboard(rows, endless.wave));
      });'''
new = '''      window.__eggCloud.submitScore({ wave: endless.wave, kills, durationMs, seed: endless.daily || null }).then(() => {
        window.__eggCloud.fetchLeaderboard(8, endless.daily || null).then((rows) => renderLeaderboard(rows, endless.wave));
      });'''
assert old in src, 'name submit'
src = src.replace(old, new, 1)

# trophy panel gets open/daily tabs
old = '''        window.__eggCloud.fetchLeaderboard(10).then((rows) => {'''
new = '''        window.__eggCloud.fetchLeaderboard(10, window.__lbTab === 'daily' ? todaySeed() : null).then((rows) => {'''
assert old in src, 'trophy fetch'
src = src.replace(old, new, 1)

open('game.js', 'w', encoding='utf-8').write(src)
print('game daily ok')

# ============ daily tile css ============
css = open('style.css', encoding='utf-8').read()
css += '''
/* daily defense tile — teal, distinct from open endless purple */
.daily-tile {
  background: linear-gradient(160deg, #1a8a7a, #0d4a44) !important;
  border-color: rgba(94, 234, 212, 0.6) !important;
}
.daily-tile .level-name { color: #b8f5ea; }
/* 5 tiles now — allow wrapping rows of 4 */
.level-grid { grid-template-columns: repeat(5, 1fr); }
'''
open('style.css', 'w', encoding='utf-8').write(css)
print('css daily ok')
