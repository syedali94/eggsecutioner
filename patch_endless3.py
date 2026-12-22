# -*- coding: utf-8 -*-
import io
c = io.open('game.js', encoding='utf-8').read()
n = 0
def rep(old, new):
    global c, n
    assert old in c, 'MISSING: ' + old[:90]
    c = c.replace(old, new, 1)
    n += 1

# ---------- 1. biome state on endless start ----------
rep("""    endless.terrainRng = dailySeed ? mulberry32(seedToInt(dailySeed + ':terrain')) : Math.random;
    endless.genX = level.width;""",
"""    endless.terrainRng = dailySeed ? mulberry32(seedToInt(dailySeed + ':terrain')) : Math.random;
    endless.genX = level.width;
    // biome bands: the backdrop shifts as you push deeper — barnyard first,
    // then any of the eight worlds in seeded order
    endless.biomes = [{ x0: 0, bg: 0 }];
    endless.nextBiomeX = 2400 + endless.terrainRng() * 1200;""")

# ---------- 2. biome band assignment inside terrain generation ----------
rep("""      endless.genX += seg;
    }
    ground.w = endless.genX + 800;
    level.width = endless.genX + 800;""",
"""      endless.genX += seg;
      if (endless.genX >= endless.nextBiomeX) {
        const curBg = endless.biomes[endless.biomes.length - 1].bg;
        let nb = curBg;
        while (nb === curBg) nb = Math.floor(rnd() * 8);
        endless.biomes.push({ x0: endless.genX, bg: nb });
        endless.nextBiomeX = endless.genX + 2400 + rnd() * 1200;
      }
    }
    ground.w = endless.genX + 800;
    level.width = endless.genX + 800;""")

# NOTE: taken pickups are NOT pruned anymore — they must persist so they can
# respawn for a player who backtracks
rep("""    enemies = enemies.filter((e) => !(e.dead && e.x < player.x - 2600));
    pickups = pickups.filter((p) => !(p.taken && p.x < player.x - 2600));
  }""",
"""    enemies = enemies.filter((e) => !(e.dead && e.x < player.x - 2600));
    // resource regeneration: hearts and corn you hoovered hours ago grow back
    // — without this, backtracking in a long defense is a death sentence
    for (const p of pickups) {
      if (p.taken && p.takenAt !== undefined && elapsed - p.takenAt > 18 + (Math.floor(p.x) % 9)) {
        p.taken = false;
        p.takenAt = undefined;
        p.bob = 0;
      }
    }
  }""")

# ---------- 3. stamp takenAt when a pickup is consumed in endless ----------
rep("""      if (!player.dead && overlaps(player, box)) {
        p.taken = true;
        audio.pickup();""",
"""      if (!player.dead && overlaps(player, box)) {
        p.taken = true;
        if (endless.active) p.takenAt = elapsed;
        audio.pickup();""")

# ---------- 4. biome-aware background rendering ----------
rep("""  function drawBackground() {
    const strip = BGSTRIPS[levelIndex];
    if (strip) {""",
"""  function drawBackground() {
    if (endless.active && endless.biomes && endless.biomes.length) {
      // endless biomes: each band of the infinite walk gets its own backdrop.
      // parallax-mapped clipping keeps the world continuous — crossing a band
      // boundary reads as walking into a new region
      for (let i = 0; i < endless.biomes.length; i++) {
        const seg = endless.biomes[i];
        const x1 = i + 1 < endless.biomes.length ? endless.biomes[i + 1].x0 : Infinity;
        const sx0 = (seg.x0 - camX) * 0.25;
        const sx1 = x1 === Infinity ? viewW + 200 : (x1 - camX) * 0.25;
        if (sx1 < -50 || sx0 > viewW + 50) continue;
        const strip = BGSTRIPS[seg.bg];
        if (!strip) continue;
        const scaleBg = LOGICAL_H / strip.height;
        const bw = strip.width * scaleBg;
        ctx.save();
        ctx.beginPath();
        ctx.rect(Math.max(-10, sx0), 0, Math.min(viewW + 20, sx1) - Math.max(-10, sx0) + 2, LOGICAL_H);
        ctx.clip();
        const off = -((camX * 0.25) % bw);
        for (let x = off - bw; x < viewW + bw; x += bw) {
          ctx.drawImage(strip, x, -camY * 0.25, bw, LOGICAL_H + camY * 0.25 + 200);
        }
        ctx.restore();
      }
      return;
    }
    const strip = BGSTRIPS[levelIndex];
    if (strip) {""")

