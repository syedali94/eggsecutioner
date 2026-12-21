src = open('game.js', encoding='utf-8').read()

def sub(old, new, count=1):
    global src
    assert src.count(old) == count, f'pattern found {src.count(old)}x: {old[:90]!r}'
    src = src.replace(old, new, count)

sub("const GAME_VERSION = '0.3.0';", "const GAME_VERSION = '0.3.1';")

# ============ 1. PLATFORM REACHABILITY + HAY BALES ============
# compress vertical spread of floating platforms toward the ground so
# everything is reachable with a single/double jump; add hay bale obstacles
sub("""  // World scale: all level geometry is authored at half size and scaled x2 at
  // load, so characters occupy Killer Bean proportions (~15% of screen height).
  const WORLD_SCALE = 2;
  for (const lvl of LEVELS) {
    lvl.width *= WORLD_SCALE;
    lvl.endX *= WORLD_SCALE;
    lvl.spawn = { x: lvl.spawn.x * WORLD_SCALE, y: lvl.spawn.y * WORLD_SCALE };
    lvl.platforms = lvl.platforms.map((p) => ({ x: p.x * WORLD_SCALE, y: p.y * WORLD_SCALE, w: p.w * WORLD_SCALE, h: p.h * WORLD_SCALE }));
    lvl.enemies = lvl.enemies.map((e) => ({ ...e, x: e.x * WORLD_SCALE, y: e.y * WORLD_SCALE, patrol: e.patrol ? e.patrol.map((v) => v * WORLD_SCALE) : undefined }));
    lvl.pickups = lvl.pickups.map((p) => ({ ...p, x: p.x * WORLD_SCALE, y: p.y * WORLD_SCALE }));
  }""",
"""  // World scale: all level geometry is authored at half size and scaled x2 at
  // load, so characters occupy Killer Bean proportions (~15% of screen height).
  const WORLD_SCALE = 2;
  const GROUND_TOP = 620 * WORLD_SCALE; // 1240 — top face of the ground band
  for (const lvl of LEVELS) {
    lvl.width *= WORLD_SCALE;
    lvl.endX *= WORLD_SCALE;
    lvl.spawn = { x: lvl.spawn.x * WORLD_SCALE, y: lvl.spawn.y * WORLD_SCALE };
    lvl.platforms = lvl.platforms.map((p) => ({ x: p.x * WORLD_SCALE, y: p.y * WORLD_SCALE, w: p.w * WORLD_SCALE, h: p.h * WORLD_SCALE }));
    lvl.enemies = lvl.enemies.map((e) => ({ ...e, x: e.x * WORLD_SCALE, y: e.y * WORLD_SCALE, patrol: e.patrol ? e.patrol.map((v) => v * WORLD_SCALE) : undefined }));
    lvl.pickups = lvl.pickups.map((p) => ({ ...p, x: p.x * WORLD_SCALE, y: p.y * WORLD_SCALE }));
    // compress floating-platform vertical spread toward the ground (~0.72):
    // jump apex is ~290px, so platforms must sit within reach of each other
    for (const p of lvl.platforms) {
      if (p.h < 120 && !p.decor) {
        p.y = GROUND_TOP - (GROUND_TOP - p.y) * 0.72;
      }
    }
  }

  // solid hay bale obstacles — jumpable cover, placed clear of patrol paths.
  // authored in world (post-scale) coords directly, sitting on the ground.
  const HAY_BALES = {
    0: [560, 3300, 6100],
    1: [1400, 4000, 7100]
  };
  for (const [li, xs] of Object.entries(HAY_BALES)) {
    const lvl = LEVELS[li];
    for (const x of xs) {
      // skip if the spot falls in a ground gap
      const onGround = lvl.platforms.some((p) => p.h >= 120 && x > p.x + 60 && x + 190 < p.x + p.w - 60);
      if (!onGround) continue;
      lvl.platforms.push({ x, y: GROUND_TOP - 140, w: 190, h: 140, decor: 'hay' });
    }
  }""")

