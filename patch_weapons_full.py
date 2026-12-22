# -*- coding: utf-8 -*-
import io
c = io.open('game.js', encoding='utf-8').read()
n = 0
def rep(old, new):
    global c, n
    assert old in c, 'MISSING: ' + old[:90]
    c = c.replace(old, new, 1)
    n += 1

# A. sprite files: weapon props + projectiles
rep("'fxc-idle', 'fxc-walk', 'fxc-fire', 'fxc-barrage', 'fxc-hurt', 'fxc-wreck', 'coop'",
    "'fxc-idle', 'fxc-walk', 'fxc-fire', 'fxc-barrage', 'fxc-hurt', 'fxc-wreck', 'coop',\n"
    "    'wpn-egg', 'wpn-kernel', 'wpn-scrambler', 'wpn-hardboiled', 'wpn-golden', 'wpn-drumstick', 'wpn-heatlamp',\n"
    "    'proj-egg', 'proj-kernel', 'proj-scrambler', 'proj-hardboiled', 'proj-golden', 'proj-drumstick', 'proj-beam'")

# B. the two new weapons
rep("""    golden:    { name: 'GOLD', fullName: 'Golden Egg',   rate: 1.8, speed: 920, damage: 6, spread: 1, cost: 320,
                 desc: 'Explodes on impact, damaging everything nearby.', tint: '#ffbf00', size: 1.3, blast: 190 }
  };""",
"""    golden:    { name: 'GOLD', fullName: 'Golden Egg',   rate: 1.8, speed: 920, damage: 6, spread: 1, cost: 320,
                 desc: 'Explodes on impact, damaging everything nearby.', tint: '#ffbf00', size: 1.3, blast: 190 },
    drumstick: { name: 'DRUM', fullName: 'Drumstick Boomerang', rate: 1.7, speed: 1150, damage: 2, spread: 1, cost: 260,
                 desc: 'Flies out, comes back. Hits everything twice — including whoever flanks you.',
                 tint: '#c98a4a', size: 1.2, pierce: true, boomerang: true },
    heatlamp:  { name: 'HEAT', fullName: 'The Heat Lamp', rate: 0, speed: 0, damage: 0, spread: 1, cost: 420,
                 desc: 'Continuous brooder beam. No projectiles, no mercy — everything in the line cooks.',
                 tint: '#ff7a2a', beam: true, dps: 13 }
  };""")

# C1. boomerang flight behavior
rep("""    for (const b of bullets) {
      b.x += b.vx * dt;
      if (b.vy) b.y += b.vy * dt;
      b.spin += dt * 12;""",
"""    for (const b of bullets) {
      // boomerangs flip once mid-flight and fly home, able to hit everything
      // a second time on the return leg
      if (b.boomerang) {
        b.ageT = (b.ageT || 0) + dt;
        if (!b.flipped && b.ageT > 0.5) {
          b.flipped = true;
          b.vx = -b.vx * 0.92;
          if (b.hitSet) b.hitSet.clear();
        }
      }
      b.x += b.vx * dt;
      if (b.vy) b.y += b.vy * dt;
      b.spin += dt * 12;""")

# C2. boomerang flag onto bullets
rep("""          weapon: save.equipped, spin: 0,
          pierce: Boolean(weapon.pierce), blast: weapon.blast || 0,""",
"""          weapon: save.equipped, spin: 0,
          pierce: Boolean(weapon.pierce), blast: weapon.blast || 0, boomerang: Boolean(weapon.boomerang),""")

# D. beam weapon: continuous per-frame damage, outside the bullet gate
rep("""    // shooting — flat horizontal, KB style
    player.fireCooldown -= dt;
    if (input.shootEdgeT > 0) input.shootEdgeT -= dt;
    if ((input.shoot || input.shootEdgeT > 0) && player.fireCooldown <= 0 && !player.dead) {""",
"""    // shooting — flat horizontal, KB style
    player.fireCooldown -= dt;
    if (input.shootEdgeT > 0) input.shootEdgeT -= dt;
    player.beamOn = false;
    if (weapon.beam && input.shoot && !player.dead) {
      // continuous beam: damage ticks every frame while the trigger is held.
      // no projectiles — everything in the line cooks
      player.beamOn = true;
      const dir = player.facing;
      const bx0 = player.x + player.w / 2, by0 = player.y + 42;
      const LEN = 560;
      for (const e of enemies) {
        if (e.dead) continue;
        const ecx = e.x + e.w / 2, ecy = e.y + e.h * 0.5;
        const fwd = (ecx - bx0) * dir;
        if (fwd < -20 || fwd > LEN) continue;
        if (Math.abs(ecy - by0) > e.h * 0.5 + 55) continue;
        // riot shield still clanks — the beam splashes off the front plate
        if (e.shielded && dir === -e.dir) {
          e.beamFxT = (e.beamFxT || 0) - dt;
          if (e.beamFxT <= 0) { spawnParticles(ecx - dir * 30, ecy, '#a8c8e8', 3, 120); e.beamFxT = 0.3; }
          continue;
        }
        e.hp -= weapon.dps * dt;
        e.flash = Math.max(e.flash || 0, 0.05);
        e.beamFxT = (e.beamFxT || 0) - dt;
        if (e.beamFxT <= 0) { spawnParticles(ecx, ecy, '#ffab3d', 2, 90); e.beamFxT = 0.18; }
        if (e.hp <= 0) hitEnemy(e, { damage: 0, x: ecx, y: ecy });
      }
      player.muzzle = 0.07;
    }
    if (!weapon.beam && (input.shoot || input.shootEdgeT > 0) && player.fireCooldown <= 0 && !player.dead) {""")

