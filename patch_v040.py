src = open('game.js', encoding='utf-8').read()

def sub(old, new, count=1):
    global src
    assert src.count(old) == count, f'pattern found {src.count(old)}x: {old[:90]!r}'
    src = src.replace(old, new, count)

sub("const GAME_VERSION = '0.3.4';", "const GAME_VERSION = '0.4.0';")

# ============ POINTER CAPTURE: thumbs sliding off buttons no longer cancel ============
sub("""  function bindTouchButton(id, onDown, onUp) {
    const el = document.getElementById(id);
    const down = (e) => { e.preventDefault(); audio.ensure(); el.classList.add('held'); onDown(); };
    const up = (e) => { e.preventDefault(); el.classList.remove('held'); onUp(); };
    el.addEventListener('pointerdown', down);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('pointerleave', up);
    el.addEventListener('contextmenu', (e) => e.preventDefault());
  }""",
"""  function bindTouchButton(id, onDown, onUp) {
    const el = document.getElementById(id);
    const down = (e) => {
      e.preventDefault();
      audio.ensure();
      // capture the pointer so sliding a thumb off the button keeps the press alive
      try { el.setPointerCapture(e.pointerId); } catch (err) { /* older browsers */ }
      el.classList.add('held');
      onDown();
    };
    const up = (e) => { e.preventDefault(); el.classList.remove('held'); onUp(); };
    el.addEventListener('pointerdown', down);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('contextmenu', (e) => e.preventDefault());
  }""")

# ============ SAVE HARDENING ============
sub("""  const SAVE_KEY = 'eggsecutioner-save';
  const save = Object.assign({
    corn: 0,
    unlockedLevel: 1,
    stars: {},       // levelIndex -> star count
    weapons: ['egg'],
    equipped: 'egg'
  }, JSON.parse(localStorage.getItem(SAVE_KEY) || '{}'));""",
"""  const SAVE_KEY = 'eggsecutioner-save';
  let loadedSave = {};
  try {
    loadedSave = JSON.parse(localStorage.getItem(SAVE_KEY) || '{}') || {};
  } catch (e) {
    loadedSave = {}; // one corrupt write should never white-screen the game
  }
  const save = Object.assign({
    version: 1,
    corn: 0,
    unlockedLevel: 1,
    stars: {},       // levelIndex -> star count
    weapons: ['egg'],
    equipped: 'egg',
    introSeen: false,
    cornCollected: {}  // levelIndex -> [pickup indices] already banked (one-time corn)
  }, loadedSave);""")

# ============ PERSIST INTRO SEEN ============
sub("""  let introSeen = false;
  document.getElementById('playButton').addEventListener('click', () => {
    audio.ensure();
    if (!introSeen) {
      introSeen = true;
      playCutscene('select');
    } else {
      showLevelSelect();
    }
  });""",
"""  document.getElementById('playButton').addEventListener('click', () => {
    audio.ensure();
    if (!save.introSeen) {
      save.introSeen = true;
      persistSave();
      playCutscene('select');
    } else {
      showLevelSelect();
    }
  });""")

# ============ LEVEL 3 DEAD END: hide Next when the next level is locked ============
sub("    document.getElementById('nextLevelButton').style.display = levelIndex + 1 < LEVELS.length ? '' : 'none';",
    """    const nextIsOpen = levelIndex + 1 < LEVELS.length && !LEVELS[levelIndex + 1].locked;
    document.getElementById('nextLevelButton').style.display = nextIsOpen ? '' : 'none';""")

# ============ KILL TARGET GATES THE COOP ============
sub("""  function checkLevelEnd() {
    if (player.dead || mode !== 'playing') return;
    if (player.x + player.w >= level.endX) {
      showComplete();
    }
  }""",
"""  function checkLevelEnd() {
    if (player.dead || mode !== 'playing') return;
    if (player.x + player.w >= level.endX && kills >= level.killTarget) {
      showComplete();
    }
  }

  // floating warning when the player reaches the coop without finishing the mission
  function drawCoopLockedHint() {
    if (!level || kills >= level.killTarget) return;
    if (player.x + player.w < level.endX - 500) return;
    const sx = level.endX - camX + 40;
    const gy = 1240 - camY - 300 + Math.sin(elapsed * 3) * 8;
    ctx.save();
    ctx.font = '800 30px system-ui';
    ctx.textAlign = 'center';
    ctx.fillStyle = 'rgba(15, 18, 35, 0.8)';
    ctx.beginPath();
    ctx.roundRect(sx - 260, gy - 40, 520, 58, 14);
    ctx.fill();
    ctx.fillStyle = '#ffed4a';
    ctx.fillText(`Eliminate all enemies! ${kills}/${level.killTarget}`, sx, gy);
    ctx.restore();
  }""")

sub("""      drawProjectiles();
      if (player) drawChicken();
      drawParticles();
      drawControlHints();""",
"""      drawProjectiles();
      if (player) drawChicken();
      drawParticles();
      drawControlHints();
      drawCoopLockedHint();""")

# ============ ONE-TIME CORN PER LEVEL ============
sub("""    pickups = level.pickups.map((p) => Object.assign({ taken: false, bob: Math.random() * 6 }, p));""",
"""    const banked = (save.cornCollected && save.cornCollected[levelIndex]) || [];
    pickups = level.pickups.map((p, i) => {
      const pk = Object.assign({ taken: false, bob: Math.random() * 6, idx: i, placed: true }, p);
      // corn collected on a previous run does not respawn — kills infinite farming
      if (pk.type === 'corn' && banked.includes(i)) pk.taken = true;
      return pk;
    });""")

