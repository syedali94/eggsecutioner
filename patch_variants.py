import io

src = io.open('game.js', encoding='utf-8').read()

# ---- 1. load variant sprites ----
old = "    'crow-r0c0', 'crow-r0c1', 'crow-r1c0', 'crow-r1c1', 'crow-r1c2',"
new = """    'crow-r0c0', 'crow-r0c1', 'crow-r1c0', 'crow-r1c1', 'crow-r1c2',
    'ratx-r0c0', 'ratx-r0c1', 'ratx-r0c2', 'ratx-r1c0', 'ratx-r1c1', 'ratx-r1c2',
    'foxx-r0c0', 'foxx-r0c1', 'foxx-r0c2', 'foxx-r1c0', 'foxx-r1c1', 'foxx-r1c2',
    'crowx-r0c0', 'crowx-r0c1', 'crowx-r1c0', 'crowx-r1c1', 'crowx-r1c2',"""
assert src.count(old) == 1, 'sprite list'
src = src.replace(old, new)

# ---- 2. factories ----
old = """    if (def.type === 'rat') {
      return Object.assign(base, { w: 80, h: 60, hp: Math.ceil(2 * scaling.hpMul), speed: 140, chargeSpeed: 640, damage: Math.round(12 * scaling.dmgMul), recoil: 0, rstate: 'patrol', rtimer: 0 });
    }"""
new = """    if (def.type === 'rat') {
      return Object.assign(base, { w: 80, h: 60, hp: Math.ceil(2 * scaling.hpMul), speed: 140, chargeSpeed: 640, damage: Math.round(12 * scaling.dmgMul), recoil: 0, rstate: 'patrol', rtimer: 0 });
    }
    if (def.type === 'ratx') {
      // armored rat: double hp, immune to stomps, slower but relentless burst
      return Object.assign(base, { w: 84, h: 62, hp: Math.ceil(4 * scaling.hpMul), speed: 130, chargeSpeed: 500, damage: Math.round(14 * scaling.dmgMul), recoil: 0, rstate: 'patrol', rtimer: 0, armored: true });
    }
    if (def.type === 'crowx') {
      // kamikaze crow: 1 hp, fast steep dive, explodes on contact
      return Object.assign(base, {
        w: 84, h: 68, hp: 1, speed: 190, damage: Math.round(22 * scaling.dmgMul),
        homeY: def.y, state: 'patrol', diveVX: 0, diveVY: 0, bobT: Math.random() * 6, kamikaze: true
      });
    }
    if (def.type === 'foxx') {
      // shield fox: frontal shots clang off the riot shield — flank or stomp it
      return Object.assign(base, { w: 96, h: 112, hp: Math.ceil(4 * scaling.hpMul), speed: 80, damage: Math.round(10 * scaling.dmgMul), bulletDamage: Math.round(16 * scaling.dmgMul), recoil: 0, shielded: true });
    }"""
assert src.count(old) == 1, 'variant factories'
src = src.replace(old, new)

# ---- 3. behavior: ratx uses rat brain, crowx uses crow brain, foxx uses fox brain ----
src = src.replace("} else if (e.type === 'rat') {\n      // burst-charge cycle", "} else if (e.type === 'rat' || e.type === 'ratx') {\n      // burst-charge cycle", 1)
src = src.replace("    } else if (e.type === 'crow') {\n      e.bobT += dt;", "    } else if (e.type === 'crow' || e.type === 'crowx') {\n      e.bobT += dt;", 1)
src = src.replace("    } else if (e.type === 'fox') {\n      // fox soldier: slow patrol, stops to shoot", "    } else if (e.type === 'fox' || e.type === 'foxx') {\n      // fox soldier: slow patrol, stops to shoot", 1)

# ---- 4. kamikaze crow: faster dive + explode on contact ----
old = """        if (!player.dead && Math.abs(dx) < 680 && player.y > e.y + 120 && player.grounded) {
          e.state = 'squawk';
          e.stateT = 0.6;
          audio.blip(950, 0.12, 'square', 0.07, 250);
        }"""
new = """        if (!player.dead && Math.abs(dx) < 680 && player.y > e.y + 120 && player.grounded) {
          e.state = 'squawk';
          e.stateT = e.kamikaze ? 0.35 : 0.6;
          audio.blip(950, 0.12, 'square', 0.07, 250);
        }"""
assert src.count(old) == 1, 'squawk timing'
src = src.replace(old, new)

old = """        if (e.stateT <= 0) {
          e.state = 'dive';
          const dist = Math.max(60, Math.abs(dx));
          e.diveVX = (dx / dist) * 460;
          e.diveVY = 600;
          audio.blip(700, 0.15, 'square', 0.05, 300);
        }"""
