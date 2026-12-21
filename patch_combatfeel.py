import io

src = io.open('game.js', encoding='utf-8').read()

# ============ 1. AIM ASSIST: gentle vertical snap toward targets in a forward cone ============
old = """      const bx = player.facing > 0 ? player.x + player.w - 8 : player.x + 8 - 44;
      const by = player.y + 40;
      for (let s = 0; s < weapon.spread; s++) {
        bullets.push({
          x: bx, y: by + (s - (weapon.spread - 1) / 2) * 24,
          w: 32, h: 24, vx: weapon.speed * player.facing, damage: weapon.damage,
          weapon: save.equipped, spin: 0,
          pierce: Boolean(weapon.pierce), blast: weapon.blast || 0,
          size: weapon.size || 1, tint: weapon.tint || null, hitSet: null
        });
      }"""
new = """      const bx = player.facing > 0 ? player.x + player.w - 8 : player.x + 8 - 44;
      const by = player.y + 40;
      // aim assist: gentle vertical snap toward the nearest living enemy in a
      // forward cone — flat-horizontal shooting stays the baseline, but shots
      // angle up/down enough to matter on mobile
      let assistVy = 0;
      {
        let bestD = 1e9, bestEdy = 0, bestT = 0;
        for (const e of enemies) {
          if (e.dead) continue;
          const edx = (e.x + e.w / 2) - (player.x + player.w / 2);
          if (Math.sign(edx) !== player.facing || Math.abs(edx) > 660 || Math.abs(edx) < 40) continue;
          const edy = (e.y + e.h * 0.55) - (by + 12);
          if (Math.abs(edy) > 200) continue;
          if (Math.abs(edx) < bestD) { bestD = Math.abs(edx); bestEdy = edy; bestT = Math.abs(edx) / weapon.speed; }
        }
        if (bestD < 1e9) {
          assistVy = bestEdy / Math.max(bestT, 0.06);
          const cap = weapon.speed * 0.45;
          assistVy = Math.max(-cap, Math.min(cap, assistVy));
        }
      }
      for (let s = 0; s < weapon.spread; s++) {
        bullets.push({
          x: bx, y: by + (s - (weapon.spread - 1) / 2) * 24,
          w: 32, h: 24, vx: weapon.speed * player.facing, vy: assistVy, damage: weapon.damage,
          weapon: save.equipped, spin: 0,
          pierce: Boolean(weapon.pierce), blast: weapon.blast || 0,
          size: weapon.size || 1, tint: weapon.tint || null, hitSet: null
        });
      }
      // ejected casing flipping backward — pure arcade texture
      particles.push({
        x: bx, y: by + 6, vx: -player.facing * (120 + Math.random() * 80), vy: -260 - Math.random() * 80,
        life: 0.7, age: 0, color: '#d8a832', size: 7, grav: 1400
      });"""
assert src.count(old) == 1, 'fire block'
src = src.replace(old, new)

# apply bullet vy + gravity-enabled particles
old = """    for (const b of bullets) {
      b.x += b.vx * dt;
      b.spin += dt * 12;"""
new = """    for (const b of bullets) {
      b.x += b.vx * dt;
      if (b.vy) b.y += b.vy * dt;
      b.spin += dt * 12;"""
assert src.count(old) == 1, 'bullet motion'
src = src.replace(old, new)

# particle gravity support — find particle update
import re
m = re.search(r"for \(const p of particles\) \{\s*\n\s*p\.age \+= dt;", src)
if m:
    old = m.group(0)
    new = old.replace("p.age += dt;", "p.age += dt;\n      if (p.grav) p.vy += p.grav * dt;")
    src = src.replace(old, new, 1)
    print('particle gravity added')
else:
    # try looser match
    m2 = re.search(r"(for \(const p of particles\) \{[^}]{0,200})", src)
    print('particle loop head:', (m2.group(1)[:150] if m2 else 'NOT FOUND'))

# ============ 2. WEAPON CYCLE: Q key + touch button ============
old = "    KeyX: 'shoot', KeyK: 'shoot', KeyJ: 'shoot'\n  };"
new = "    KeyX: 'shoot', KeyK: 'shoot', KeyJ: 'shoot',\n    KeyQ: 'weapon', KeyE: 'weapon'\n  };"
assert src.count(old) == 1, 'keymap'
src = src.replace(old, new)

old = """    if (action === 'jump') { if (!e.repeat) pressJump(); }
    else if (action === 'shoot') {"""
