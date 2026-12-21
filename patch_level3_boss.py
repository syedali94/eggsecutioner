import io

src = io.open('game.js', encoding='utf-8').read()

# ============ 1. LEVEL 3 DATA — replace the stub ============
old = """    {
      name: 'The Fox Den',
      width: 4200,
      locked: true,
      sky: ['#232338', '#3c3c5c'],
      groundColor: '#3a3a46',
      grassColor: '#55556a',
      spawn: { x: 80, y: 400 },
      killTarget: 12,
      platforms: [{ x: 0, y: 620, w: 4200, h: 100 }],
      enemies: [],
      pickups: [],
      endX: 4080
    }"""
new = """    {
      name: 'The Fox Den',
      width: 4400,
      sky: ['#1c1c2e', '#38384e'],
      groundColor: '#34343f',
      grassColor: '#4e4e62',
      spawn: { x: 80, y: 400 },
      killTarget: 11, // 10 syndicate guards + the General's tank
      platforms: [
        { x: 0, y: 620, w: 1150, h: 100 },      // ground with two pits
        { x: 1260, y: 620, w: 1150, h: 100 },
        { x: 2520, y: 620, w: 1880, h: 100 },   // long run into the boss arena
        { x: 420, y: 470, w: 200, h: 24 },
        { x: 760, y: 380, w: 190, h: 24 },
        { x: 1350, y: 460, w: 210, h: 24 },
        { x: 1700, y: 370, w: 180, h: 24 },
        { x: 2050, y: 470, w: 200, h: 24 },
        { x: 2620, y: 460, w: 210, h: 24 },
        { x: 2950, y: 370, w: 180, h: 24 },
        { x: 3280, y: 470, w: 200, h: 24 },
        { x: 3700, y: 420, w: 220, h: 24 }      // arena perch — jump spot over shells
      ],
      enemies: [
        { type: 'rat', x: 500, y: 420, patrol: [430, 640] },
        { type: 'fox', x: 820, y: 320, patrol: [770, 940] },
        { type: 'crow', x: 1150, y: 200, patrol: [1000, 1350] },
        { type: 'fox', x: 1420, y: 400, patrol: [1360, 1560] },
        { type: 'rat', x: 1760, y: 320, patrol: [1710, 1880] },
        { type: 'fox', x: 2120, y: 410, patrol: [2060, 2240] },
        { type: 'rat', x: 2680, y: 410, patrol: [2620, 2820] },
        { type: 'crow', x: 2980, y: 180, patrol: [2830, 3180] },
        { type: 'fox', x: 3020, y: 310, patrol: [2960, 3130] },
        { type: 'fox', x: 3350, y: 410, patrol: [3290, 3470] },
        { type: 'boss', x: 3950, y: 390, patrol: [3620, 4230] }
      ],
      pickups: [
        { type: 'heart', x: 780, y: 330 },
        { type: 'heart', x: 2960, y: 320 },
        { type: 'heart', x: 3560, y: 560 },      // breather before the arena
        { type: 'corn', x: 450, y: 430 }, { type: 'corn', x: 530, y: 430 },
        { type: 'corn', x: 1380, y: 420 }, { type: 'corn', x: 1460, y: 420 },
        { type: 'corn', x: 1730, y: 330 }, { type: 'corn', x: 1810, y: 330 },
        { type: 'corn', x: 2080, y: 430 }, { type: 'corn', x: 2160, y: 430 },
        { type: 'corn', x: 2650, y: 420 }, { type: 'corn', x: 2730, y: 420 },
        { type: 'corn', x: 3310, y: 430 }, { type: 'corn', x: 3390, y: 430 },
        { type: 'corn', x: 700, y: 580 }, { type: 'corn', x: 1900, y: 580 },
        { type: 'corn', x: 2900, y: 580 }
      ],
      endX: 4280
    }"""
assert src.count(old) == 1, 'level 3 stub'
src = src.replace(old, new)

# ============ 2. BOSS FACTORY ============
old = """    return Object.assign(base, { w: 92, h: 112, hp: Math.ceil(4 * scaling.hpMul), speed: 90, damage: Math.round(10 * scaling.dmgMul), bulletDamage: Math.round(16 * scaling.dmgMul), recoil: 0 });
  }"""
new = """    if (def.type === 'boss') {
      // the Fox Syndicate General's tank — hp is fixed, not scaled: weapon
      // upgrades are the player's answer to it
      return Object.assign(base, {
        w: 300, h: 230, hp: 34, maxHp: 34, speed: 110, damage: 20, bulletDamage: 18,
        recoil: 0, state: 'drive', stateT: 0, fireTimer: 2.2, awake: false, ramCooldown: 4
      });
    }
    return Object.assign(base, { w: 92, h: 112, hp: Math.ceil(4 * scaling.hpMul), speed: 90, damage: Math.round(10 * scaling.dmgMul), bulletDamage: Math.round(16 * scaling.dmgMul), recoil: 0 });
  }"""
