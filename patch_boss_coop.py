# -*- coding: utf-8 -*-
import io
c = io.open('game.js', encoding='utf-8').read()
n = 0
def rep(old, new):
    global c, n
    assert old in c, 'MISSING: ' + old[:80]
    c = c.replace(old, new, 1)
    n += 1

# 1. coop sprite in the loader
rep("'fxc-idle', 'fxc-walk', 'fxc-fire', 'fxc-barrage', 'fxc-hurt', 'fxc-wreck'",
    "'fxc-idle', 'fxc-walk', 'fxc-fire', 'fxc-barrage', 'fxc-hurt', 'fxc-wreck', 'coop'")

# 2. drawEndFlag: real coop art instead of canvas shapes
rep('''    // coop exit: red barn door sitting on the ground
    const gy = 1240 - camY;
    ctx.fillStyle = '#c2173a';
    ctx.fillRect(sx - 40, gy - 200, 160, 200);
    ctx.fillStyle = '#8a0e26';
    ctx.beginPath();
    ctx.moveTo(sx - 56, gy - 200);
    ctx.lineTo(sx + 40, gy - 280);
    ctx.lineTo(sx + 136, gy - 200);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = '#6b0a1c';
    ctx.lineWidth = 5;
    ctx.strokeRect(sx - 40, gy - 200, 160, 200);
    ctx.fillStyle = '#5c5c6e';
    ctx.fillRect(sx + 8, gy - 110, 64, 110);
    ctx.fillStyle = '#ffd91a';
    ctx.font = '900 30px system-ui';
    ctx.textAlign = 'center';
    ctx.fillText('COOP', sx + 40, gy - 140);''',
'''    // coop exit: the henhouse art, sitting on the ground
    const gy = 1240 - camY;
    if (SPRITES.coop) {
      drawSprite(SPRITES.coop, sx + 40, gy, 330, false);
    } else {
      ctx.fillStyle = '#c2173a';
      ctx.fillRect(sx - 40, gy - 200, 160, 200);
    }''')

# 3. rat jitter fix: direction hysteresis — when the player is directly
# overhead, dx flips sign every frame and the rat spasms in place. keep the
# committed direction inside a 70px deadzone.
rep('''      } else if (e.rstate === 'windup') {
        e.rtimer -= dt;
        e.vx = 0;
        e.dir = dx > 0 ? 1 : -1;
        if (e.rtimer <= 0) { e.rstate = 'charge'; e.rtimer = 1.1; }
      } else if (e.rstate === 'charge') {
        e.rtimer -= dt;
        e.vx = Math.sign(dx) * e.chargeSpeed;''',
'''      } else if (e.rstate === 'windup') {
        e.rtimer -= dt;
        e.vx = 0;
        if (Math.abs(dx) > 70) e.dir = dx > 0 ? 1 : -1;
        if (e.rtimer <= 0) { e.rstate = 'charge'; e.rtimer = 1.1; }
      } else if (e.rstate === 'charge') {
        e.rtimer -= dt;
        if (Math.abs(dx) > 70) e.dir = dx > 0 ? 1 : -1;
        e.vx = e.dir * e.chargeSpeed;''')

rep('''        e.rtimer -= dt;
        e.vx = Math.sign(dx) * e.speed * 0.5;
        if (e.rtimer <= 0) { e.rstate = 'windup'; e.rtimer = 0.45; }''',
'''        e.rtimer -= dt;
        if (Math.abs(dx) > 70) e.dir = dx > 0 ? 1 : -1;
        e.vx = e.dir * e.speed * 0.5;
        if (e.rtimer <= 0) { e.rstate = 'windup'; e.rtimer = 0.45; }''')

# foxes flip-flopped the same way when you stand on them
rep('''      if (inRange) {
        e.vx = 0;
        e.dir = dx > 0 ? 1 : -1;
        e.fireCooldown -= dt;''',
'''      if (inRange) {
        e.vx = 0;
        if (Math.abs(dx) > 70) e.dir = dx > 0 ? 1 : -1;
        e.fireCooldown -= dt;''')