new = """    if (action === 'jump') { if (!e.repeat) pressJump(); }
    else if (action === 'weapon') { if (!e.repeat) cycleWeapon(); }
    else if (action === 'shoot') {"""
assert src.count(old) == 1, 'keydown'
src = src.replace(old, new)

# cycleWeapon function — place before bindTouchButton
old = "  function bindTouchButton(id, onDown, onUp) {"
new = """  // rotate through owned weapons mid-level — the armory shouldn't be menu-only
  function cycleWeapon() {
    if (!save.weapons || save.weapons.length < 2) return;
    const i = save.weapons.indexOf(save.equipped);
    save.equipped = save.weapons[(i + 1) % save.weapons.length];
    updateHud();
    audio.pickup();
    spawnParticles(player.x + player.w / 2, player.y + 20, '#a8e8ff', 6, 120);
  }

  function bindTouchButton(id, onDown, onUp) {"""
assert src.count(old) == 1, 'bind anchor'
src = src.replace(old, new)

# touch weapon button binding — after the shoot binding
old = "  bindTouchButton('touchShoot', () => { input.shootEdgeT = 0.25; input.shoot = true; }, () => { input.shoot = false; });"
new = """  bindTouchButton('touchShoot', () => { input.shootEdgeT = 0.25; input.shoot = true; }, () => { input.shoot = false; });
  bindTouchButton('touchWeapon', cycleWeapon, () => {});"""
assert src.count(old) == 1, 'shoot binding'
src = src.replace(old, new)

# ============ 3. SQUASH & STRETCH ============
# track landing/takeoff impulses in player update: hook into jump + landing
old = """      if (canGroundJump) {
        player.vy = JUMP_VEL;
        player.jumps = 1;
        player.coyote = 0;
        input.jumpBuffer = 0;
        audio.jump();
        spawnParticles(player.x + player.w / 2, player.y + player.h, '#d8c8a8', 5, 90);
      } else if (canDoubleJump) {"""
new = """      if (canGroundJump) {
        player.vy = JUMP_VEL;
        player.jumps = 1;
        player.coyote = 0;
        input.jumpBuffer = 0;
        player.stretch = 1; // takeoff stretch
        audio.jump();
        spawnParticles(player.x + player.w / 2, player.y + player.h, '#d8c8a8', 5, 90);
      } else if (canDoubleJump) {"""
assert src.count(old) == 1, 'jump hook'
src = src.replace(old, new)

# landing squash: find where grounded transitions happen — search the collision resolution
m = re.search(r"player\.grounded = true;", src)
print('grounded assignment count:', len(re.findall(r"player\.grounded = true", src)))

# simpler: detect landing in updatePlayer by comparing previous grounded state
old = """  function updatePlayer(dt) {
    const weapon = WEAPONS[save.equipped] || WEAPONS.egg;"""
new = """  function updatePlayer(dt) {
    const weapon = WEAPONS[save.equipped] || WEAPONS.egg;
    const wasAirborne = !player.grounded;"""
assert src.count(old) == 1, 'updatePlayer head'
src = src.replace(old, new)

# after physics, at end of updatePlayer (before closing) detect landing
# find the end: the muzzle decrement is near the end of the shooting block in updatePlayer... actually
# landing check right after moveWithCollisions for the player — locate it
m = re.search(r"(moveWithCollisions\(player, dt\);)", src)
if m:
    old = m.group(1)
    new = """moveWithCollisions(player, dt);
    // landing squash: touched ground while falling fast
    if (wasAirborne && player.grounded) {
      if (player.vyLand > 500) {
        player.squash = 1;
        spawnParticles(player.x + player.w / 2, player.y + player.h, '#d8c8a8', 4, 80);
      }
    }
    player.vyLand = player.vy;"""
    src = src.replace(old, new, 1)
    print('landing squash hooked')
else:
    print('WARN: player collision call not found')

# decay + apply in drawChicken
old = """  function drawChicken() {
    if (player.invincible > 0 && player.invincible < 0.8 && Math.floor(player.invincible * 12) % 2 === 0) return; // blink (post-hurt)
    const cx = player.x - camX + player.w / 2;
    const bottomY = player.y - camY + player.h;
    const H = player.h * 1.18;"""
