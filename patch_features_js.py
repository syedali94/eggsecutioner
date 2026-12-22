# v1.0.0 features — game.js logic wiring
src = open('game.js', encoding='utf-8').read()

# ---- 0. settings state + apply ----
# extend the save shape with settings (merged into existing save object literal)
old = '''    cornCollected: {}  // levelIndex -> [pickup indices] already banked (one-time corn)'''
new = '''    cornCollected: {},  // levelIndex -> [pickup indices] already banked (one-time corn)
    settings: { btnSize: 1, btnOpacity: 0.78, lefty: false, shake: true }'''
assert old in src, 'save shape'
src = src.replace(old, new, 1)

# merge cloud/loaded save settings defensively: after save object built, ensure settings exist
# (old saves won't have them)
old = '''  function persistSave() {'''
new = '''  if (!save.settings) save.settings = { btnSize: 1, btnOpacity: 0.78, lefty: false, shake: true };

  function applySettings() {
    const s = save.settings;
    document.documentElement.style.setProperty('--btnscale', s.btnSize);
    document.documentElement.style.setProperty('--btnopacity', s.btnOpacity);
    document.body.classList.toggle('lefty', !!s.lefty);
  }

  function persistSave() {'''
assert old in src, 'applySettings'
src = src.replace(old, new, 1)

# shake gate: respect the settings toggle
old = '''  function shake(mag, dur) {
    shakeMag = Math.max(shakeMag, mag);'''
new = '''  function shake(mag, dur) {
    if (save.settings && save.settings.shake === false) return;
    shakeMag = Math.max(shakeMag, mag);'''
assert old in src, 'shake gate'
src = src.replace(old, new, 1)

# ---- 1. haptics: vibrate on hurt + kill (Android only; no-op elsewhere) ----
old = '''    shake(9, 0.28);
    audio.hurt();'''
new = '''    shake(9, 0.28);
    audio.hurt();
    if (navigator.vibrate) navigator.vibrate(30);'''
assert old in src, 'haptic hurt'
src = src.replace(old, new, 1)

old = '''      hitStop = 0.05; // freeze-frame sells the impact
      shake(7, 0.22);
      audio.enemyDie();'''
new = '''      hitStop = 0.05; // freeze-frame sells the impact
      shake(7, 0.22);
      audio.enemyDie();
      if (navigator.vibrate) navigator.vibrate(12);'''
assert old in src, 'haptic kill'
src = src.replace(old, new, 1)

# ---- 2. Play starts the highest unlocked uncompleted level directly ----
old = '''  document.getElementById('playButton').addEventListener('click', () => {
    audio.ensure();
    if (!save.introSeen) {
      save.introSeen = true;
      persistSave();
      playCutscene('select');
    } else {
      showLevelSelect();
    }
  });'''
new = '''  // highest unlocked level the player hasn't 1-starred yet — continuity for
  // returning players, zero friction for new ones
  function nextCampaignLevel() {
    for (let i = 0; i < LEVELS.length; i++) {
      if (i + 1 > save.unlockedLevel) return Math.max(0, save.unlockedLevel - 1);
      if (!(save.stars[i] > 0)) return i;
    }
    return Math.max(0, Math.min(LEVELS.length - 1, save.unlockedLevel - 1));
  }

  function playDirect() {
    audio.ensure();
    if (!save.introSeen) {
      save.introSeen = true;
      persistSave();
      playCutscene('play');
    } else {
      startLevel(nextCampaignLevel());
    }
  }

  document.getElementById('playButton').addEventListener('click', playDirect);
  document.getElementById('chooseLevelButton').addEventListener('click', () => { audio.ensure(); showLevelSelect(); });'''
assert old in src, 'play direct'
src = src.replace(old, new, 1)

# cutscene 'play' outcome should start the level, not level select
old = '''    if (next === 'title') {
      mode = 'title';
      setOverlay(ui.titleOverlay, true);
    } else {
      showLevelSelect();
    }'''
new = '''    if (next === 'title') {
      mode = 'title';
      setOverlay(ui.titleOverlay, true);
    } else if (next === 'play') {
      startLevel(nextCampaignLevel());
    } else {
      showLevelSelect();
    }'''
assert old in src, 'cutscene play'
src = src.replace(old, new, 1)

# ---- 3. armory access from pause + complete (returns to the right panel) ----
old = '''  document.getElementById('armoryBackButton').addEventListener('click', () => {
    clearOverlays();
    showLevelSelect();
  });
  document.getElementById('armoryCloseX').addEventListener('click', () => {
    clearOverlays();
    showLevelSelect();
  });'''
new = '''  let armoryReturn = 'select'; // where the armory was opened from
  function closeArmory() {
    clearOverlays();
    if (armoryReturn === 'pause') {
      setOverlay(ui.pauseOverlay, true);
    } else if (armoryReturn === 'complete') {
      setOverlay(ui.completeOverlay, true);
    } else {
      showLevelSelect();
    }
  }
  document.getElementById('armoryBackButton').addEventListener('click', closeArmory);
  document.getElementById('armoryCloseX').addEventListener('click', closeArmory);
  document.getElementById('pauseArmoryButton').addEventListener('click', () => {
    armoryReturn = 'pause';
    clearOverlays();
    renderArmory();
    setOverlay(armoryOverlay, true);
  });
  document.getElementById('completeArmoryButton').addEventListener('click', () => {
    armoryReturn = 'complete';
    clearOverlays();
    renderArmory();
    setOverlay(armoryOverlay, true);
  });
  // armory opened from level select returns to level select
  document.getElementById('armoryButton').addEventListener('click', () => { armoryReturn = 'select'; });'''