sub("""        } else {
          runCorn += 1;
          save.corn += 1; // banked instantly — death never steals what you picked up
          persistSave();
          spawnParticles(p.x + 11, p.y + 11, '#ffd91a', 8, 110);
        }""",
"""        } else {
          runCorn += 1;
          save.corn += 1; // banked instantly — death never steals what you picked up
          if (p.placed && p.idx !== undefined) {
            if (!save.cornCollected) save.cornCollected = {};
            if (!save.cornCollected[levelIndex]) save.cornCollected[levelIndex] = [];
            if (!save.cornCollected[levelIndex].includes(p.idx)) save.cornCollected[levelIndex].push(p.idx);
          }
          persistSave();
          spawnParticles(p.x + 11, p.y + 11, '#ffd91a', 8, 110);
        }""")

# enemy-dropped corn rate trim (still respawns, but slower to farm)
sub("""      if (Math.random() < 0.6) {
        pickups.push({ type: 'corn', x: e.x + e.w / 2 - 10, y: e.y, taken: false, bob: 0 });
      }""",
"""      if (Math.random() < 0.45) {
        pickups.push({ type: 'corn', x: e.x + e.w / 2 - 10, y: e.y, taken: false, bob: 0 });
      }""")

# ============ WEAPON REBALANCE ============
sub("    kernel:    { name: 'KRNL', fullName: 'Kernel Gun',   rate: 8,   speed: 1280, damage: 1, spread: 1, cost: 60,",
    "    kernel:    { name: 'KRNL', fullName: 'Kernel Gun',   rate: 6,   speed: 1280, damage: 1, spread: 1, cost: 60,")
sub("    golden:    { name: 'GOLD', fullName: 'Golden Egg',   rate: 1.5, speed: 920, damage: 4, spread: 1, cost: 320,",
    "    golden:    { name: 'GOLD', fullName: 'Golden Egg',   rate: 1.8, speed: 920, damage: 6, spread: 1, cost: 320,")

# ============ PER-LEVEL ENEMY SCALING ============
sub("""  function makeEnemy(def) {
    const base = {""",
"""  const LEVEL_SCALING = [
    { hpMul: 1.0, dmgMul: 1.0 },
    { hpMul: 1.25, dmgMul: 1.1 },
    { hpMul: 1.5, dmgMul: 1.2 }
  ];

  function makeEnemy(def) {
    const scaling = LEVEL_SCALING[Math.min(levelIndex, LEVEL_SCALING.length - 1)] || LEVEL_SCALING[0];
    const base = {""")

sub("      return Object.assign(base, { w: 80, h: 60, hp: 2, speed: 140, chargeSpeed: 460, damage: 12, recoil: 0 });",
    "      return Object.assign(base, { w: 80, h: 60, hp: Math.ceil(2 * scaling.hpMul), speed: 140, chargeSpeed: 460, damage: Math.round(12 * scaling.dmgMul), recoil: 0 });")
sub("        w: 84, h: 68, hp: 2, speed: 170, damage: 14,",
    "        w: 84, h: 68, hp: Math.ceil(2 * scaling.hpMul), speed: 170, damage: Math.round(14 * scaling.dmgMul),")
sub("    return Object.assign(base, { w: 92, h: 112, hp: 4, speed: 90, damage: 10, bulletDamage: 16, recoil: 0 });",
    "    return Object.assign(base, { w: 92, h: 112, hp: Math.ceil(4 * scaling.hpMul), speed: 90, damage: Math.round(10 * scaling.dmgMul), bulletDamage: Math.round(16 * scaling.dmgMul), recoil: 0 });")

# ============ FOX BULLETS YOU CAN'T OUTRUN ============
sub("            vx: dir * 350, vy: 0, damage: e.bulletDamage, glow: 0",
    "            vx: dir * 520, vy: 0, damage: e.bulletDamage, glow: 0")

# ============ PITS: cost HP + respawn at edge, not instant death ============
sub("""    // world bounds
    player.x = Math.max(0, Math.min(level.width - player.w, player.x));
    if (player.y > 1600) damagePlayer(999, player.x); // fell out of world""",
"""    // world bounds
    player.x = Math.max(0, Math.min(level.width - player.w, player.x));
    if (player.y > 1600 && !player.dead) {
      // falling in a pit hurts and throws you back onto the last safe ground —
      // instant death for a beginner-level gap feels unfair
      damagePlayer(25, player.x);
      player.x = player.lastSafeX !== undefined ? player.lastSafeX : level.spawn.x;
      player.y = (player.lastSafeY !== undefined ? player.lastSafeY : level.spawn.y) - 10;
      player.vx = 0;
      player.vy = 0;
    }
    // remember the last grounded position as the pit respawn point
    if (player.grounded && player.invincible <= 0) {
      player.lastSafeX = player.x;
      player.lastSafeY = player.y;
    }""")

# ============ MUTE SUPPORT ============
sub("""    blip(freq, dur, type = 'square', vol = 0.12, slide = 0) {
      if (!this.ctx) return;""",
"""    muted: localStorage.getItem('eggsecutioner-muted') === '1',
    blip(freq, dur, type = 'square', vol = 0.12, slide = 0) {
      if (!this.ctx || this.muted) return;""")

open('game.js', 'w', encoding='utf-8').write(src)
print('game.js ok')