assert src.count(old) == 1, 'factory tail'
src = src.replace(old, new)

# ============ 3. BOSS BEHAVIOR — insert before the crow branch ============
old = """    if (e.type === 'crow') {
      e.bobT += dt;"""
new = """    if (e.type === 'boss') {
      // activation: sleeps until the player steps into the arena approach
      if (!e.awake && Math.abs(dx) < 1000 && !player.dead) {
        e.awake = true;
        audio.blip(140, 0.5, 'sawtooth', 0.12, -60);
        shake(8, 0.4);
      }
      if (e.awake && !player.dead) {
        const frac = e.hp / e.maxHp;
        const phase = frac <= 0.33 ? 3 : frac <= 0.66 ? 2 : 1;
        e.stateT -= dt;
        e.ramCooldown -= dt;

        if (e.state === 'drive') {
          // trundle toward the player, staying inside the arena bounds
          const want = Math.sign(dx) * e.speed * (phase === 3 ? 1.5 : 1);
          e.vx = want;
          if (e.x < e.patrol[0]) e.vx = Math.abs(e.vx);
          if (e.x + e.w > e.patrol[1]) e.vx = -Math.abs(e.vx);
          e.dir = dx > 0 ? 1 : -1;
          e.fireTimer -= dt;
          if (e.fireTimer <= 0) {
            e.state = 'telegraph';
            e.stateT = 0.7;
            e.vx = 0;
          } else if (phase === 3 && e.ramCooldown <= 0 && Math.abs(dx) > 300) {
            e.state = 'ramwindup';
            e.stateT = 0.55;
            e.vx = 0;
          }
        } else if (e.state === 'telegraph') {
          e.vx = 0;
          if (e.stateT <= 0) {
            // cannon volley — count and spread scale with phase
            const dir = dx > 0 ? 1 : -1;
            const shells = phase === 3 ? 3 : phase === 2 ? 2 : 1;
            for (let i = 0; i < shells; i++) {
              enemyBullets.push({
                x: eCX + dir * 130 - 20, y: e.y + 70, w: 40, h: 28,
                vx: dir * (430 + i * 90), vy: -260 - i * 60, grav: 900,
                damage: e.bulletDamage, glow: Math.random() * 4, shell: true
              });
            }
            audio.blip(120, 0.3, 'sawtooth', 0.14, -100);
            shake(6, 0.2);
            spawnParticles(eCX + dir * 140, e.y + 80, '#ffb35a', 10, 200);
            e.state = 'drive';
            e.fireTimer = (phase === 3 ? 1.6 : 2.4) + Math.random() * 0.6;
          }
        } else if (e.state === 'ramwindup') {
          e.vx = 0;
          e.dir = dx > 0 ? 1 : -1;
          if (e.stateT <= 0) {
            e.state = 'ram';
            e.stateT = 0.85;
            audio.blip(90, 0.4, 'sawtooth', 0.12, 60);
          }
        } else if (e.state === 'ram') {
          // fast dash across the arena — jump it or eat 20 damage
          e.vx = e.dir * 700;
          if (e.x < e.patrol[0] || e.x + e.w > e.patrol[1] || e.stateT <= 0) {
            e.state = 'drive';
            e.ramCooldown = 5 + Math.random() * 2;
            e.vx = 0;
          }
        }
      } else {
        e.vx = 0;
      }
    } else if (e.type === 'crow') {
      e.bobT += dt;"""
assert src.count(old) == 1, 'crow anchor'
src = src.replace(old, new)

# ============ 4. shell gravity in enemy bullet update ============
old = """    for (const b of enemyBullets) {
      b.x += b.vx * dt;
      b.glow += dt * 8;"""
new = """    for (const b of enemyBullets) {
      b.x += b.vx * dt;
      if (b.grav) {
        b.vy += b.grav * dt;
        b.y += b.vy * dt;
      }
      b.glow += dt * 8;"""
assert src.count(old) == 1, 'enemybullet motion'
src = src.replace(old, new)

# ============ 5. no stomping a tank ============
old = "      const stomping = player.vy > 240 && playerFeet - e.y < e.h * 0.55;\n      if (stomping) {\n        hitEnemy(e, { damage: 2, x: player.x, y: playerFeet });\n        player.vy = -880; // bounce"
new = "      const stomping = e.type !== 'boss' && player.vy > 240 && playerFeet - e.y < e.h * 0.55;\n      if (stomping) {\n        hitEnemy(e, { damage: 2, x: player.x, y: playerFeet });\n        player.vy = -880; // bounce"
assert src.count(old) == 1, 'stomp block'
src = src.replace(old, new)