# 4. boss movement: faster, keeps pressure, rams more readily
rep("w: 300, h: 230, hp: bossHp, maxHp: bossHp, speed: mech === 'harvester' ? 130 : mech === 'foxcommander' ? 100 : 110,",
    "w: 300, h: 230, hp: bossHp, maxHp: bossHp, speed: mech === 'harvester' ? 190 : mech === 'foxcommander' ? 150 : 160,")

# telegraph no longer roots the boss — it keeps advancing at half speed
rep('''        } else if (e.state === 'telegraph') {
          e.vx = 0;
          if (e.stateT <= 0) {''',
'''        } else if (e.state === 'telegraph') {
          e.vx = Math.sign(dx) * e.speed * 0.45;
          if (e.x < e.patrol[0]) e.vx = Math.abs(e.vx);
          if (e.x + e.w > e.patrol[1]) e.vx = -Math.abs(e.vx);
          if (e.stateT <= 0) {''')

# ram triggers closer and more often
rep("} else if ((phase === 3 || (e.mech === 'harvester' && phase === 2)) && e.ramCooldown <= 0 && Math.abs(dx) > 300) {",
    "} else if ((phase === 3 || (e.mech === 'harvester' && phase === 2)) && e.ramCooldown <= 0 && Math.abs(dx) > 200) {")

# boss facing hysteresis too
rep('''          if (e.x < e.patrol[0]) e.vx = Math.abs(e.vx);
          if (e.x + e.w > e.patrol[1]) e.vx = -Math.abs(e.vx);
          e.dir = dx > 0 ? 1 : -1;
          e.fireTimer -= dt;''',
'''          if (e.x < e.patrol[0]) e.vx = Math.abs(e.vx);
          if (e.x + e.w > e.patrol[1]) e.vx = -Math.abs(e.vx);
          if (Math.abs(dx) > 90) e.dir = dx > 0 ? 1 : -1;
          e.fireTimer -= dt;''')

# 5. AIMED volleys: ballistic solve toward the player's position with lead,
# per-shell spread. standing still is no longer safe.
rep('''            // cannon volley — count and spread scale with phase
            const dir = dx > 0 ? 1 : -1;
            const shells = phase === 3 ? 3 : phase === 2 ? 2 : 1;
            for (let i = 0; i < shells; i++) {
              enemyBullets.push({
                x: eCX + dir * 130 - 20, y: e.y + 70, w: 40, h: 28,
                vx: dir * (430 + i * 90), vy: -260 - i * 60, grav: 900,
                damage: e.bulletDamage, glow: Math.random() * 4, shell: true
              });
            }''',
'''            // cannon volley — ballistic-solved at the player's position with
            // slight lead. count scales with phase, later shells scatter wide
            const dir = dx > 0 ? 1 : -1;
            const shells = phase === 3 ? 3 : phase === 2 ? 2 : 1;
            const sx = eCX + dir * 130 - 20, sy = e.y + 70;
            const px = player.x + player.w / 2, py = player.y + player.h * 0.6;
            for (let i = 0; i < shells; i++) {
              const scatter = i === 0 ? 0 : (i % 2 === 1 ? 1 : -1) * (60 + i * 70);
              const tx = px + player.vx * 0.45 + scatter;
              const T = Math.max(0.7, Math.min(1.5, Math.abs(tx - sx) / 480));
              enemyBullets.push({
                x: sx, y: sy, w: 40, h: 28,
                vx: (tx - sx) / T, vy: (py - sy - 0.5 * 900 * T * T) / T, grav: 900,
                damage: e.bulletDamage, glow: Math.random() * 4, shell: true
              });
            }
            e.fireVis = 0.4;''')

# fox commander barrage: centered on the player instead of a fixed fan
rep('''              const bdir = dx > 0 ? 1 : -1;
              for (let i = 0; i < 5; i++) {
                enemyBullets.push({
                  x: eCX - 40 + i * 20, y: e.y - 30, w: 34, h: 24,
                  vx: bdir * (150 + i * 120), vy: -760 - (i % 2) * 140, grav: 900,
                  damage: e.bulletDamage, glow: Math.random() * 4, shell: true
                });
              }''',
'''              const bdir = dx > 0 ? 1 : -1;
              const px = player.x + player.w / 2, py = player.y + player.h * 0.5;
              for (let i = 0; i < 5; i++) {
                // missiles rain in a spread around the player's position — the
                // answer is to move, not to stand inside the pattern
                const sx = eCX - 20, sy = e.y - 30;
                const tx = px + (i - 2) * 130 + player.vx * 0.4;
                const T = 0.9 + (i % 2) * 0.25;
                enemyBullets.push({
                  x: sx, y: sy, w: 34, h: 24,
                  vx: (tx - sx) / T, vy: (py - sy - 0.5 * 900 * T * T) / T, grav: 900,
                  damage: e.bulletDamage, glow: Math.random() * 4, shell: true
                });
              }
              e.fireVis = 0.5;''')

