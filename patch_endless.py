import io

src = io.open('game.js', encoding='utf-8').read()

# ---- 1. endless state ----
old = "let kills = 0, runCorn = 0, elapsed = 0, combo = 0, comboT = 0;"
new = """let kills = 0, runCorn = 0, elapsed = 0, combo = 0, comboT = 0;
  // endless Coop Defense: waves of syndicate attackers, score = waves survived
  const endless = { active: false, wave: 0, breakT: 0, pending: false };"""
assert src.count(old) == 1
src = src.replace(old, new)

# ---- 2. endless wave logic — insert before checkLevelEnd ----
old = """  function checkLevelEnd() {
    if (player.dead || mode !== 'playing') return;
    if (player.x + player.w >= level.endX && kills >= level.killTarget) {
      showComplete();
    }
  }"""
new = """  function checkLevelEnd() {
    if (player.dead || mode !== 'playing' || endless.active) return;
    if (player.x + player.w >= level.endX && kills >= level.killTarget) {
      showComplete();
    }
  }

  // ---------- endless Coop Defense ----------
  function startEndless() {
    loadLevel(0); // the barnyard is home — defend it
    endless.active = true;
    endless.wave = 0;
    endless.breakT = 1.5;
    endless.pending = false;
    enemies = [];
    mode = 'playing';
    clearOverlays();
    ui.hud.hidden = false;
    ui.touchControls.hidden = !IS_TOUCH;
    updateHud();
    audio.music.start(audio);
  }

  function waveComposition(w) {
    // escalating waves: rats first, foxes join at 3, crows at 4,
    // variants start mixing in at 6
    const comp = [];
    const count = Math.min(2 + w, 9);
    for (let i = 0; i < count; i++) {
      if (w >= 6 && i % 4 === 3) comp.push(['ratx', 'foxx', 'crowx'][i % 3]);
      else if (w >= 4 && i % 3 === 2) comp.push('crow');
      else if (w >= 3 && i % 3 === 1) comp.push('fox');
      else comp.push('rat');
    }
    return comp;
  }

  function spawnWave() {
    endless.wave++;
    const comp = waveComposition(endless.wave);
    const W = level.width;
    for (let i = 0; i < comp.length; i++) {
      const type = comp[i];
      const fromLeft = i % 2 === 0;
      const x = fromLeft ? 80 + Math.random() * 120 : W - 320 - Math.random() * 120;
      const isAir = type === 'crow' || type === 'crowx';
      const e = makeEnemy({
        type, x, y: isAir ? 500 : 900,
        patrol: [Math.max(40, x - 260), Math.min(W - 40, x + 260)]
      });
      // waves harden as they go — this is the difficulty curve of the mode
      if (type !== 'boss') e.hp = Math.ceil(e.hp * (1 + (endless.wave - 1) * 0.12));
      enemies.push(e);
    }
    updateHud();
    audio.blip(300, 0.3, 'square', 0.1, 200);
  }

  function updateEndless(dt) {
    if (!endless.active || mode !== 'playing' || player.dead) return;
    const alive = enemies.some((e) => !e.dead);
    if (!alive) {
      endless.breakT -= dt;
      if (!endless.pending && endless.wave > 0) {
        // wave cleared: corn shower + heart every third wave
        endless.pending = true;
        for (let i = 0; i < 3; i++) {
          pickups.push({ type: 'corn', x: player.x - 60 + i * 60, y: player.y - 30, taken: false, bob: 0 });
        }
        if (endless.wave % 3 === 0) {
          pickups.push({ type: 'heart', x: player.x + 120, y: player.y - 30, taken: false, bob: 0 });
        }
      }
      if (endless.breakT <= 0) {
        endless.pending = false;
        endless.breakT = 3;
        spawnWave();
      }
    }
  }

  function drawEndlessHud() {
    if (!endless.active || mode !== 'playing') return;
    ctx.save();
    ctx.font = '800 30px system-ui';
    ctx.textAlign = 'center';
    const label = endless.wave === 0 ? 'GET READY…' : 'WAVE ' + endless.wave;
    ctx.strokeStyle = 'rgba(15, 18, 35, 0.85)';
    ctx.lineWidth = 6;
    ctx.fillStyle = '#ffed4a';
    ctx.strokeText(label, viewW / 2, 66);
    ctx.fillText(label, viewW / 2, 66);
    const alive = enemies.filter((e) => !e.dead).length;
    if (endless.wave > 0) {
      ctx.font = '600 20px system-ui';
      ctx.fillStyle = '#ffe9a8';
      ctx.fillText(alive > 0 ? alive + ' attackers left' : 'wave clear — breathe', viewW / 2, 94);
    }
    ctx.restore();
  }"""