# ---------- 5. biome-aware decorations in endless ----------
rep("""    const kinds = levelIndex === 1
      ? ['env3', 'env4', 'env5', 'env4', 'env3', 'env5']
      : ['env7', 'env8', 'env7', 'env8', 'env7', 'env8'];
    const spacing = 640;
    for (let wx = Math.floor((camX - 100) / spacing) * spacing; wx < camX + viewW + 200; wx += spacing) {""",
"""    const kinds = levelIndex === 1
      ? ['env3', 'env4', 'env5', 'env4', 'env3', 'env5']
      : ['env7', 'env8', 'env7', 'env8', 'env7', 'env8'];
    const spacing = 640;
    for (let wx = Math.floor((camX - 100) / spacing) * spacing; wx < camX + viewW + 200; wx += spacing) {
      let kk = kinds;
      if (endless.active && endless.biomes) {
        // decoration flavor follows the biome band underfoot
        let bg = 0;
        for (const seg of endless.biomes) { if (wx >= seg.x0) bg = seg.bg; else break; }
        kk = bg % 2 === 1
          ? ['env3', 'env4', 'env5', 'env4', 'env3', 'env5']
          : ['env7', 'env8', 'env7', 'env8', 'env7', 'env8'];
      }""")

rep("""      const idx = Math.abs(Math.floor(wx / spacing)) % kinds.length;
      const img = SPRITES[kinds[idx]];""",
"""      const idx = Math.abs(Math.floor(wx / spacing)) % kk.length;
      const img = SPRITES[kk[idx]];""")

rep("""      const h = kinds[idx].startsWith('env3') || kinds[idx] === 'env5' ? 190 : kinds[idx] === 'env4' ? 170 : 110;""",
"""      const h = kk[idx].startsWith('env3') || kk[idx] === 'env5' ? 190 : kk[idx] === 'env4' ? 170 : 110;""")

# ---------- 6. boss rounds every 5 waves ----------
rep("""  function spawnWave() {
    endless.wave++;
    const comp = waveComposition(endless.wave);""",
"""  function spawnWave() {
    endless.wave++;
    const bossRound = endless.wave % 5 === 0;
    let comp = waveComposition(endless.wave);
    if (bossRound) comp = comp.slice(0, Math.ceil(comp.length / 2)); // escort, not an army""")

rep("""      enemies.push(e);
    }
    updateHud();
    audio.blip(300, 0.3, 'square', 0.1, 200);
  }""",
"""      enemies.push(e);
    }
    if (bossRound) {
      // every fifth wave the syndicate sends a mech — tank, harvester, then
      // the commander, rotating, hardening with each appearance
      const mech = ['tank', 'harvester', 'foxcommander'][(Math.floor(endless.wave / 5) - 1) % 3];
      const bx = Math.min(level.width - 400, player.x + 700);
      const boss = makeEnemy({
        type: 'boss', x: bx, y: 900, mech,
        patrol: [Math.max(80, player.x - 900), Math.min(level.width - 80, player.x + 1500)]
      });
      const hpMul = 1 + endless.wave * 0.06;
      boss.hp = Math.ceil(boss.hp * hpMul);
      boss.maxHp = boss.hp;
      enemies.push(boss);
      audio.blip(110, 0.6, 'sawtooth', 0.14, -60);
      shake(9, 0.5);
    }
    updateHud();
    audio.blip(300, 0.3, 'square', 0.1, 200);
  }""")

io.open('game.js', 'w', encoding='utf-8', newline='').write(c)
print('endless features ok,', n, 'replacements')