# 6. boss animation: fireVis decay + damaged smoke. piggyback on the awake loop
rep('''      if (e.awake && !player.dead) {
        const frac = e.hp / e.maxHp;
        const phase = frac <= 0.33 ? 3 : frac <= 0.66 ? 2 : 1;
        e.stateT -= dt;
        e.ramCooldown -= dt;''',
'''      if (e.awake && !player.dead) {
        const frac = e.hp / e.maxHp;
        const phase = frac <= 0.33 ? 3 : frac <= 0.66 ? 2 : 1;
        e.stateT -= dt;
        e.ramCooldown -= dt;
        e.animT = (e.animT || 0) + dt;
        if (e.fireVis > 0) e.fireVis -= dt;
        // battle damage smokes: phase 2 occasionally, phase 3 constantly
        e.smokeT = (e.smokeT || 0) - dt;
        if (!e.dead && phase >= 2 && e.smokeT <= 0) {
          spawnParticles(eCX + (Math.random() - 0.5) * 120, e.y + 40, '#555566', 2, 60);
          e.smokeT = phase === 3 ? 0.28 : 0.8;
        }''')

# 7. frame selection overhaul: hit-flinch shows hurt art, firing shows fire
# art, driving cycles idle/drive frames so the machine reads as alive
rep('''    const fm = BOSS_FRAMES[e.mech] || BOSS_FRAMES.tank;
    let frame = fm.base;
    if (e.dead) frame = fm.dead;
    else if (e.hp / e.maxHp <= 0.33) frame = fm.hurt;
    else if (e.state === 'ramwindup' || e.state === 'ram') frame = fm.ram;
    else if (e.state === 'telegraph') frame = fm.telegraph;
    else if (e.mech === 'foxcommander' && !e.awake) frame = 'fxc-idle';
    const rumble = (!e.dead && Math.abs(e.vx) > 30) ? (Math.random() - 0.5) * 3 : 0;
    const cx = e.x - camX + e.w / 2 + rumble;
    const bottomY = e.y - camY + e.h;''',
'''    const fm = BOSS_FRAMES[e.mech] || BOSS_FRAMES.tank;
    let frame = fm.base;
    if (e.dead) frame = fm.dead;
    else if (e.flash > 0.08) frame = fm.hurt; // hit flinch
    else if (e.state === 'ramwindup' || e.state === 'ram') frame = fm.ram;
    else if (e.state === 'telegraph' || e.fireVis > 0) frame = fm.telegraph;
    else if (e.hp / e.maxHp <= 0.33) frame = fm.hurt; // battle-damaged base
    else if (e.mech === 'foxcommander' && !e.awake) frame = 'fxc-idle';
    else if (Math.abs(e.vx) > 30) {
      // driving alternates idle/drive frames — the machine visibly works
      const idle = { tank: null, harvester: 'harv-idle', foxcommander: 'fxc-idle' }[e.mech];
      if (idle && Math.floor((e.animT || 0) * 5) % 2 === 0) frame = idle;
    }
    // driving bobs the whole chassis; the ram shakes it hard
    const moving = !e.dead && Math.abs(e.vx) > 30;
    const rumble = moving ? (Math.random() - 0.5) * (e.state === 'ram' ? 8 : 3) : 0;
    const bob = moving ? Math.abs(Math.sin((e.animT || 0) * 8)) * -7 : 0;
    const cx = e.x - camX + e.w / 2 + rumble;
    const bottomY = e.y - camY + e.h + bob;''')

io.open('game.js', 'w', encoding='utf-8', newline='').write(c)
print('boss/coop patch ok,', n, 'replacements')