assert old in src, 'armory access'
src = src.replace(old, new, 1)

# ---- 4. settings wiring ----
old = '''  const titleMute = document.getElementById('titleMuteButton');'''
new = '''  // settings overlay
  const settingsOverlay = document.getElementById('settingsOverlay');
  const howtoOverlay = document.getElementById('howtoOverlay');
  let overlayReturn = null; // 'pause' when opened mid-game
  function openSettings(from) {
    overlayReturn = from;
    document.getElementById('setBtnSize').value = save.settings.btnSize;
    document.getElementById('setBtnOpacity').value = save.settings.btnOpacity;
    document.getElementById('setLefty').checked = !!save.settings.lefty;
    document.getElementById('setShake').checked = save.settings.shake !== false;
    clearOverlays();
    setOverlay(settingsOverlay, true);
  }
  function closeSettings() {
    clearOverlays();
    if (overlayReturn === 'pause') setOverlay(ui.pauseOverlay, true);
    else if (overlayReturn === 'select') showLevelSelect();
    else { mode = 'title'; setOverlay(ui.titleOverlay, true); }
  }
  document.getElementById('settingsButton').addEventListener('click', () => openSettings('title'));
  document.getElementById('pauseSettingsButton').addEventListener('click', () => openSettings('pause'));
  document.getElementById('settingsCloseX').addEventListener('click', closeSettings);
  document.getElementById('setBtnSize').addEventListener('input', (e) => { save.settings.btnSize = +e.target.value; applySettings(); persistSave(); });
  document.getElementById('setBtnOpacity').addEventListener('input', (e) => { save.settings.btnOpacity = +e.target.value; applySettings(); persistSave(); });
  document.getElementById('setLefty').addEventListener('change', (e) => { save.settings.lefty = e.target.checked; applySettings(); persistSave(); });
  document.getElementById('setShake').addEventListener('change', (e) => { save.settings.shake = e.target.checked; persistSave(); });

  // how-to-play overlay
  function openHowto(from) {
    overlayReturn = from;
    clearOverlays();
    setOverlay(howtoOverlay, true);
  }
  document.getElementById('howtoButton').addEventListener('click', () => openHowto('title'));
  document.getElementById('pauseHowtoButton').addEventListener('click', () => openHowto('pause'));
  document.getElementById('howtoCloseX').addEventListener('click', closeSettings); // same return logic

  const titleMute = document.getElementById('titleMuteButton');'''
assert old in src, 'settings wiring'
src = src.replace(old, new, 1)

# settings/howto overlays need to be part of clearOverlays
old = '''    for (const el of [ui.titleOverlay, ui.levelSelectOverlay, ui.pauseOverlay, ui.completeOverlay, ui.deadOverlay, armoryOverlay]) {'''
new = '''    for (const el of [ui.titleOverlay, ui.levelSelectOverlay, ui.pauseOverlay, ui.completeOverlay, ui.deadOverlay, armoryOverlay, document.getElementById('settingsOverlay'), document.getElementById('howtoOverlay')]) {'''
assert old in src, 'clearoverlays'
src = src.replace(old, new, 1)

# ---- 5. endless pause stats ----
old = '''  function togglePause() {
    if (mode === 'playing') {
      mode = 'paused';
      document.body.classList.add('paused');
      setOverlay(ui.pauseOverlay, true);'''
new = '''  function togglePause() {
    if (mode === 'playing') {
      mode = 'paused';
      document.body.classList.add('paused');
      const ps = document.getElementById('pauseStats');
      if (endless.active) {
        ps.style.display = '';
        ps.textContent = `Wave ${endless.wave} · Kills ${kills} · Best wave ${save.endlessBest || 0}`;
      } else {
        ps.style.display = 'none';
      }
      setOverlay(ui.pauseOverlay, true);'''
assert old in src, 'pause stats'
src = src.replace(old, new, 1)

# ---- 6. share score after endless death ----
old = '''    setOverlay(ui.deadOverlay, true);
  }'''
new = '''    const shareBtn = document.getElementById('shareButton');
    if (shareBtn) shareBtn.style.display = endless.active ? '' : 'none';
    setOverlay(ui.deadOverlay, true);
  }

  const shareButtonEl = document.getElementById('shareButton');
  if (shareButtonEl) {
    shareButtonEl.addEventListener('click', async () => {
      const text = `I survived to wave ${endless.wave} in Eggsecutioner's Coop Defense — think you can hold the coop longer?`;
      const url = location.origin + location.pathname;
      if (navigator.share) {
        try { await navigator.share({ title: 'Eggsecutioner', text, url }); } catch (e) { /* dismissed */ }
      } else {
        try {
          await navigator.clipboard.writeText(text + ' ' + url);
          shareButtonEl.textContent = '✓ Copied!';
          setTimeout(() => { shareButtonEl.innerHTML = '&#128279; Share score'; }, 1600);
        } catch (e) { /* clipboard blocked */ }
      }
    });
  }'''
assert old in src, 'share'
src = src.replace(old, new, 1)

# apply settings at boot
old = '''  if (IS_TOUCH) {
    ui.controlsHint.textContent ='''
new = '''  applySettings();
  if (IS_TOUCH) {
    ui.controlsHint.textContent ='''
assert old in src, 'boot settings'
src = src.replace(old, new, 1)

open('game.js', 'w', encoding='utf-8').write(src)
print('features js ok')
