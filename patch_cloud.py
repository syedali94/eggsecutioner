# Cloud integration patch: save sync, endless leaderboard, analytics beacon
import re

# ---------- index.html ----------
html = open('index.html', encoding='utf-8').read()

html = html.replace(
    '<script src="./game.js?v=0.6.0"></script>',
    '<meta name="game-version" content="0.7.0" />\n  <script src="./cloud.js?v=0.7.0"></script>\n  <script src="./game.js?v=0.7.0"></script>'
)

# leaderboard UI inside the death panel
html = html.replace(
    '<p id="deadStats"></p>',
    '''<p id="deadStats"></p>
        <div id="lbNameRow" style="display:none;margin:10px 0 4px;">
          <input id="lbNameInput" maxlength="20" placeholder="Name for leaderboard" style="padding:10px 12px;border-radius:10px;border:none;font:600 15px system-ui;width:170px;text-align:center;" />
          <button id="lbNameButton" class="primary-button" type="button" style="margin-left:6px;padding:10px 14px;">Submit</button>
        </div>
        <div id="leaderboardBox" style="display:none;margin-top:10px;text-align:left;font:500 13px/1.7 system-ui;color:#ffe9a8;max-height:150px;overflow-y:auto;"></div>'''
)
open('index.html', 'w', encoding='utf-8').write(html)
print('index.html patched')

# ---------- game.js ----------
src = open('game.js', encoding='utf-8').read()
orig = src

def sub(old, new, tag):
    global src
    if old not in src:
        print(f'NOT FOUND: {tag}')
        return
    src = src.replace(old, new, 1)
    print(f'ok: {tag}')

# 1. persistSave also pushes to cloud
sub(
    'function persistSave() { localStorage.setItem(SAVE_KEY, JSON.stringify(save)); }',
    'function persistSave() {\n'
    '    localStorage.setItem(SAVE_KEY, JSON.stringify(save));\n'
    '    if (window.__eggCloud) window.__eggCloud.pushSave(save);\n'
    '  }',
    'persistSave cloud push'
)

# 2. boot-time cloud merge: monotonic merge so sync can never lose progress
sub(
    'function persistSave() {',
    '''function mergeCloudSave(cloud) {
    if (!cloud) return;
    save.corn = Math.max(save.corn, cloud.corn || 0);
    save.unlockedLevel = Math.max(save.unlockedLevel, cloud.unlocked_level || 1);
    save.endlessBest = Math.max(save.endlessBest || 0, cloud.endless_best || 0);
    const cstars = cloud.stars || {};
    for (const k of Object.keys(cstars)) save.stars[k] = Math.max(save.stars[k] || 0, cstars[k] || 0);
    const cw = cloud.weapons || [];
    for (const w of cw) if (!save.weapons.includes(w)) save.weapons.push(w);
    const cc = cloud.corn_collected || {};
    for (const lv of Object.keys(cc)) {
      const mine = save.cornCollected[lv] || [];
      save.cornCollected[lv] = [...new Set([...mine, ...cc[lv]])];
    }
    save.introSeen = save.introSeen || !!cloud.intro_seen;
    persistSave();
  }
  if (window.__eggCloud && window.__eggCloud.configured) {
    window.__eggCloud.pullSave().then(mergeCloudSave);
  }
  function persistSave() {''',
    'cloud save merge at boot'
)

# 3. endless run timer
sub(
    '''  function startEndless() {
    loadLevel(0); // the barnyard is home — defend it
    endless.active = true;''',
    '''  function startEndless() {
    loadLevel(0); // the barnyard is home — defend it
    endless.active = true;
    endless.runStart = performance.now();''',
    'endless run timer'
)

# 4. endless death: leaderboard submit flow + analytics; normal death: analytics
sub(
    '''      ui.deadStats.textContent = `Survived to wave ${endless.wave}${newBest ? ' — NEW BEST!' : ' (best: ' + save.endlessBest + ')'} · Kills ${kills} · Corn +${runCorn}`;
    } else {
      ui.deadStats.textContent = `Kills ${kills}/${level.killTarget} · Corn +${runCorn} (safe in the bank)`;
    }
    setOverlay(ui.deadOverlay, true);''',
    '''      ui.deadStats.textContent = `Survived to wave ${endless.wave}${newBest ? ' — NEW BEST!' : ' (best: ' + save.endlessBest + ')'} · Kills ${kills} · Corn +${runCorn}`;
      if (window.__eggCloud) {
        window.__eggCloud.track('endless_death', levelIndex, { wave: endless.wave, kills });
        endlessSubmitFlow(endless.wave, kills, Math.round(performance.now() - (endless.runStart || performance.now())));
      }
    } else {
      ui.deadStats.textContent = `Kills ${kills}/${level.killTarget} · Corn +${runCorn} (safe in the bank)`;
      if (window.__eggCloud) window.__eggCloud.track('death', levelIndex, { x: Math.round(player.x), kills, hp_lost: 100 - Math.round(player.hp) });
    }
    setOverlay(ui.deadOverlay, true);''',
    'death screen cloud hooks'
)

