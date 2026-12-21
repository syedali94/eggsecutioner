import re

src = open('game.js', encoding='utf-8').read()

def sub(old, new, count=1):
    global src
    assert src.count(old) == count, f'pattern found {src.count(old)}x: {old[:80]!r}'
    src = src.replace(old, new, count)

# ---- 1. version bump ----
sub("const GAME_VERSION = '0.2.4';", "const GAME_VERSION = '0.3.0';")

# ---- 2. asset loader, inserted before the audio section ----
sub("""  // ---------- audio (tiny synth) ----------""",
"""  // ---------- sprite assets ----------
  const SPRITES = {};
  const SPRITE_FILES = [
    'chicken-r0c0', 'chicken-r0c1', 'chicken-r0c2', 'chicken-r1c0', 'chicken-r1c1',
    'chicken-r2c0', 'chicken-r2c1', 'chicken-r2c2',
    'rat-r0c0', 'rat-r0c1', 'rat-r0c2', 'rat-r1c0', 'rat-r1c1', 'rat-r1c2',
    'fox-r0c0', 'fox-r0c1', 'fox-r0c2', 'fox-r1c0', 'fox-r1c1', 'fox-r1c2',
    'crow-r0c0', 'crow-r0c1', 'crow-r1c0', 'crow-r1c1', 'crow-r1c2',
    'env0', 'env1', 'env2', 'env3', 'env4', 'env5', 'env6', 'env7', 'env8', 'env9',
    'prop0', 'prop2', 'prop3', 'prop4', 'prop5', 'prop6',
    'boss1', 'boss2', 'boss0', 'boss3', 'boss4'
  ];
  const BG_FILES = { 0: 'assets/bg-barnyard.jpg', 1: 'assets/bg-cornfield.jpg', 2: 'assets/bg-foxden.jpg' };
  const BGS = {};
  let assetsReady = false;
  {
    const jobs = [];
    for (const name of SPRITE_FILES) {
      jobs.push(new Promise((res) => {
        const im = new Image();
        im.onload = () => { SPRITES[name] = im; res(); };
        im.onerror = () => res();
        im.src = 'assets/frames/' + name + '.png';
      }));
    }
    for (const [k, file] of Object.entries(BG_FILES)) {
      jobs.push(new Promise((res) => {
        const im = new Image();
        im.onload = () => { BGS[k] = im; res(); };
        im.onerror = () => res();
        im.src = file;
      }));
    }
    Promise.all(jobs).then(() => { assetsReady = true; });
  }

  // draw a sprite anchored bottom-center at world coords, scaled to height h
  function drawSprite(img, cx, bottomY, h, flip, alpha) {
    if (!img) return;
    const w = h * (img.width / img.height);
    ctx.save();
    ctx.translate(cx, bottomY);
    if (flip) ctx.scale(-1, 1);
    if (alpha !== undefined) ctx.globalAlpha = alpha;
    ctx.drawImage(img, -w / 2, -h, w, h);
    ctx.restore();
  }

  // ---------- audio (tiny synth) ----------""")

# ---- 3. muzzle flash timer on player ----
sub("""      jumps: 0, coyote: 0, hp: 100, invincible: 0,
      fireCooldown: 0, dead: false, walkCycle: 0""",
"""      jumps: 0, coyote: 0, hp: 100, invincible: 0,
      fireCooldown: 0, dead: false, walkCycle: 0, muzzle: 0""")

sub("""      audio.shoot();
    }
  }""",
"""      audio.shoot();
      player.muzzle = 0.07;
    }
    if (player.muzzle > 0) player.muzzle -= dt;
  }""")