# ============ 2. CONTINUOUS GRASS + DARK PITS + INTEGER PLANKS + HAY RENDER ============
old_plat = src[src.index('  function drawPlatforms() {'):src.index('  function drawChicken() {')]
new_plat = '''  function drawPlatforms() {
    const grassImg = SPRITES['grass-strip'];
    const platImg = SPRITES.env2;
    const hayImg = SPRITES.env9;
    // dark pit base: anything not covered by a ground segment reads as a hole
    const groundScreenY = 1240 - camY;
    if (groundScreenY < LOGICAL_H + 100) {
      const pitGrad = ctx.createLinearGradient(0, groundScreenY, 0, groundScreenY + 260);
      pitGrad.addColorStop(0, '#1c1108');
      pitGrad.addColorStop(0.25, '#31200f');
      pitGrad.addColorStop(1, '#4a3120');
      ctx.fillStyle = pitGrad;
      ctx.fillRect(0, groundScreenY, viewW + 2, LOGICAL_H - groundScreenY + 200);
    }
    for (const p of level.platforms) {
      const sx = p.x - camX;
      if (sx + p.w < -80 || sx > viewW + 80) continue;
      const py = p.y - camY;
      if (p.decor === 'hay') {
        // solid hay bale — drawn slightly oversized so it reads as cover
        if (hayImg) {
          const hw = p.h * 1.15 * (hayImg.width / hayImg.height);
          ctx.drawImage(hayImg, sx + p.w / 2 - hw / 2, py - p.h * 0.15, hw, p.h * 1.15);
        } else {
          ctx.fillStyle = '#d8a832';
          ctx.fillRect(sx, py, p.w, p.h);
        }
        continue;
      }
      const isGround = p.h >= 120;
      if (isGround) {
        // continuous dirt body
        ctx.fillStyle = '#5a3d22';
        ctx.fillRect(sx, py, p.w, p.h + 400);
        // subtle texture flecks, deterministic per position
        ctx.fillStyle = 'rgba(0,0,0,0.18)';
        for (let wx = Math.floor(p.x / 110) * 110; wx < p.x + p.w; wx += 110) {
          const dx = wx - camX + ((wx * 7) % 43);
          const dy = py + 90 + ((wx * 13) % 120);
          if (dx > sx - 10 && dx < sx + p.w) ctx.fillRect(dx, dy, 10, 6);
        }
        if (grassImg) {
          // continuous grass strip overlapping tiles so no seams appear
          const tileH = 118;
          const tileW = tileH * (grassImg.width / grassImg.height);
          const step = tileW * 0.86;
          const startX = sx - ((p.x % step) + step) % step;
          for (let x = startX; x < sx + p.w; x += step) {
            ctx.drawImage(grassImg, x, py - tileH * 0.62, tileW, tileH);
          }
        } else {
          ctx.fillStyle = level.grassColor;
          ctx.fillRect(sx, py, p.w, 28);
        }
      } else {
        if (platImg) {
          // integer number of full plank segments — never sliced mid-plank
          const segW = p.h * (platImg.width / platImg.height) * 2.2;
          const n = Math.max(1, Math.round(p.w / segW));
          const fitW = p.w / n;
          const drawH = p.h * 2.4;
          for (let i = 0; i < n; i++) {
            ctx.drawImage(platImg, sx + i * fitW, py - drawH * 0.28, fitW + 0.5, drawH);
          }
        } else {
          ctx.fillStyle = '#a8763e';
          ctx.fillRect(sx, py, p.w, p.h);
        }
      }
    }
  }

'''
src = src.replace(old_plat, new_plat)

# grass-strip must load
sub("'env0', 'env1', 'env2', 'env3', 'env4', 'env5', 'env6', 'env7', 'env8', 'env9',",
    "'env0', 'env1', 'env2', 'env3', 'env4', 'env5', 'env6', 'env7', 'env8', 'env9', 'grass-strip',")

# ============ 3. DECORATIONS: remove big bales, subtler props ============
sub("""    const kinds = levelIndex === 1
      ? ['env3', 'env4', 'env5', 'env4', 'env3', 'env5']
      : ['env7', 'env9', 'env6', 'env8', 'env9', 'env7'];""",
"""    const kinds = levelIndex === 1
      ? ['env3', 'env4', 'env5', 'env4', 'env3', 'env5']
      : ['env7', 'env8', 'env7', 'env8', 'env7', 'env8'];""")