new = """  function drawChicken() {
    if (player.invincible > 0 && player.invincible < 0.8 && Math.floor(player.invincible * 12) % 2 === 0) return; // blink (post-hurt)
    // squash & stretch impulses decay fast — they only read for a few frames
    player.stretch = Math.max(0, (player.stretch || 0) - 0.055);
    player.squash = Math.max(0, (player.squash || 0) - 0.075);
    const cx = player.x - camX + player.w / 2;
    const bottomY = player.y - camY + player.h;
    const H = player.h * 1.18 * (1 + (player.stretch || 0) * 0.16 - (player.squash || 0) * 0.18);"""
assert src.count(old) == 1, 'drawChicken head'
src = src.replace(old, new)

# ============ 4. COMBO METER ============
# state + kill hook
old = """  function hitEnemy(e, bullet) {
    e.hp -= bullet.damage;
    e.flash = 0.12;
    spawnParticles(bullet.x, bullet.y, '#ffe9a8', 5, 110);
    if (e.hp <= 0) {
      e.dead = true;
      e.telegraph = 0;
      kills++;
      hitStop = 0.05; // freeze-frame sells the impact
      shake(7, 0.22);
      audio.enemyDie();"""
new = """  function hitEnemy(e, bullet) {
    e.hp -= bullet.damage;
    e.flash = 0.12;
    spawnParticles(bullet.x, bullet.y, '#ffe9a8', 5, 110);
    if (e.hp <= 0) {
      e.dead = true;
      e.telegraph = 0;
      kills++;
      // combo chain: kills within 4s of each other build a multiplier
      combo = comboT > 0 ? combo + 1 : 1;
      comboT = 4;
      hitStop = 0.05; // freeze-frame sells the impact
      shake(7, 0.22);
      audio.enemyDie();
      if (combo >= 3) {
        // hot streaks literally rain corn
        pickups.push({ type: 'corn', x: e.x + e.w / 2 + 30, y: e.y - 10, taken: false, bob: 0 });
      }"""
assert src.count(old) == 1, 'combo kill hook'
src = src.replace(old, new)

# combo state vars — add near other state (kills declaration)
m = re.search(r"let kills = 0;", src)
if m:
    src = src.replace("let kills = 0;", "let kills = 0;\n  let combo = 0, comboT = 0;", 1)
    print('combo state added')
else:
    print('WARN kills decl not found, searching…', 'kills' in src)

# decay in main update + reset on level load + draw indicator
old = "  function loadLevel(index) {\n    levelIndex = index;"
new = "  function loadLevel(index) {\n    combo = 0; comboT = 0;\n    levelIndex = index;"
assert src.count(old) == 1, 'loadLevel reset'
src = src.replace(old, new)

# combo display: draw near HUD top-center when active — hook into drawCoopLockedHint area
old = "  function drawCoopLockedHint() {"
new = """  function drawComboMeter() {
    if (mode !== 'playing' || combo < 2) return;
    ctx.save();
    ctx.font = '800 34px system-ui';
    ctx.textAlign = 'center';
    ctx.fillStyle = combo >= 4 ? '#ffbf00' : '#ffe9a8';
    ctx.strokeStyle = 'rgba(15, 18, 35, 0.85)';
    ctx.lineWidth = 6;
    const label = 'COMBO x' + combo;
    ctx.strokeText(label, viewW / 2, 108);
    ctx.fillText(label, viewW / 2, 108);
    // draining timer bar under the label
    ctx.fillStyle = 'rgba(15, 18, 35, 0.6)';
    ctx.fillRect(viewW / 2 - 70, 118, 140, 8);
    ctx.fillStyle = '#ffbf00';
    ctx.fillRect(viewW / 2 - 70, 118, 140 * (comboT / 4), 8);
    ctx.restore();
  }

  function drawCoopLockedHint() {"""
assert src.count(old) == 1, 'combo draw'
src = src.replace(old, new)

old = "      drawCoopLockedHint();"
new = "      drawCoopLockedHint();\n      drawComboMeter();"
assert src.count(old) == 1, 'combo draw call'
src = src.replace(old, new)

# comboT decay — piggyback on the hitStop/shake update area; find elapsed update in the loop
m = re.search(r"elapsed \+= dt;", src)
if m:
    src = src.replace("elapsed += dt;", "elapsed += dt;\n      comboT = Math.max(0, comboT - dt);", 1)
    print('combo decay added')
else:
    print('WARN: elapsed increment not found — combo never decays')

io.open('game.js', 'w', encoding='utf-8').write(src)
print('combat-feel patch written')