# ---- 4. replace drawBackground entirely ----
old_bg = src[src.index('  function drawBackground() {'):src.index('  function drawPlatforms() {')]
new_bg = '''  function drawBackground() {
    const bg = BGS[levelIndex];
    if (bg) {
      // cover-fit the background to the logical height, parallax at 0.25
      const scaleBg = LOGICAL_H / bg.height;
      const bw = bg.width * scaleBg;
      const off = -((camX * 0.25) % bw);
      for (let x = off - bw; x < viewW + bw; x += bw) {
        ctx.drawImage(bg, x, -camY * 0.25, bw, LOGICAL_H + camY * 0.25 + 200);
      }
      return;
    }
    const grad = ctx.createLinearGradient(0, 0, 0, LOGICAL_H);
    grad.addColorStop(0, level.sky[0]);
    grad.addColorStop(1, level.sky[1]);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, viewW + 2, LOGICAL_H);
  }

  // scattered env props along the ground, deterministic per position
  function drawDecorations() {
    const groundY = 1240; // top face of the ground band (post-scale)
    const kinds = levelIndex === 1
      ? ['env3', 'env4', 'env5', 'env4', 'env3', 'env5']
      : ['env7', 'env9', 'env6', 'env8', 'env9', 'env7'];
    const spacing = 640;
    for (let wx = Math.floor((camX - 100) / spacing) * spacing; wx < camX + viewW + 200; wx += spacing) {
      if (wx < 60) continue; // keep spawn area clean
      const idx = Math.abs(Math.floor(wx / spacing)) % kinds.length;
      const img = SPRITES[kinds[idx]];
      if (!img) continue;
      const jitter = ((wx * 7919) % 160) - 80;
      // skip decorations that fall inside a ground gap (levels with segmented ground)
      const onGround = level.platforms.some((p) => p.h >= 120 && wx + jitter > p.x + 40 && wx + jitter < p.x + p.w - 40);
      if (!onGround) continue;
      const h = kinds[idx].startsWith('env3') || kinds[idx] === 'env5' ? 190 : kinds[idx] === 'env4' ? 170 : 110;
      drawSprite(img, wx + jitter - camX, groundY - camY + 6, h, (wx % 2 === 0));
    }
  }

'''
src = src.replace(old_bg, new_bg)

# ---- 5. replace drawPlatforms entirely ----
old_plat = src[src.index('  function drawPlatforms() {'):src.index('  function drawChicken() {')]
new_plat = '''  function drawPlatforms() {
    const groundImg = SPRITES.env0;
    const platImg = SPRITES.env2;
    for (const p of level.platforms) {
      const sx = p.x - camX;
      if (sx + p.w < -80 || sx > viewW + 80) continue;
      const isGround = p.h >= 120;
      const py = p.y - camY;
      if (isGround) {
        // dirt base fill below the sprite strip
        ctx.fillStyle = '#4a3120';
        ctx.fillRect(sx, py, p.w, p.h + 400);
        if (groundImg) {
          // tile grass-topped dirt blocks along the ground surface
          const tileH = 200;
          const tileW = tileH * (groundImg.width / groundImg.height);
          for (let x = sx - ((p.x % tileW) + tileW) % tileW; x < sx + p.w; x += tileW) {
            ctx.drawImage(groundImg, x, py - 4, tileW + 1, tileH);
          }
        } else {
          ctx.fillStyle = level.groundColor;
          ctx.fillRect(sx, py, p.w, p.h);
          ctx.fillStyle = level.grassColor;
          ctx.fillRect(sx, py, p.w, 28);
        }
      } else {
        if (platImg) {
          // wooden walkway: repeat segments, squashed to platform thickness
          const segW = p.h * (platImg.width / platImg.height) * 2.2;
          const drawH = p.h * 2.4; // legs extend below the walking surface
          ctx.save();
          ctx.beginPath();
          ctx.rect(sx, py - drawH * 0.28, p.w, drawH);
          ctx.clip();
          for (let x = sx; x < sx + p.w; x += segW) {
            ctx.drawImage(platImg, x, py - drawH * 0.28, segW + 1, drawH);
          }
          ctx.restore();
        } else {
          ctx.fillStyle = '#a8763e';
          ctx.fillRect(sx, py, p.w, p.h);
        }
      }
    }
  }

'''
src = src.replace(old_plat, new_plat)

# ---- 6. replace drawChicken ----
old_chicken = src[src.index('  function drawChicken() {'):src.index('  function drawRat(e) {')]
new_chicken = '''  function drawChicken() {
    if (player.invincible > 0 && player.invincible < 0.8 && Math.floor(player.invincible * 12) % 2 === 0) return; // blink (post-hurt)
    const cx = player.x - camX + player.w / 2;
    const bottomY = player.y - camY + player.h;
    const H = player.h * 1.18;
    let frame;
    if (player.dead) frame = 'chicken-r2c2';
    else if (player.invincible > 0.8) frame = 'chicken-r2c1'; // hurt recoil, first moments after a hit
    else if (!player.grounded) frame = 'chicken-r2c0'; // flap
    else if (Math.abs(player.vx) > 30) {
      const run = ['chicken-r0c1', 'chicken-r1c0', 'chicken-r0c2', 'chicken-r1c1'];
      frame = run[Math.floor(player.walkCycle * 0.9) % run.length];
    } else frame = 'chicken-r0c0';
    drawSprite(SPRITES[frame], cx, bottomY, H, player.facing < 0);
    // muzzle flash at the gun tip right after firing
    if (player.muzzle > 0 && SPRITES.prop4 && !player.dead) {
      const fx = cx + player.facing * player.w * 0.85;
      drawSprite(SPRITES.prop4, fx, bottomY - H * 0.52, 54, player.facing < 0, Math.min(1, player.muzzle / 0.04));
    }
  }

'''
src = src.replace(old_chicken, new_chicken)

