src = open('game.js', encoding='utf-8').read()

def sub(old, new, count=1):
    global src
    assert src.count(old) == count, f'pattern found {src.count(old)}x: {old[:90]!r}'
    src = src.replace(old, new, count)

sub("const GAME_VERSION = '0.3.1';", "const GAME_VERSION = '0.3.2';")

# ============ 1. CROW FLAP: correct pair (r0c0 wings-up, r0c1 wings-down) ============
sub("else frame = Math.floor(e.bobT * 4.5) % 2 === 0 ? 'crow-r0c0' : 'crow-r1c0';",
    "else frame = Math.floor(e.bobT * 5) % 2 === 0 ? 'crow-r0c0' : 'crow-r0c1';")

# ============ 2. MUZZLE FLASH ALIGNMENT (centered anchoring) ============
# centered sprite helper next to drawSprite
sub("""  // draw a sprite anchored bottom-center at world coords, scaled to height h
  function drawSprite(img, cx, bottomY, h, flip, alpha) {""",
"""  // draw a sprite centered at (cx, cy)
  function drawSpriteCentered(img, cx, cy, h, flip, alpha) {
    if (!img) return;
    const w = h * (img.width / img.height);
    ctx.save();
    ctx.translate(cx, cy);
    if (flip) ctx.scale(-1, 1);
    if (alpha !== undefined) ctx.globalAlpha = alpha;
    ctx.drawImage(img, -w / 2, -h / 2, w, h);
    ctx.restore();
  }

  // draw a sprite anchored bottom-center at world coords, scaled to height h
  function drawSprite(img, cx, bottomY, h, flip, alpha) {""")

# chicken: flash centered on the gun muzzle, not bottom-anchored above it
sub("""    // muzzle flash at the gun tip right after firing
    if (player.muzzle > 0 && SPRITES.prop4 && !player.dead) {
      const fx = cx + player.facing * player.w * 0.85;
      drawSprite(SPRITES.prop4, fx, bottomY - H * 0.52, 54, player.facing < 0, Math.min(1, player.muzzle / 0.04));
    }""",
"""    // muzzle flash centered on the gun tip right after firing
    if (player.muzzle > 0 && SPRITES.prop4 && !player.dead) {
      const fx = cx + player.facing * H * 0.62;
      const fy = bottomY - H * 0.5;
      drawSpriteCentered(SPRITES.prop4, fx, fy, 58, player.facing < 0, Math.min(1, player.muzzle / 0.04));
    }""")

# fox: telegraph glint centered at rifle muzzle height
sub("""    // telegraph glint at the muzzle while winding up a shot
    if (!e.dead && e.telegraph > 0 && SPRITES.prop4) {
      const fx = cx + e.dir * e.w * 0.75;
      drawSprite(SPRITES.prop4, fx, bottomY - H * 0.5, 30 + (0.45 - e.telegraph) * 60, e.dir < 0, 0.8);
    }""",
"""    // telegraph glint at the rifle muzzle while winding up a shot
    if (!e.dead && e.telegraph > 0 && SPRITES.prop4) {
      const fx = cx + e.dir * H * 0.6;
      const fy = bottomY - H * 0.44;
      drawSpriteCentered(SPRITES.prop4, fx, fy, 26 + (0.45 - e.telegraph) * 60, e.dir < 0, 0.8);
    }""")

# ============ 3. RAT STUCK FIXES ============
# tighter charge band: rats ignore players they can't vertically reach
sub("""  function enemyOnSameBand(e) {
    return Math.abs((e.y + e.h) - (player.y + player.h)) < 260;
  }""",
"""  function enemyOnSameBand(e) {
    return Math.abs((e.y + e.h) - (player.y + player.h)) < 140;
  }""")

# rats hop over obstacles that block their charge instead of pushing forever
sub("""    } else if (e.type === 'rat') {
      const playerNear = Math.abs(dx) < 600 && enemyOnSameBand(e) && !player.dead;
      if (playerNear) {
        e.vx = Math.sign(dx) * e.chargeSpeed;
      } else {""",
"""    } else if (e.type === 'rat') {
      const playerNear = Math.abs(dx) < 600 && enemyOnSameBand(e) && !player.dead;
      if (playerNear) {
        e.vx = Math.sign(dx) * e.chargeSpeed;
        // hop over hay bales / low walls blocking the charge
        e.blockedT = Math.abs(e.vx) > 50 && Math.abs(e.x - (e.lastX || e.x)) < 0.5 ? (e.blockedT || 0) + dt : 0;
        if (e.blockedT > 0.25 && e.grounded) {
          e.vy = -1150;
          e.blockedT = 0;
        }
      } else {""")

# track lastX for blockage detection — append after moveWithCollisions in enemy update
sub("""    e.vy += GRAVITY * dt;
    e.vy = Math.min(e.vy, 1100);
    moveWithCollisions(e, dt);
    if (e.y > 1600) { e.dead = true; kills++; }""",
"""    e.vy += GRAVITY * dt;
    e.vy = Math.min(e.vy, 1100);
    e.lastX = e.x;
    moveWithCollisions(e, dt);
    if (e.y > 1600) { e.dead = true; kills++; }""")

# ============ 4. CORN NEVER BURIED IN SOLID GEOMETRY ============
sub("""    pickups = level.pickups.map((p) => Object.assign({ taken: false, bob: Math.random() * 6 }, p));""",
"""    pickups = level.pickups.map((p) => Object.assign({ taken: false, bob: Math.random() * 6 }, p));
    // lift any pickup that ended up inside solid geometry (e.g. hay bales)
    // so it floats just above the obstacle instead of being unreachable
    for (const pk of pickups) {
      for (const pl of level.platforms) {
        if (pl.h >= 120) continue;
        const insideX = pk.x + 22 > pl.x && pk.x + 22 < pl.x + pl.w;
        const insideY = pk.y + 22 > pl.y && pk.y + 22 < pl.y + pl.h + 30;
        if (insideX && insideY) pk.y = pl.y - 58;
      }
    }""")

# ============ 5. BACKGROUND MIRROR-TILING (no more hard seams) ============
sub("""    const bg = BGS[levelIndex];
    if (bg) {
      // cover-fit the background to the logical height, parallax at 0.25
      const scaleBg = LOGICAL_H / bg.height;
      const bw = bg.width * scaleBg;
      const off = -((camX * 0.25) % bw);
      for (let x = off - bw; x < viewW + bw; x += bw) {
        ctx.drawImage(bg, x, -camY * 0.25, bw, LOGICAL_H + camY * 0.25 + 200);
      }
      return;
    }""",
"""    const bg = BGS[levelIndex];
    if (bg) {
      // cover-fit the background to the logical height, parallax at 0.25.
      // alternate tiles are mirror-flipped so edges join seamlessly
      const scaleBg = LOGICAL_H / bg.height;
      const bw = bg.width * scaleBg;
      const off = -((camX * 0.25) % bw);
      let tileIdx = Math.floor((camX * 0.25) / bw) - 1;
      for (let x = off - bw; x < viewW + bw; x += bw) {
        if (tileIdx % 2 !== 0) {
          ctx.save();
          ctx.translate(x + bw / 2, 0);
          ctx.scale(-1, 1);
          ctx.drawImage(bg, -bw / 2, -camY * 0.25, bw, LOGICAL_H + camY * 0.25 + 200);
          ctx.restore();
        } else {
          ctx.drawImage(bg, x, -camY * 0.25, bw, LOGICAL_H + camY * 0.25 + 200);
        }
        tileIdx++;
      }
      return;
    }""")

open('game.js', 'w', encoding='utf-8').write(src)
print('patched game.js ok')