# ============ 6. boss death juice ============
old = """      spawnParticles(e.x + e.w / 2, e.y + e.h / 2, e.type === 'rat' ? '#9a8a7a' : '#ff8c3a', 16, 220);
      // corn drop
      if (Math.random() < 0.45) {
        pickups.push({ type: 'corn', x: e.x + e.w / 2 - 10, y: e.y, taken: false, bob: 0 });
      }"""
new = """      spawnParticles(e.x + e.w / 2, e.y + e.h / 2, e.type === 'rat' ? '#9a8a7a' : '#ff8c3a', 16, 220);
      if (e.type === 'boss') {
        // the tank goes up in a proper explosion and bursts into corn
        hitStop = 0.12;
        shake(18, 0.7);
        spawnParticles(e.x + e.w / 2, e.y + e.h / 2, '#ffbf00', 24, 320);
        spawnParticles(e.x + e.w / 2, e.y + e.h / 2, '#ff6b00', 18, 240);
        spawnParticles(e.x + e.w / 2, e.y + 40, '#888888', 14, 160);
        for (let i = 0; i < 6; i++) {
          pickups.push({ type: 'corn', x: e.x + 40 + i * 44, y: e.y - 20, taken: false, bob: 0 });
        }
      } else if (Math.random() < 0.45) {
        pickups.push({ type: 'corn', x: e.x + e.w / 2 - 10, y: e.y, taken: false, bob: 0 });
      }"""
assert src.count(old) == 1, 'death juice'
src = src.replace(old, new)

# ============ 7. drawBoss + dispatch ============
old = """      for (const e of enemies) {
        if (e.type === 'rat') drawRat(e);
        else if (e.type === 'crow') drawCrow(e);
        else drawFox(e);
      }"""
new = """      for (const e of enemies) {
        if (e.type === 'rat') drawRat(e);
        else if (e.type === 'crow') drawCrow(e);
        else if (e.type === 'boss') drawBoss(e);
        else drawFox(e);
      }
      drawBossBar();"""
assert src.count(old) == 1, 'draw dispatch'
src = src.replace(old, new)

# insert drawBoss + drawBossBar before drawFox
old = "  function drawFox(e) {"
new = """  function drawBoss(e) {
    // frame map: boss2 drive / boss1 telegraph / boss0 firing / boss3 heavily
    // damaged / boss4 wrecked. slight jitter while driving reads as tread rumble
    let frame = 'boss2';
    if (e.dead) frame = 'boss4';
    else if (e.hp / e.maxHp <= 0.33) frame = 'boss3';
    else if (e.state === 'telegraph' || e.state === 'ramwindup') frame = 'boss1';
    const rumble = (!e.dead && Math.abs(e.vx) > 30) ? (Math.random() - 0.5) * 3 : 0;
    const cx = e.x - camX + e.w / 2 + rumble;
    const bottomY = e.y - camY + e.h;
    ctx.save();
    if (e.flash > 0 && !e.dead) ctx.filter = 'brightness(2.2) saturate(0.4)';
    drawSprite(SPRITES[frame], cx, bottomY, e.h * 1.35, e.dir < 0);
    ctx.restore();
  }

  function drawBossBar() {
    const boss = enemies.find((e) => e.type === 'boss');
    if (!boss || !boss.awake || boss.dead || mode !== 'playing') return;
    const w = Math.min(520, viewW - 120);
    const x = (viewW - w) / 2;
    const y = 64;
    ctx.save();
    ctx.fillStyle = 'rgba(10, 12, 24, 0.72)';
    ctx.beginPath();
    ctx.roundRect(x - 10, y - 24, w + 20, 52, 12);
    ctx.fill();
    ctx.font = '700 20px system-ui';
    ctx.textAlign = 'center';
    ctx.fillStyle = '#ffd9a8';
    ctx.fillText('THE GENERAL', viewW / 2, y - 4);
    ctx.fillStyle = '#3a1520';
    ctx.fillRect(x, y + 6, w, 16);
    ctx.fillStyle = '#e3393f';
    ctx.fillRect(x, y + 6, w * Math.max(0, boss.hp / boss.maxHp), 16);
    ctx.restore();
  }

  function drawFox(e) {"""
assert src.count(old) == 1, 'drawFox anchor'
src = src.replace(old, new, 1)

io.open('game.js', 'w', encoding='utf-8').write(src)
print('level 3 + boss patch applied')
