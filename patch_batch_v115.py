# -*- coding: utf-8 -*-
import io
c = io.open('game.js', encoding='utf-8').read()
n = 0
def rep(old, new):
    global c, n
    assert old in c, 'MISSING: ' + old[:90]
    c = c.replace(old, new, 1)
    n += 1

# ---------- 1. longer breather between endless waves ----------
rep("""      if (endless.breakT <= 0) {
        endless.pending = false;
        endless.breakT = 3;
        spawnWave();
      }""",
"""      if (endless.breakT <= 0) {
        endless.pending = false;
        endless.breakT = 4;
        spawnWave();
      }""")

# ---------- 2. wave-incoming countdown banner with boss warning ----------
rep("""    const alive = enemies.filter((e) => !e.dead).length;
    if (endless.wave > 0) {
      ctx.font = '600 20px system-ui';
      ctx.fillStyle = '#ffe9a8';
      ctx.fillText(alive > 0 ? alive + ' attackers left' : 'wave clear — breathe', viewW / 2, 94);
    }
    ctx.restore();
  }""",
"""    const alive = enemies.filter((e) => !e.dead).length;
    if (endless.wave > 0) {
      ctx.font = '600 20px system-ui';
      ctx.fillStyle = '#ffe9a8';
      ctx.fillText(alive > 0 ? alive + ' attackers left' : 'wave clear — breathe', viewW / 2, 94);
    }
    // breather countdown: the few seconds between waves are the player's
    // chance to reposition, grab corn, and reload nerves — make them explicit
    if (endless.wave > 0 && alive === 0 && endless.breakT > 0 && !player.dead) {
      const nextWave = endless.wave + 1;
      const bossNext = nextWave % 5 === 0;
      const secs = Math.ceil(endless.breakT);
      const pulse = 1 + Math.sin(elapsed * 6) * 0.04;
      ctx.save();
      ctx.translate(viewW / 2, LOGICAL_H * 0.34);
      ctx.scale(pulse, pulse);
      ctx.textAlign = 'center';
      ctx.font = '800 25px system-ui';
      ctx.fillStyle = 'rgba(15, 18, 35, 0.78)';
      const bw = 420, bh = 96;
      ctx.beginPath();
      ctx.roundRect(-bw / 2, -bh / 2, bw, bh, 16);
      ctx.fill();
      ctx.fillStyle = '#8aff9a';
      ctx.font = '800 24px system-ui';
      ctx.fillText('WAVE ' + endless.wave + ' CLEARED!', 0, -16);
      ctx.fillStyle = bossNext ? '#ff6b4a' : '#ffed4a';
      ctx.font = '800 27px system-ui';
      ctx.fillText((bossNext ? '⚠ MECH INCOMING ⚠ ' : 'WAVE ' + nextWave + ' INCOMING') , 0, 14);
      ctx.fillStyle = '#ffe9a8';
      ctx.font = '700 22px system-ui';
      ctx.fillText(secs + '…', 0, 40);
      ctx.restore();
    }
    ctx.restore();
  }""")

# ---------- 3. extract aim targeting into a reusable function ----------
rep("""      // aim assist: true directional intercept. the shot is a velocity vector
      // toward the predicted intercept point of the nearest valid target —
      // horizontal-only speed used to make steep angles mathematically
      // impossible, which is why point-blank and bird shots always whiffed
      let assistVx = weapon.speed * player.facing, assistVy = 0;
      {
        let bestD = 1e9, bestVx = 0, bestVy = 0, found = false;
        for (const e of enemies) {
          if (e.dead) continue;
          const edx = (e.x + e.w / 2) - (player.x + player.w / 2);
          const edy = (e.y + e.h * 0.55) - (by + 12);
          const forward = Math.sign(edx) === player.facing;
          // overlapping targets (you are standing on them) count regardless of
          // direction — this is the jump-on-a-rat-and-shoot-down case
          if (!forward && Math.abs(edx) > 60) continue;
          if (Math.abs(edx) > 620) continue;
          // generous cone both ways: 460 up (diving crows are fair game),
          // 620 down (hop-height shots onto ground enemies)
          if (edy < -460 || edy > 620) continue;
          // linear intercept: bullets are gravity-free, so one lead iteration
          // is nearly exact — leads divers vertically AND strafers horizontally
          const evx = e.state === 'dive' ? e.diveVX : (e.vx || 0);
          const evy = e.state === 'dive' ? e.diveVY : (e.vy || 0);
          const dist = Math.max(1, Math.hypot(edx, edy));
          const T = Math.max(0.05, dist / weapon.speed);
          let tx = edx + evx * T * 0.85, ty = edy + evy * T * 0.85;
          // same-level deadzone: shooter and target both on the ground differ
          // by ~25px of hitbox noise — treating it as intent angles the shot
          // into the dirt. genuine height gaps exceed this in a heartbeat
          if (Math.abs(ty) < 70) ty = 0;
          const len = Math.max(1, Math.hypot(tx, ty));
          let vx = (tx / len) * weapon.speed, vy = (ty / len) * weapon.speed;
          // never shoot backwards: steep shots still carry a nudge of forward
          // motion, and the vertical component takes the remaining speed
          const minFx = weapon.speed * 0.18;
          if (vx * player.facing < minFx) {
            vx = minFx * player.facing;
            vy = Math.sign(ty || 1) * Math.sqrt(Math.max(0, weapon.speed * weapon.speed - vx * vx));
          }
          if (dist < bestD) {
            bestD = dist; bestVx = vx; bestVy = vy; found = true;
          }
        }
        if (found) { assistVx = bestVx; assistVy = bestVy; }
      }""",
"""      // aim assist: true directional intercept, shared with the gun-pointing
      // visual so the weapon in the chicken's wing tracks the same target
      let assistVx = weapon.speed * player.facing, assistVy = 0;
      {
        const aim = computeAim(weapon, by);
        if (aim) { assistVx = aim.vx; assistVy = aim.vy; }
      }""")

