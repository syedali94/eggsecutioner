# v0.9.0 game logic wiring
src = open('game.js', encoding='utf-8').read()

# ---- 1. coop backtrack indicator: count enemies behind the player ----
old = '''    ctx.fillStyle = '#ffed4a';
    ctx.fillText(`Eliminate all enemies! ${kills}/${level.killTarget}`, sx, gy);
    ctx.restore();
  }'''
new = '''    ctx.fillStyle = '#ffed4a';
    ctx.fillText(`Eliminate all enemies! ${kills}/${level.killTarget}`, sx, gy);
    // backtrack indicator: most missed enemies are behind a run-right player —
    // without this, hitting the locked coop means confused wandering
    const behind = enemies.filter((e) => !e.dead && e.x + e.w < player.x - 60).length;
    if (behind > 0) {
      const pulse = 0.7 + Math.sin(elapsed * 5) * 0.3;
      ctx.font = '800 26px system-ui';
      ctx.fillStyle = `rgba(255, 217, 26, ${pulse})`;
      ctx.fillText(`◀ ${behind} behind you`, sx, gy + 38);
    }
    ctx.restore();
  }'''
assert old in src, 'coop hint'
src = src.replace(old, new, 1)

# ---- 2. HUD updates: hp bar width/flash, kill target green flash ----
old = '''    ui.killCount.textContent = kills;'''
new = '''    ui.killCount.textContent = kills;
    // hp bar mirrors the number; flashes under 30 so damage reads mid-fight
    const hpFrac = Math.max(0, Math.min(1, (player ? player.hp : 100) / 100));
    const fill = document.getElementById('hpBarFill');
    if (fill) {
      fill.style.width = (hpFrac * 100) + '%';
      fill.classList.toggle('low', hpFrac > 0 && hpFrac < 0.3);
    }
    // kill counter flashes green once the coop target is met
    const killStat = document.getElementById('killStat');
    if (killStat && level) killStat.classList.toggle('target-met', kills >= level.killTarget);'''
assert old in src, 'hud update'
src = src.replace(old, new, 1)

# ---- 3. COOP OPEN toast when the last required kill lands ----
import re
m = re.search(r'(\n[ \t]+kills\+\+;[^\n]*\n)', src)
assert m, 'kills++ not found'
old = m.group(1)
new = old + '''      if (level && !endless.active && kills === level.killTarget) {
        // the exact moment the coop unlocks should feel like progress
        const toast = document.getElementById('coopToast');
        if (toast) {
          toast.classList.remove('show');
          void toast.offsetWidth; // restart the animation
          toast.classList.add('show');
        }
        audio.pickup();
      }
'''
src = src.replace(old, new, 1)

# ---- 4. hide touch controls while paused ----
old = '''  function togglePause() {
    if (mode === 'playing') {
      mode = 'paused';
      setOverlay(ui.pauseOverlay, true);
    } else if (mode === 'paused') {
      mode = 'playing';
      setOverlay(ui.pauseOverlay, false);
    }
  }'''
new = '''  function togglePause() {
    if (mode === 'playing') {
      mode = 'paused';
      document.body.classList.add('paused');
      setOverlay(ui.pauseOverlay, true);
    } else if (mode === 'paused') {
      mode = 'playing';
      document.body.classList.remove('paused');
      setOverlay(ui.pauseOverlay, false);
    }
  }'''
assert old in src, 'pause'
src = src.replace(old, new, 1)

# ---- 5. title mute button ----
old = '''  muteButton.addEventListener('click', () => {
    audio.muted = !audio.muted;
    localStorage.setItem('eggsecutioner-muted', audio.muted ? '1' : '0');'''
new = '''  const titleMute = document.getElementById('titleMuteButton');
  function syncTitleMute() { if (titleMute) titleMute.innerHTML = audio.muted ? '&#128263;' : '&#128266;'; }
  if (titleMute) {
    titleMute.addEventListener('click', () => {
      audio.ensure();
      audio.muted = !audio.muted;
      localStorage.setItem('eggsecutioner-muted', audio.muted ? '1' : '0');
      syncMuteLabel();
      syncTitleMute();
    });
    syncTitleMute();
  }
  muteButton.addEventListener('click', () => {
    audio.muted = !audio.muted;
    localStorage.setItem('eggsecutioner-muted', audio.muted ? '1' : '0');
    syncTitleMute();'''
assert old in src, 'mute'
src = src.replace(old, new, 1)

# ---- 6. armory: icons + stat lines + dps bars ----
old = '''      const info = document.createElement('div');
      info.style.flex = '1';
      info.innerHTML = `<div class="w-name">${w.fullName}</div><div class="w-desc">${w.desc}</div>`;'''