new = """        if (e.stateT <= 0) {
          e.state = 'dive';
          const dist = Math.max(60, Math.abs(dx));
          const diveSpeed = e.kamikaze ? 620 : 460;
          e.diveVX = (dx / dist) * diveSpeed;
          e.diveVY = e.kamikaze ? 720 : 600;
          audio.blip(700, 0.15, 'square', 0.05, 300);
        }"""
assert src.count(old) == 1, 'dive speed'
src = src.replace(old, new)

# crow contact: kamikaze detonates
old = """      if (!player.dead && overlaps(player, e)) {
        const playerFeet = player.y + player.h;
        const stomping = player.vy > 240 && playerFeet - e.y < e.h * 0.55;
        if (stomping) {
          hitEnemy(e, { damage: 2, x: player.x, y: playerFeet });
          player.vy = -880;
          player.jumps = 1;
          audio.blip(500, 0.1, 'square', 0.09, 200);
        } else {
          damagePlayer(e.damage, e.x + e.w / 2);
          // crows retreat upward after a hit instead of sticking
          e.state = 'return';
        }
      }"""
new = """      if (!player.dead && overlaps(player, e)) {
        const playerFeet = player.y + player.h;
        const stomping = player.vy > 240 && playerFeet - e.y < e.h * 0.55;
        if (e.kamikaze && !stomping) {
          // dynamite strapped crow detonates on contact — heavy damage, dies in the blast
          damagePlayer(e.damage, e.x + e.w / 2);
          shake(10, 0.3);
          spawnParticles(e.x + e.w / 2, e.y + e.h / 2, '#ff9a3d', 18, 260);
          spawnParticles(e.x + e.w / 2, e.y + e.h / 2, '#ff4a2a', 10, 180);
          audio.blip(150, 0.3, 'sawtooth', 0.14, -120);
          hitEnemy(e, { damage: 999, x: e.x, y: e.y });
        } else if (stomping) {
          hitEnemy(e, { damage: 2, x: player.x, y: playerFeet });
          player.vy = -880;
          player.jumps = 1;
          audio.blip(500, 0.1, 'square', 0.09, 200);
        } else {
          damagePlayer(e.damage, e.x + e.w / 2);
          // crows retreat upward after a hit instead of sticking
          e.state = 'return';
        }
      }"""
assert src.count(old) == 1, 'crow contact'
src = src.replace(old, new)

# ---- 5. armored rat stomp immunity: clang bounce, no damage ----
old = """      const stomping = e.type !== 'boss' && player.vy > 240 && playerFeet - e.y < e.h * 0.55;
      if (stomping) {
        hitEnemy(e, { damage: 2, x: player.x, y: playerFeet });
        player.vy = -880; // bounce"""
new = """      const stomping = e.type !== 'boss' && player.vy > 240 && playerFeet - e.y < e.h * 0.55;
      if (stomping && e.armored) {
        // clang! armor shrugs off stomps — bounce away without damage
        player.vy = -880;
        player.jumps = 1;
        audio.blip(1200, 0.08, 'square', 0.08, 0);
        spawnParticles(eCX, e.y, '#c8c8d4', 6, 130);
      } else if (stomping) {
        hitEnemy(e, { damage: 2, x: player.x, y: playerFeet });
        player.vy = -880; // bounce"""
assert src.count(old) == 1, 'armored stomp'
src = src.replace(old, new)

# ---- 6. shield fox: frontal bullets deflect ----
old = """        for (const e of enemies) {
          if (e.dead || !overlaps(b, e)) continue;
          if (b.pierce) {"""
new = """        for (const e of enemies) {
          if (e.dead || !overlaps(b, e)) continue;
          // riot shield: shots hitting the fox's front clang off uselessly
          if (e.shielded && Math.sign(b.vx) === -e.dir) {
            spawnParticles(b.x, b.y, '#a8c8e8', 7, 150);
            audio.blip(1300, 0.06, 'square', 0.06, 0);
            hitSomething = true;
            break;
          }
          if (b.pierce) {"""
assert src.count(old) == 1, 'shield block'
src = src.replace(old, new)

# ---- 7. draw functions use per-variant sprite prefixes ----
old = """    let frame;
    const nearPlayer = Math.abs((player.x + player.w / 2) - (e.x + e.w / 2)) < 130;
    if (e.dead) frame = 'rat-r1c2';
    else if (nearPlayer && Math.abs(e.vx) > e.speed + 20) frame = 'rat-r0c2'; // lunge only at arm's reach
    else if (Math.abs(e.vx) > 5) {
      // scurry — alternation rate scales with actual speed so legs match ground speed
      const rate = Math.abs(e.vx) > e.speed + 20 ? 1.4 : 0.7;
      frame = Math.floor(e.walkCycle * rate) % 2 === 0 ? 'rat-r1c0' : 'rat-r1c1';
    } else frame = 'rat-r0c0';"""