# ============ 4. ENEMY ANIM FIXES ============
# rat: scurry frames when moving, lunge only when very close to the player
sub("""    let frame;
    if (e.dead) frame = 'rat-r1c2';
    else if (Math.abs(e.vx) > e.speed + 20) frame = 'rat-r0c2'; // lunging charge
    else frame = Math.floor(e.walkCycle * 0.55) % 2 === 0 ? 'rat-r1c0' : 'rat-r0c1';""",
"""    let frame;
    const nearPlayer = Math.abs((player.x + player.w / 2) - (e.x + e.w / 2)) < 130;
    if (e.dead) frame = 'rat-r1c2';
    else if (nearPlayer && Math.abs(e.vx) > e.speed + 20) frame = 'rat-r0c2'; // lunge only at arm's reach
    else if (Math.abs(e.vx) > 5) {
      // scurry — alternation rate scales with actual speed so legs match ground speed
      const rate = Math.abs(e.vx) > e.speed + 20 ? 1.4 : 0.7;
      frame = Math.floor(e.walkCycle * rate) % 2 === 0 ? 'rat-r1c0' : 'rat-r1c1';
    } else frame = 'rat-r0c0';""")

# fox: crisper walk cycle with a slight bob so movement reads
sub("""    else if (Math.abs(e.vx) > 5) frame = Math.floor(e.walkCycle * 0.5) % 2 === 0 ? 'fox-r0c0' : 'fox-r0c2';
    else frame = 'fox-r0c1';""",
"""    else if (Math.abs(e.vx) > 5) frame = Math.floor(e.walkCycle * 0.9) % 2 === 0 ? 'fox-r0c0' : 'fox-r0c2';
    else frame = 'fox-r0c1';""")

# fox glint: never draw on a dead fox (telegraph freezes when death interrupts it)
sub("""    // telegraph glint at the muzzle while winding up a shot
    if (e.telegraph > 0 && SPRITES.prop4) {""",
"""    // telegraph glint at the muzzle while winding up a shot
    if (!e.dead && e.telegraph > 0 && SPRITES.prop4) {""")

# reset telegraph on death so the wind-up can never stick
sub("""    if (e.hp <= 0) {
      e.dead = true;
      kills++;""",
"""    if (e.hp <= 0) {
      e.dead = true;
      e.telegraph = 0;
      kills++;""")

# crow flap: slower, more readable wingbeat
sub("else frame = Math.floor(e.bobT * 7) % 2 === 0 ? 'crow-r0c0' : 'crow-r1c0';",
    "else frame = Math.floor(e.bobT * 4.5) % 2 === 0 ? 'crow-r0c0' : 'crow-r1c0';")

# crow corpse: falls out of the sky and rests on the ground
sub("""  function updateEnemy(e, dt) {
    if (e.dead) return;""",
"""  function updateEnemy(e, dt) {
    if (e.dead) {
      // dead crows tumble out of the air instead of floating in place
      if (e.type === 'crow' && !e.corpseRest) {
        e.vy = Math.min((e.vy || 0) + GRAVITY * dt, 1000);
        e.vx = 0;
        moveWithCollisions(e, dt);
        if (e.grounded) e.corpseRest = true;
      }
      return;
    }""")

# ============ 5. HIT-STOP + SCREEN SHAKE ============
sub("""  let camX = 0, camY = 0;
  let kills = 0, runCorn = 0, elapsed = 0;""",
"""  let camX = 0, camY = 0;
  let kills = 0, runCorn = 0, elapsed = 0;
  let hitStop = 0;
  let shakeT = 0, shakeMag = 0, shakeDur = 1;

  function shake(mag, dur) {
    shakeMag = Math.max(shakeMag, mag);
    shakeT = dur;
    shakeDur = dur;
  }""")

# kill impact: hit-stop + shake
sub("""    if (e.hp <= 0) {
      e.dead = true;
      e.telegraph = 0;
      kills++;
      audio.enemyDie();""",
"""    if (e.hp <= 0) {
      e.dead = true;
      e.telegraph = 0;
      kills++;
      hitStop = 0.05; // freeze-frame sells the impact
      shake(7, 0.22);
      audio.enemyDie();""")

# bigger shake for golden explosions, medium when the player is hurt
sub("""          particles.push({ x: b.x + 8, y: b.y + 6, vx: 0, vy: 0, life: 0.45, age: 0, img: 'prop3', size: 190, color: '#ffbf00' });""",
"""          shake(13, 0.35);
          particles.push({ x: b.x + 8, y: b.y + 6, vx: 0, vy: 0, life: 0.45, age: 0, img: 'prop3', size: 190, color: '#ffbf00' });""")