new = '''      const info = document.createElement('div');
      info.style.flex = '1';
      const dps = (w.rate * w.damage * w.spread).toFixed(1);
      const dpsFrac = Math.min(1, (w.rate * w.damage * w.spread) / 10.8);
      info.innerHTML = `<div class="w-name">${w.fullName}</div><div class="w-desc">${w.desc}</div>` +
        `<div class="w-stats"><span class="w-stat">DMG ${w.damage}</span><span class="w-stat">RATE ${w.rate}/s</span>` +
        (w.spread > 1 ? `<span class="w-stat">×${w.spread} SHOT</span>` : '') +
        `<div class="w-dpsbar"><div class="w-dpsfill" style="width:${Math.round(dpsFrac * 100)}%"></div></div><span class="w-stat">${dps}</span></div>`;'''
assert old in src, 'armory info'
src = src.replace(old, new, 1)

# egg projectile icon on every row
old = '''      row.appendChild(info);
      row.appendChild(btn);'''
new = '''      const icon = document.createElement('img');
      icon.className = 'w-icon';
      icon.src = 'assets/frames/prop6.png';
      icon.alt = '';
      row.appendChild(icon);
      row.appendChild(info);
      row.appendChild(btn);'''
assert old in src, 'armory icon'
src = src.replace(old, new, 1)

# armory corn display with icon
old = '''    armoryCornEl.textContent = save.corn;'''
new = '''    armoryCornEl.innerHTML = `<img class="hud-img" src="assets/frames/prop0.png" alt="" style="width:22px;height:22px;vertical-align:-5px;margin-right:3px;" />` + save.corn;'''
assert old in src, 'armory corn'
src = src.replace(old, new, 1)

# ---- 7. level select: unlock hints on locked tiles ----
old = '''      tile.innerHTML = locked
        ? `<span>&#128274;</span><span class="level-name">${lvl.name}</span>`
        : `<span>${i + 1}</span><span class="stars">${'★'.repeat(stars)}${'☆'.repeat(3 - stars)}</span><span class="level-name">${lvl.name}</span>`;'''
new = '''      const prevName = i > 0 ? LEVELS[i - 1].name : '';
      tile.innerHTML = locked
        ? `<span>&#128274;</span><span class="level-name">${lvl.name}</span><span class="unlock-hint">Clear ${prevName}</span>`
        : `<span>${i + 1}</span><span class="stars">${'★'.repeat(stars)}${'☆'.repeat(3 - stars)}</span><span class="level-name">${lvl.name}</span>`;'''
assert old in src, 'unlock hint'
src = src.replace(old, new, 1)

# ---- 8. trophy button wiring ----
old = '''  const lbNameButton = document.getElementById('lbNameButton');'''
new = '''  // leaderboard trophy on level select
  const trophyBtn = document.getElementById('lbTrophyButton');
  if (trophyBtn) {
    trophyBtn.addEventListener('click', () => {
      const panel = document.getElementById('lbPanel');
      const rowsEl = document.getElementById('lbPanelRows');
      if (!panel) return;
      const showing = panel.style.display !== 'none';
      panel.style.display = showing ? 'none' : '';
      if (!showing && window.__eggCloud && window.__eggCloud.configured) {
        rowsEl.innerHTML = '<div style="opacity:0.6;">loading…</div>';
        window.__eggCloud.fetchLeaderboard(10).then((rows) => {
          if (!rows || !rows.length) { rowsEl.innerHTML = '<div style="opacity:0.6;">no scores yet — be the first!</div>'; return; }
          rowsEl.innerHTML = rows.map((r, i) =>
            `<div>${i + 1}. ${r.name.replace(/[<>&]/g, '')} — wave ${r.wave} (${r.kills} kills)</div>`
          ).join('');
        });
      } else if (!showing) {
        rowsEl.innerHTML = '<div style="opacity:0.6;">leaderboard unavailable offline</div>';
      }
    });
    const closeBtn = document.getElementById('lbPanelClose');
    if (closeBtn) closeBtn.addEventListener('click', () => { document.getElementById('lbPanel').style.display = 'none'; });
  }

  const lbNameButton = document.getElementById('lbNameButton');'''
assert old in src, 'trophy'
src = src.replace(old, new, 1)

# version bump
src = src.replace("GAME_VERSION = '0.8.0'", "GAME_VERSION = '0.9.0'")

open('game.js', 'w', encoding='utf-8').write(src)
print('logic ok')