# ---- 7. replace drawRat ----
old_rat = src[src.index('  function drawRat(e) {'):src.index('  function drawFox(e) {')]
new_rat = '''  function drawRat(e) {
    const cx = e.x - camX + e.w / 2;
    const bottomY = e.y - camY + e.h;
    const H = e.h * 1.55;
    let frame;
    if (e.dead) frame = 'rat-r1c2';
    else if (Math.abs(e.vx) > e.speed + 20) frame = 'rat-r0c2'; // lunging charge
    else frame = Math.floor(e.walkCycle * 0.55) % 2 === 0 ? 'rat-r1c0' : 'rat-r0c1';
    ctx.save();
    if (e.flash > 0 && !e.dead) ctx.filter = 'brightness(2.2) saturate(0.4)';
    const faceDir = e.dead ? 1 : (Math.abs(e.vx) > 5 ? Math.sign(e.vx) : e.dir);
    drawSprite(SPRITES[frame], cx, bottomY, H, faceDir < 0);
    ctx.restore();
  }

'''
src = src.replace(old_rat, new_rat)

# ---- 8. replace drawFox ----
old_fox = src[src.index('  function drawFox(e) {'):src.index('  function drawCrow(e) {')]
new_fox = '''  function drawFox(e) {
    const cx = e.x - camX + e.w / 2;
    const bottomY = e.y - camY + e.h;
    const H = e.h * 1.12;
    let frame;
    if (e.dead) frame = 'fox-r1c2';
    else if (e.flash > 0) frame = 'fox-r1c1'; // flinch
    else if (e.telegraph > 0 || e.fireCooldown < 0.5) frame = 'fox-r1c0'; // aiming/shooting
    else if (Math.abs(e.vx) > 5) frame = Math.floor(e.walkCycle * 0.5) % 2 === 0 ? 'fox-r0c0' : 'fox-r0c2';
    else frame = 'fox-r0c1';
    ctx.save();
    if (e.flash > 0 && !e.dead) ctx.filter = 'brightness(1.7)';
    const faceDir = e.dead ? 1 : e.dir;
    drawSprite(SPRITES[frame], cx, bottomY, H, faceDir < 0);
    // telegraph glint at the muzzle while winding up a shot
    if (e.telegraph > 0 && SPRITES.prop4) {
      const fx = cx + e.dir * e.w * 0.75;
      drawSprite(SPRITES.prop4, fx, bottomY - H * 0.5, 30 + (0.45 - e.telegraph) * 60, e.dir < 0, 0.8);
    }
    ctx.restore();
  }

'''
src = src.replace(old_fox, new_fox)

# ---- 9. replace drawCrow ----
old_crow = src[src.index('  function drawCrow(e) {'):src.index('  function drawProjectiles() {')]
new_crow = '''  function drawCrow(e) {
    const cx = e.x - camX + e.w / 2;
    const bottomY = e.y - camY + e.h;
    const H = e.h * 1.5;
    const faceDir = e.state === 'dive' ? Math.sign(e.diveVX) || 1 : e.dir;
    let frame;
    if (e.dead) frame = 'crow-r1c2';
    else if (e.state === 'dive') frame = 'crow-r1c1';
    else frame = Math.floor(e.bobT * 7) % 2 === 0 ? 'crow-r0c0' : 'crow-r1c0';
    ctx.save();
    if (e.flash > 0 && !e.dead) ctx.filter = 'brightness(2.2) saturate(0.4)';
    drawSprite(SPRITES[frame], cx, bottomY, H, faceDir < 0);
    ctx.restore();
  }

'''
src = src.replace(old_crow, new_crow)