new = """    const P = e.type === 'ratx' ? 'ratx' : 'rat';
    let frame;
    const nearPlayer = Math.abs((player.x + player.w / 2) - (e.x + e.w / 2)) < 130;
    if (e.dead) frame = P + '-r1c2';
    else if (nearPlayer && Math.abs(e.vx) > e.speed + 20) frame = P + '-r0c2'; // lunge only at arm's reach
    else if (Math.abs(e.vx) > 5) {
      // scurry — alternation rate scales with actual speed so legs match ground speed
      const rate = Math.abs(e.vx) > e.speed + 20 ? 1.4 : 0.7;
      frame = Math.floor(e.walkCycle * rate) % 2 === 0 ? P + '-r1c0' : P + '-r1c1';
    } else frame = P + '-r0c0';"""
assert src.count(old) == 1, 'rat draw'
src = src.replace(old, new)

old = """    let frame;
    if (e.dead) frame = 'fox-r1c2';
    else if (e.flash > 0) frame = 'fox-r1c1'; // flinch
    else if (e.telegraph > 0 || e.fireCooldown < 0.5) frame = 'fox-r1c0'; // aiming/shooting
    else if (Math.abs(e.vx) > 5) frame = Math.floor(e.walkCycle * 0.9) % 2 === 0 ? 'fox-r0c0' : 'fox-r0c2';
    else frame = 'fox-r0c1';"""
new = """    const P = e.type === 'foxx' ? 'foxx' : 'fox';
    let frame;
    if (e.dead) frame = P + '-r1c2';
    else if (e.flash > 0) frame = P + '-r1c1'; // flinch
    else if (e.telegraph > 0 || e.fireCooldown < 0.5) frame = P + '-r1c0'; // aiming/shooting
    else if (Math.abs(e.vx) > 5) frame = Math.floor(e.walkCycle * 0.9) % 2 === 0 ? P + '-r0c0' : P + '-r0c2';
    else frame = P + '-r0c1';"""
assert src.count(old) == 1, 'fox draw'
src = src.replace(old, new)

old = """    let frame;
    if (e.dead) frame = 'crow-r1c2';
    else if (e.state === 'dive') frame = 'crow-r1c1';
    else frame = Math.floor(e.bobT * 5) % 2 === 0 ? 'crow-r0c0' : 'crow-r0c1';"""
new = """    const P = e.type === 'crowx' ? 'crowx' : 'crow';
    let frame;
    if (e.dead) frame = P + '-r1c2';
    else if (e.state === 'dive') frame = P + '-r1c1';
    else frame = Math.floor(e.bobT * 5) % 2 === 0 ? P + '-r0c0' : P + '-r0c1';"""
assert src.count(old) == 1, 'crow draw'
src = src.replace(old, new)

# draw dispatch covers variants
old = """        if (e.type === 'rat') drawRat(e);
        else if (e.type === 'crow') drawCrow(e);
        else if (e.type === 'boss') drawBoss(e);
        else drawFox(e);"""
new = """        if (e.type === 'rat' || e.type === 'ratx') drawRat(e);
        else if (e.type === 'crow' || e.type === 'crowx') drawCrow(e);
        else if (e.type === 'boss') drawBoss(e);
        else drawFox(e);"""
assert src.count(old) == 1, 'dispatch'
src = src.replace(old, new)

# ---- 8. seed variants into levels 2 and 3 ----
# level 2: one crow becomes kamikaze (the later one)
old = "        { type: 'crow', x: 2750, y: 180, patrol: [2600, 2900] },"
new = "        { type: 'crowx', x: 2750, y: 180, patrol: [2600, 2900] },"
assert src.count(old) == 1, 'l2 crowx'
src = src.replace(old, new)

# level 3: second rat -> armored, last fox -> shield, second crow -> kamikaze
old = "        { type: 'rat', x: 2680, y: 410, patrol: [2620, 2820] },"
new = "        { type: 'ratx', x: 2680, y: 410, patrol: [2620, 2820] },"
assert src.count(old) == 1, 'l3 ratx'
src = src.replace(old, new)

old = "        { type: 'crow', x: 2980, y: 180, patrol: [2830, 3180] },"
new = "        { type: 'crowx', x: 2980, y: 180, patrol: [2830, 3180] },"
assert src.count(old) == 1, 'l3 crowx'
src = src.replace(old, new)

old = "        { type: 'fox', x: 3350, y: 410, patrol: [3290, 3470] },"
new = "        { type: 'foxx', x: 3350, y: 410, patrol: [3290, 3470] },"
assert src.count(old) == 1, 'l3 foxx'
src = src.replace(old, new)

io.open('game.js', 'w', encoding='utf-8').write(src)
print('variants wired')