assert src.count(old) == 1, 'checkLevelEnd'
src = src.replace(old, new)

# ---- 3. level select tile ----
old = """      ui.levelGrid.appendChild(tile);
    });"""
new = """      ui.levelGrid.appendChild(tile);
    });
    // endless mode tile — always open, shows your best wave
    const etile = document.createElement('button');
    etile.className = 'level-tile endless-tile';
    const best = save.endlessBest || 0;
    etile.innerHTML = `<span>∞</span><span class="stars">${best ? 'best: wave ' + best : 'survive!'}</span><span class="level-name">Coop Defense</span>`;
    etile.addEventListener('click', () => { audio.ensure(); startEndless(); });
    ui.levelGrid.appendChild(etile);"""
assert src.count(old) == 1, 'level grid'
src = src.replace(old, new)

# ---- 4. wave-best persistence + death text for endless ----
old = """    ui.deadStats.textContent = `Kills ${kills}/${level.killTarget} · Corn +${runCorn} (safe in the bank)`;"""
new = """    if (endless.active) {
      const newBest = endless.wave > (save.endlessBest || 0);
      save.endlessBest = Math.max(save.endlessBest || 0, endless.wave);
      persistSave();
      ui.deadStats.textContent = `Survived to wave ${endless.wave}${newBest ? ' — NEW BEST!' : ' (best: ' + save.endlessBest + ')'} · Kills ${kills} · Corn +${runCorn}`;
    } else {
      ui.deadStats.textContent = `Kills ${kills}/${level.killTarget} · Corn +${runCorn} (safe in the bank)`;
    }"""
assert src.count(old) == 1, 'death text'
src = src.replace(old, new)

# ---- 5. retry button in endless restarts endless ----
import re
m = re.search(r"retryButton\.addEventListener\('click',[^)]*\)\s*{[^}]*startLevel\(levelIndex\)", src)
if m:
    print('retry binding found — patching')
    src = src.replace("startLevel(levelIndex)", "endless.active ? startEndless() : startLevel(levelIndex)", 1)
else:
    # looser: find the retry handler
    i = src.find('retryButton')
    print('retry context:', src[i:i+200].replace('\n', ' ') if i >= 0 else 'not found')

# ---- 6. hook updateEndless into the main loop + draw ----
old = "      comboT = Math.max(0, comboT - STEP);"
new = "      comboT = Math.max(0, comboT - STEP);\n      updateEndless(STEP);"
assert src.count(old) == 1
src = src.replace(old, new)

old = "      drawCoopLockedHint();\n      drawComboMeter();"
new = "      drawCoopLockedHint();\n      drawComboMeter();\n      drawEndlessHud();"
assert src.count(old) == 1
src = src.replace(old, new)

# ---- 7. leaving to menu resets endless ----
old = "  function loadLevel(index) {\n    combo = 0; comboT = 0;"
new = "  function loadLevel(index) {\n    combo = 0; comboT = 0;\n    endless.active = false;"
assert src.count(old) == 1
src = src.replace(old, new)

# startEndless re-enables after loadLevel cleared it — order matters: endless.active set after loadLevel inside startEndless, fine.

# ---- 8. expose endless start in debug hook for testing ----
old = "    start(i) { startLevel(i); },"
new = "    start(i) { startLevel(i); },\n    startEndless() { startEndless(); },"
assert src.count(old) == 1
src = src.replace(old, new)

io.open('game.js', 'w', encoding='utf-8').write(src)
print('endless mode written')
