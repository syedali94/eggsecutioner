# -*- coding: utf-8 -*-
import io
c = io.open('game.js', encoding='utf-8').read()
n = 0
def rep(old, new):
    global c, n
    assert old in c, 'MISSING: ' + old[:90]
    c = c.replace(old, new, 1)
    n += 1

# ---------- 1. weapon sprite files load gracefully until art arrives ----------
rep("'fxc-idle', 'fxc-walk', 'fxc-fire', 'fxc-barrage', 'fxc-hurt', 'fxc-wreck', 'coop'",
    "'fxc-idle', 'fxc-walk', 'fxc-fire', 'fxc-barrage', 'fxc-hurt', 'fxc-wreck', 'coop',\n"
    "    'wpn-egg', 'wpn-kernel', 'wpn-scrambler', 'wpn-hardboiled', 'wpn-golden', 'wpn-drumstick', 'wpn-heatlamp'")

# ---------- 2. two new weapons ----------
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

# ---------- 3. boomerang bullet behavior ----------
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

# pass the boomerang flag onto the bullet
rep("""          weapon: save.equipped, spin: 0,
          pierce: Boolean(weapon.pierce), blast: weapon.blast || 0,""",
"""          weapon: save.equipped, spin: 0,
          pierce: Boolean(weapon.pierce), blast: weapon.blast || 0, boomerang: Boolean(weapon.boomerang),""")

# ---------- 4. beam weapon: continuous per-frame, outside the bullet gate ----------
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

# ---------- 5. beam visual + weapon prop on the chicken ----------
rep("""    ctx.save();
    if (e.flash > 0 && !e.dead) ctx.filter = 'brightness(2.2) saturate(0.4)';
    drawSprite(SPRITES[frame], cx, bottomY, H, player.facing < 0);
    ctx.restore();
  }""",
"""    ctx.save();
    if (e.flash > 0 && !e.dead) ctx.filter = 'brightness(2.2) saturate(0.4)';
    drawSprite(SPRITES[frame], cx, bottomY, H, player.facing < 0);
    ctx.restore();
    // the weapon rides at wing height — sprite slots in when art lands
    if (!player.dead) {
      const wpn = SPRITES['wpn-' + save.equipped];
      if (wpn) {
        const flip = player.facing < 0;
        drawSpriteCentered(wpn, cx + player.facing * H * 0.34, bottomY - H * 0.42, H * 0.52, flip);
      }
    }
    // heat lamp beam: flickering orange line while the trigger is held
    if (player.beamOn) {
      const bx = cx + player.facing * H * 0.3;
      const by = bottomY - H * 0.45;
      const len = 560;
      const flicker = 5 + Math.sin(elapsed * 60) * 2;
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
      ctx.restore();
    }
  }""")

io.open('game.js', 'w', encoding='utf-8', newline='').write(c)
print('part1 ok,', n, 'replacements')