# ---- 10. replace drawProjectiles ----
old_proj = src[src.index('  function drawProjectiles() {'):src.index('  function drawPickups() {')]
new_proj = '''  function drawProjectiles() {
    for (const b of bullets) {
      const sx = b.x - camX + 16;
      const sy = b.y - camY + 12;
      const size = 40 * (b.size || 1);
      if (SPRITES.prop6) {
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
      } else {
        ctx.fillStyle = b.tint || '#fff8ea';
        ctx.beginPath();
        ctx.ellipse(sx, sy, 15 * (b.size || 1), 10.5 * (b.size || 1), 0, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    for (const b of enemyBullets) {
      const sx = b.x - camX + 16;
      const sy = b.y - camY + 16;
      const pulse = 44 * (1 + Math.sin(b.glow) * 0.12);
      if (SPRITES.prop5) {
        ctx.save();
        ctx.translate(sx, sy);
        if (b.vx < 0) ctx.scale(-1, 1);
        ctx.shadowColor = '#ff4030';
        ctx.shadowBlur = 14;
        const img = SPRITES.prop5;
        const w = pulse * (img.width / img.height);
        ctx.drawImage(img, -w / 2, -pulse / 2, w, pulse);
        ctx.restore();
      } else {
        ctx.fillStyle = '#ff4030';
        ctx.beginPath();
        ctx.arc(sx, sy, 12, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

'''
src = src.replace(old_proj, new_proj)

# ---- 11. replace drawPickups ----
old_pick = src[src.index('  function drawPickups() {'):src.index('  function drawParticles() {')]
new_pick = '''  function drawPickups() {
    for (const p of pickups) {
      if (p.taken) continue;
      const bobY = Math.sin(p.bob) * 5;
      const sx = p.x - camX + 22;
      const sy = p.y - camY + 44 + bobY;
      if (sx < -40 || sx > viewW + 40) continue;
      const img = p.type === 'heart' ? SPRITES.prop2 : SPRITES.prop0;
      if (img) {
        ctx.save();
        ctx.shadowColor = p.type === 'heart' ? '#ff2a4b' : '#ffd91a';
        ctx.shadowBlur = 10;
        drawSprite(img, sx, sy, 52, false);
        ctx.restore();
      } else {
        ctx.fillStyle = p.type === 'heart' ? '#ff2a4b' : '#ffd91a';
        ctx.beginPath();
        ctx.arc(sx, sy - 22, 16, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

'''
src = src.replace(old_pick, new_pick)

# ---- 12. particles: support image particles (explosions) ----
sub('''  function drawParticles() {
    for (const p of particles) {
      const alpha = 1 - p.age / p.life;
      ctx.globalAlpha = alpha;
      ctx.fillStyle = p.color;
      ctx.fillRect(p.x - camX - p.size / 2, p.y - camY - p.size / 2, p.size, p.size);
    }
    ctx.globalAlpha = 1;
  }''',
'''  function drawParticles() {
    for (const p of particles) {
      const alpha = 1 - p.age / p.life;
      ctx.globalAlpha = alpha;
      if (p.img && SPRITES[p.img]) {
        const img = SPRITES[p.img];
        const grow = p.size * (0.6 + (p.age / p.life) * 0.9);
        const w = grow * (img.width / img.height);
        ctx.drawImage(img, p.x - camX - w / 2, p.y - camY - grow / 2, w, grow);
      } else {
        ctx.fillStyle = p.color;
        ctx.fillRect(p.x - camX - p.size / 2, p.y - camY - p.size / 2, p.size, p.size);
      }
    }
    ctx.globalAlpha = 1;
  }''')

# ---- 13. golden egg explosion spawns a sprite explosion ----
sub('''        if (b.blast) {
          spawnParticles(b.x + 8, b.y + 6, '#ffbf00', 22, 260);
          spawnParticles(b.x + 8, b.y + 6, '#ff6b00', 14, 180);''',
'''        if (b.blast) {
          particles.push({ x: b.x + 8, y: b.y + 6, vx: 0, vy: 0, life: 0.45, age: 0, img: 'prop3', size: 190, color: '#ffbf00' });
          spawnParticles(b.x + 8, b.y + 6, '#ffbf00', 16, 260);
          spawnParticles(b.x + 8, b.y + 6, '#ff6b00', 10, 180);''')

# ---- 14. render decorations + corpses: dead enemies must still draw ----
sub('''      drawEndFlag();
      drawPlatforms();
      drawPickups();''',
'''      drawEndFlag();
      drawDecorations();
      drawPlatforms();
      drawPickups();''')

# ---- 15. title screen: logo image ----
html = open('index.html', encoding='utf-8').read()
html = html.replace('<h1 class="game-title">EGGSECUTIONER</h1>',
                    '<img class="game-logo" src="./assets/logo-tight.png" alt="EGGSECUTIONER" />')
html = html.replace('style.css?v=0.2.4', 'style.css?v=0.3.0').replace('game.js?v=0.2.4', 'game.js?v=0.3.0')
open('index.html', 'w', encoding='utf-8').write(html)

open('game.js', 'w', encoding='utf-8').write(src)
print('patched ok')