# 5. the endless submit + leaderboard flow (new functions before checkLevelEnd)
sub(
    '  function checkLevelEnd() {',
    '''  // ---------- endless leaderboard ----------
  function renderLeaderboard(rows, highlightWave) {
    const box = document.getElementById('leaderboardBox');
    if (!box) return;
    if (!rows || !rows.length) { box.style.display = 'none'; return; }
    box.style.display = '';
    box.innerHTML = '<div style="font:700 12px system-ui;letter-spacing:1px;color:#ffd91a;margin-bottom:2px;">COOP DEFENSE LEADERBOARD</div>' +
      rows.map((r, i) => {
        const hot = highlightWave && r.wave === highlightWave ? ' style="color:#fff;"' : '';
        return `<div${hot}>${i + 1}. ${r.name.replace(/[<>&]/g, '')} — wave ${r.wave} (${r.kills} kills)</div>`;
      }).join('');
  }

  function endlessSubmitFlow(wave, kills, durationMs) {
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
  }

  const lbNameButton = document.getElementById('lbNameButton');
  if (lbNameButton) {
    lbNameButton.addEventListener('click', () => {
      const input = document.getElementById('lbNameInput');
      const name = (input.value || '').trim().replace(/[^A-Za-z0-9 ]/g, '').slice(0, 20);
      if (!name || !window.__eggCloud) return;
      window.__eggCloud.setPlayerName(name);
      document.getElementById('lbNameRow').style.display = 'none';
      const durationMs = Math.round(performance.now() - (endless.runStart || performance.now()));
      window.__eggCloud.submitScore({ wave: endless.wave, kills, durationMs }).then(() => {
        window.__eggCloud.fetchLeaderboard(8).then((rows) => renderLeaderboard(rows, endless.wave));
      });
    });
  }

  function checkLevelEnd() {''',
    'leaderboard flow functions'
)

# 6. analytics: level start + complete + purchase
sub(
    '''  function startLevel(index) {''',
    '''  function startLevel(index) {
    if (window.__eggCloud && mode !== 'title') { /* fire after first real start below */ }''',
    'startLevel hook probe'
)
# simpler: instrument inside startLevel body — find loadLevel call pattern instead
src = src.replace('''  function startLevel(index) {
    if (window.__eggCloud && mode !== 'title') { /* fire after first real start below */ }''', '''  function startLevel(index) {''')

sub(
    '''    mode = 'playing';
    clearOverlays();
    ui.hud.hidden = false;
    ui.touchControls.hidden = !IS_TOUCH;
    updateHud();
    audio.music.start(audio);
  }

  function waveComposition(w) {''',
    '''    mode = 'playing';
    clearOverlays();
    ui.hud.hidden = false;
    ui.touchControls.hidden = !IS_TOUCH;
    updateHud();
    audio.music.start(audio);
    if (window.__eggCloud) window.__eggCloud.track('endless_start', 0, {});
  }

  function waveComposition(w) {''',
    'endless_start event'
)

sub(
    '''    ui.completeStats.textContent = `Kills ${kills}/${level.killTarget} · Corn +${runCorn} · Health ${Math.round(player.hp)}`;''',
    '''    ui.completeStats.textContent = `Kills ${kills}/${level.killTarget} · Corn +${runCorn} · Health ${Math.round(player.hp)}`;
    if (window.__eggCloud) window.__eggCloud.track('level_complete', levelIndex, { stars, kills, hp: Math.round(player.hp), corn: runCorn });''',
    'level_complete event'
)

# 7. level start tracking — hook where loadLevel/startLevel sets mode playing
# find the canonical startLevel body
m = re.search(r'function startLevel\(index\) \{[\s\S]{0,1200?}', src)
sub(
    '''    clearOverlays();
    ui.hud.hidden = false;
    ui.touchControls.hidden = !IS_TOUCH;
    updateHud();
    audio.music.start(audio);
  }

  function buildLevelSelect()''',
    '''    clearOverlays();
    ui.hud.hidden = false;
    ui.touchControls.hidden = !IS_TOUCH;
    updateHud();
    audio.music.start(audio);
    if (window.__eggCloud) window.__eggCloud.track('level_start', index, {});
  }

  function buildLevelSelect()''',
    'level_start event'
)

# 8. purchase tracking
sub(
    '''      persistSave();
      renderArmory();''',
    '''      persistSave();
      if (window.__eggCloud) window.__eggCloud.track('purchase', levelIndex, { weapon: wkey, cost: w.cost });
      renderArmory();''',
    'purchase event'
)

if src != orig:
    open('game.js', 'w', encoding='utf-8').write(src)
    print('game.js written')
else:
    print('NO CHANGES — check not-found items')