# E. per-weapon projectile art with boomerang spin
rep("""      if (SPRITES.prop6) {
        ctx.save();
        ctx.translate(sx, sy);
        if (b.vx < 0) ctx.scale(-1, 1);
        // weapon tinting: kernel small, golden glows
        if (b.tint === '#ffbf00') {
          ctx.shadowColor = '#ffbf00';
          ctx.shadowBlur = 18;
        }
        const img = SPRITES.prop6;
        const w = size * (img.width / img.height);
        ctx.drawImage(img, -w / 2, -size / 2, w, size);
        ctx.restore();
      } else {""",
"""      const pimg = SPRITES['proj-' + b.weapon] || SPRITES.prop6;
      if (pimg) {
        ctx.save();
        ctx.translate(sx, sy);
        if (b.vx < 0) ctx.scale(-1, 1);
        if (b.tint === '#ffbf00') {
          ctx.shadowColor = '#ffbf00';
          ctx.shadowBlur = 18;
        }
        // boomerangs spin as they fly — it is a thrown drumstick after all
        if (b.boomerang) ctx.rotate((b.ageT || 0) * 14);
        const w = size * (pimg.width / pimg.height);
        ctx.drawImage(pimg, -w / 2, -size / 2, w, size);
        ctx.restore();
      } else {""")

# F. beam visual upgrades to the real beam art
rep("""      const flicker = 5 + Math.sin(elapsed * 60) * 2;
      ctx.save();
      ctx.globalAlpha = 0.85;
      const grad = ctx.createLinearGradient(bx, by, bx + player.facing * len, by);
      grad.addColorStop(0, '#ffd91a');
      grad.addColorStop(0.5, '#ff7a2a');
      grad.addColorStop(1, 'rgba(255, 90, 20, 0)');
      ctx.strokeStyle = grad;
      ctx.lineWidth = flicker;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(bx, by);
      ctx.lineTo(bx + player.facing * len, by);
      ctx.stroke();
      ctx.lineWidth = flicker * 2.2;
      ctx.globalAlpha = 0.22;
      ctx.stroke();
      ctx.restore();""",
"""      ctx.save();
      if (SPRITES['proj-beam']) {
        // the real beam art, stretched along the firing line, flickering
        ctx.globalAlpha = 0.75 + Math.sin(elapsed * 50) * 0.2;
        const bw2 = len, bh2 = 46 + Math.sin(elapsed * 60) * 8;
        ctx.translate(bx, by);
        if (player.facing < 0) ctx.scale(-1, 1);
        ctx.drawImage(SPRITES['proj-beam'], 0, -bh2 / 2, bw2, bh2);
      } else {
        const flicker = 5 + Math.sin(elapsed * 60) * 2;
        ctx.globalAlpha = 0.85;
        const grad = ctx.createLinearGradient(bx, by, bx + player.facing * len, by);
        grad.addColorStop(0, '#ffd91a');
        grad.addColorStop(0.5, '#ff7a2a');
        grad.addColorStop(1, 'rgba(255, 90, 20, 0)');
        ctx.strokeStyle = grad;
        ctx.lineWidth = flicker;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(bx, by);
        ctx.lineTo(bx + player.facing * len, by);
        ctx.stroke();
        ctx.lineWidth = flicker * 2.2;
        ctx.globalAlpha = 0.22;
        ctx.stroke();
      }
      ctx.restore();""")

io.open('game.js', 'w', encoding='utf-8', newline='').write(c)
print('weapons full patch ok,', n, 'replacements')