sub("""    player.invincible = 1.2;
    player.vx = (player.x + player.w / 2 < fromX ? -1 : 1) * 520;
    player.vy = -640;
    audio.hurt();""",
"""    player.invincible = 1.2;
    player.vx = (player.x + player.w / 2 < fromX ? -1 : 1) * 520;
    player.vy = -640;
    shake(9, 0.28);
    audio.hurt();""")

# hit-stop freezes simulation; shake decays
sub("""    accumulator += dt;
    while (accumulator >= STEP) {""",
"""    if (hitStop > 0) {
      hitStop -= dt;
      render();
      return;
    }
    if (shakeT > 0) shakeT -= dt;
    accumulator += dt;
    while (accumulator >= STEP) {""")

# apply shake offset in render
sub("""  function render() {
    ctx.save();
    ctx.clearRect(0, 0, viewW + 2, LOGICAL_H);
    drawBackground();""",
"""  function render() {
    ctx.save();
    ctx.clearRect(0, 0, viewW + 2, LOGICAL_H);
    if (shakeT > 0) {
      const s = shakeMag * (shakeT / shakeDur);
      ctx.translate((Math.random() * 2 - 1) * s, (Math.random() * 2 - 1) * s);
    }
    drawBackground();""")

# ============ 6. CORN BANKS IMMEDIATELY (no more losing it on death) ============
sub("""        } else {
          runCorn += 1;
          spawnParticles(p.x + 11, p.y + 11, '#ffd91a', 8, 110);
        }""",
"""        } else {
          runCorn += 1;
          save.corn += 1; // banked instantly — death never steals what you picked up
          persistSave();
          spawnParticles(p.x + 11, p.y + 11, '#ffd91a', 8, 110);
        }""")

# don't double-bank on completion
sub("""    save.unlockedLevel = Math.max(save.unlockedLevel, Math.min(LEVELS.length, levelIndex + 2));
    save.corn += runCorn;
    persistSave();""",
"""    save.unlockedLevel = Math.max(save.unlockedLevel, Math.min(LEVELS.length, levelIndex + 2));
    persistSave();""")

# HUD shows banked corn directly (runCorn already inside save.corn)
sub("    ui.cornCount.textContent = save.corn + runCorn;",
    "    ui.cornCount.textContent = save.corn;")

# death screen copy
sub("    ui.deadStats.textContent = `Kills ${kills}/${level.killTarget} · Corn lost (bank it by finishing!)`;",
    "      ui.deadStats.textContent = `Kills ${kills}/${level.killTarget} · Corn +${runCorn} (safe in the bank)`;")

# ============ 7. IN-GAME CONTROL HINTS ============
sub("""      drawProjectiles();
      if (player) drawChicken();
      drawParticles();
    }
    ctx.restore();
  }""",
"""      drawProjectiles();
      if (player) drawChicken();
      drawParticles();
      drawControlHints();
    }
    ctx.restore();
  }

  // fading control prompts for the first seconds of a level — the game
  // should never make players guess how to shoot
  function drawControlHints() {
    if (mode !== 'playing' || elapsed > 6.5) return;
    const alpha = elapsed > 5.5 ? (6.5 - elapsed) : 1;
    ctx.save();
    ctx.globalAlpha = alpha;
    const lines = IS_TOUCH
      ? ['<  >  move', 'UP — jump, again mid-air for double jump', 'FIRE — shoot']
      : ['Move:  \\u2190 \\u2192  or  A D', 'Jump:  Space  (again mid-air = double jump)', 'Shoot:  X  or  K'];
    ctx.font = '600 26px system-ui';
    ctx.textAlign = 'center';
    const w = 620;
    const x = viewW / 2;
    const y = LOGICAL_H - 190;
    ctx.fillStyle = 'rgba(15, 18, 35, 0.78)';
    ctx.beginPath();
    ctx.roundRect(x - w / 2, y - 36, w, 118, 16);
    ctx.fill();
    ctx.fillStyle = '#ffe9a8';
    lines.forEach((line, i) => ctx.fillText(line, x, y + i * 34));
    ctx.restore();
  }""")

open('game.js', 'w', encoding='utf-8').write(src)
print('patched game.js ok')