# ---------- 4. computeAim function + per-frame gun angle ----------
rep("""    // shooting — flat horizontal, KB style
    player.fireCooldown -= dt;""",
"""    // shooting — flat horizontal, KB style
    player.fireCooldown -= dt;
    // the gun visibly tracks the aim target even between shots
    {
      const aimNow = weapon.beam ? null : computeAim(weapon, player.y + 40);
      const target = aimNow ? Math.atan2(aimNow.vy, Math.abs(aimNow.vx)) : 0;
      // snap fast toward a target, relax back to level slowly
      const rate = aimNow ? 14 : 6;
      player.aimAngle = (player.aimAngle || 0) + (target - (player.aimAngle || 0)) * Math.min(1, rate * dt);
    }""")

# insert computeAim as a top-level function near enemyOnSameBand
rep("""  // ---------- enemy update ----------
  function enemyOnSameBand(e) {""",
"""  // shared aim-target solve: nearest valid enemy in the forward cone, with
  // intercept lead. returns the shot velocity vector, or null for flat fire
  function computeAim(weapon, muzzleY) {
    let bestD = 1e9, bestVx = 0, bestVy = 0, found = false;
    const by = muzzleY;
    for (const e of enemies) {
      if (e.dead) continue;
      const edx = (e.x + e.w / 2) - (player.x + player.w / 2);
      const edy = (e.y + e.h * 0.55) - (by + 12);
      const forward = Math.sign(edx) === player.facing;
      if (!forward && Math.abs(edx) > 60) continue;
      if (Math.abs(edx) > 620) continue;
      if (edy < -460 || edy > 620) continue;
      const evx = e.state === 'dive' ? e.diveVX : (e.vx || 0);
      const evy = e.state === 'dive' ? e.diveVY : (e.vy || 0);
      const dist = Math.max(1, Math.hypot(edx, edy));
      const T = Math.max(0.05, dist / weapon.speed);
      let tx = edx + evx * T * 0.85, ty = edy + evy * T * 0.85;
      if (Math.abs(ty) < 70) ty = 0;
      const len = Math.max(1, Math.hypot(tx, ty));
      let vx = (tx / len) * weapon.speed, vy = (ty / len) * weapon.speed;
      const minFx = weapon.speed * 0.18;
      if (vx * player.facing < minFx) {
        vx = minFx * player.facing;
        vy = Math.sign(ty || 1) * Math.sqrt(Math.max(0, weapon.speed * weapon.speed - vx * vx));
      }
      if (dist < bestD) {
        bestD = dist; bestVx = vx; bestVy = vy; found = true;
      }
    }
    return found ? { vx: bestVx, vy: bestVy } : null;
  }

  // ---------- enemy update ----------
  function enemyOnSameBand(e) {""")

# ---------- 5. rotated weapon rendering ----------
rep("""    if (!player.dead) {
      const wpn = SPRITES['wpn-' + save.equipped];
      if (wpn) {
        drawSpriteCentered(wpn, cx + player.facing * H * 0.34, bottomY - H * 0.42, H * 0.52, player.facing < 0);
      }
    }""",
"""    if (!player.dead) {
      const wpn = SPRITES['wpn-' + save.equipped];
      if (wpn) {
        // the gun points where the auto-aim is solving — rotated around the
        // grip so angled shots read as intent, not magic
        const wx = cx + player.facing * H * 0.34;
        const wy = bottomY - H * 0.42;
        const wsize = H * 0.52;
        const ang = (player.aimAngle || 0) * player.facing;
        ctx.save();
        ctx.translate(wx, wy);
        ctx.rotate(ang * 0.75); // damped: full rotation reads as flailing
        if (player.facing < 0) ctx.scale(-1, 1);
        const ar = wpn.width / wpn.height;
        ctx.drawImage(wpn, -wsize * ar / 2, -wsize / 2, wsize * ar, wsize);
        ctx.restore();
      }
    }""")

io.open('game.js', 'w', encoding='utf-8', newline='').write(c)
print('batch v115 ok,', n, 'replacements')
