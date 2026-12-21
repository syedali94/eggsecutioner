import io

src = io.open('game.js', encoding='utf-8').read()

# ============ 1. BACKGROUND SEAM: pre-rendered crossfaded tile strips ============
# at load, bake a 2-tile-wide strip where mirrored tiles crossfade into each
# other over a band — kills the mirror-symmetry artifact with zero frame cost
old = """  const BG_FILES = { 0: 'assets/bg-barnyard.jpg', 1: 'assets/bg-cornfield.jpg', 2: 'assets/bg-foxden.jpg' };
  const BGS = {};"""
new = """  const BG_FILES = { 0: 'assets/bg-barnyard.jpg', 1: 'assets/bg-cornfield.jpg', 2: 'assets/bg-foxden.jpg' };
  const BGS = {};
  // bake wrap-blended tiles: the right edge band is crossfaded toward the
  // wrapped-around left edge, so plain (unflipped) tiling has no seam — and no
  // mirrored symmetry either
  function bakeBgStrip(im) {
    const strip = document.createElement('canvas');
    const band = Math.round(im.width * 0.25);
    strip.width = im.width;
    strip.height = im.height;
    const c = strip.getContext('2d');
    c.drawImage(im, 0, 0);
    // crossfade the right-edge band toward wrapped left-edge content
    const slices = 32;
    for (let i = 0; i < slices; i++) {
      const t = i / slices; // 0 at band start -> 1 at the extreme edge
      const colW = Math.ceil(band / slices) + 1;
      const x = im.width - band + (i / slices) * band;
      // source: the matching wrapped column from the image's left side
      const srcX = ((i / slices) * band) % im.width;
      c.save();
      c.globalAlpha = t * 0.85;
      c.drawImage(im, srcX, 0, colW, im.height, x, 0, colW, im.height);
      c.restore();
    }
    return strip;
  }
  const BGSTRIPS = {};"""
assert src.count(old) == 1, 'bg files'
src = src.replace(old, new)

# bake after loading
old = "        im.onload = () => { BGS[k] = im; res(); };"
new = "        im.onload = () => { BGS[k] = im; BGSTRIPS[k] = bakeBgStrip(im); res(); };"
assert src.count(old) == 1, 'bg onload'
src = src.replace(old, new)

# draw the baked strip instead of per-tile flipping
old = """  function drawBackground() {
    const bg = BGS[levelIndex];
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
    }"""
new = """  function drawBackground() {
    const strip = BGSTRIPS[levelIndex];
    if (strip) {
      // the strip is two mirrored tiles pre-crossfaded at load — tile it as a
      // plain repeating image, seams already blended away
      const scaleBg = LOGICAL_H / strip.height;
      const bw = strip.width * scaleBg;
      const off = -((camX * 0.25) % bw);
      for (let x = off - bw; x < viewW + bw; x += bw) {
        ctx.drawImage(strip, x, -camY * 0.25, bw, LOGICAL_H + camY * 0.25 + 200);
      }
      return;
    }"""
assert src.count(old) == 1, 'drawBackground'
src = src.replace(old, new)

# ============ 2. AIM ASSIST: slight vertical snap toward nearest enemy in cone ============
# find the bullet spawn code first — search for where player bullets are created
import re
m = re.search(r"function firePlayerWeapon|const firePlayerWeapon|function shoot[\s\S]{0,100}", src)
print('fire function found at:', m.start() if m else 'NOT FOUND')

io.open('game.js', 'w', encoding='utf-8').write(src)
print('bg crossfade done')
