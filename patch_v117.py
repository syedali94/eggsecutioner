# v1.1.7 — microscopic-test defect fixes B1-B7, U2-U4
import io, re

g = io.open('game.js', encoding='utf-8').read()
def rep(old, new, label):
    global g
    assert old in g, 'MISSING: ' + label
    g = g.replace(old, new, 1)
    print('ok:', label)

# ---- B1: hint — shorter lifetime, top-center placement out of the combat lane ----
rep("""  function drawControlHints() {
    if (mode !== 'playing' || elapsed > 6.5) return;
    const alpha = elapsed > 5.5 ? (6.5 - elapsed) : 1;""",
    """  function drawControlHints() {
    if (mode !== 'playing' || elapsed > 4.6) return;
    const alpha = elapsed > 3.6 ? (4.6 - elapsed) : 1;""",
    'hint timing')
rep("""    const w = 520;
    const x = viewW / 2;
    const y = LOGICAL_H - 340;""",
    """    const w = 520;
    const x = viewW / 2;
    const y = 128;""",
    'hint position')

# ---- B2: endless biome seams — crossfade bands instead of hard cuts ----
rep("""        ctx.save();
        ctx.beginPath();
        ctx.rect(Math.max(-10, sx0), 0, Math.min(viewW + 20, sx1) - Math.max(-10, sx0) + 2, LOGICAL_H);
        ctx.clip();
        const off = -((camX * 0.25) % bw);
        for (let x = off - bw; x < viewW + bw; x += bw) {
          ctx.drawImage(strip, x, -camY * 0.25, bw, LOGICAL_H + camY * 0.25 + 200);
        }
        ctx.restore();""",
    """        // crossfade at band seams: each strip overdraws FADE px into the next
        // band, and the strip on top ramps its alpha in across that zone — the
        // boundary reads as a landscape dissolving into the next region
        const FADE = 110;
        const left = Math.max(-10, sx0);
        const right = Math.min(viewW + 20, sx1 + FADE) + 2;
        const width = right - left;
        if (width <= 0) continue;
        const off = -((camX * 0.25) % bw);
        const seamVisible = i > 0 && sx0 > -10;
        const slices = seamVisible ? 22 : 1;
        for (let s = 0; s < slices; s++) {
          const slx = left + (width * s) / slices;
          const slw = width / slices + 1.5;
          let alpha = 1;
          if (seamVisible) {
            const mid = slx - sx0 + slw / 2;
            if (mid < FADE) alpha = Math.max(0.04, mid / FADE);
          }
          ctx.save();
          ctx.globalAlpha = alpha;
          ctx.beginPath();
          ctx.rect(slx, 0, slw, LOGICAL_H);
          ctx.clip();
          for (let x = off - bw; x < viewW + bw; x += bw) {
            ctx.drawImage(strip, x, -camY * 0.25, bw, LOGICAL_H + camY * 0.25 + 200);
          }
          ctx.restore();
        }""",
    'biome crossfade')

# ---- B3: wave indicator — right-aligned under the pause button, clear of the HUD pill ----
rep("""      ctx.fillText(alive > 0 ? alive + ' attackers left' : 'wave clear — breathe', viewW / 2, 94);""",
    """      ctx.fillText(alive > 0 ? alive + ' attackers left' : 'wave clear — breathe', viewW - 78, 112);""",
    'attackers reposition')
# find the WAVE label line above it — check context
import re as _re
m = _re.search(r"ctx\.fillText\(label, viewW / 2, (\d+)\);", g)
if m:
    g = g.replace(m.group(0), m.group(0).replace('viewW / 2', 'viewW - 78').replace(', ' + m.group(1) + ')', ', 90)'), 1)
    print('ok: wave label reposition')
else:
    print('WARN: wave label line not found — inspect manually')

# ---- B4: endless kill target reads as infinity, not a fake campaign target ----
rep("""    ui.killTarget.textContent = level ? level.killTarget : 0;""",
    """    ui.killTarget.textContent = endless.active ? '\u221e' : (level ? level.killTarget : 0);""",
    'endless kill target')

# ---- B6: patrol inset — enemies no longer stand half-off platform edges ----
rep("""    lvl.enemies = lvl.enemies.map((e) => ({ ...e, x: e.x * WORLD_SCALE, y: e.y * WORLD_SCALE, patrol: e.patrol ? e.patrol.map((v) => v * WORLD_SCALE) : undefined }));""",
    """    lvl.enemies = lvl.enemies.map((e) => ({ ...e, x: e.x * WORLD_SCALE, y: e.y * WORLD_SCALE, patrol: e.patrol ? [e.patrol[0] * WORLD_SCALE + 26, e.patrol[1] * WORLD_SCALE - 26] : undefined }));""",
    'patrol inset')

# ---- U2: camera leads upward when the player jumps ----
rep("""    const targetY = Math.max(0, Math.min(640, player.y - LOGICAL_H * 0.52));""",
    """    const airLead = (!player.grounded && player.vy < -80) ? 96 : 0;
    const targetY = Math.max(0, Math.min(640, player.y - airLead - LOGICAL_H * 0.52));""",
    'camera air lead')

# ---- U3: boss bar — narrower, shifted right clear of the HUD pill ----
rep("""    const w = Math.min(520, viewW - 120);
    const x = (viewW - w) / 2;
    const y = 64;""",
    """    const w = Math.min(400, viewW - 320);
    const x = viewW * 0.5 + 60 - w / 2 + (viewW * 0.5 - 60 - w) / 2;
    const y = 64;""",
    'boss bar geometry')
rep("""    ctx.fillText({ tank: 'THE GENERAL', harvester: 'THE ENFORCER', foxcommander: 'THE FOX COMMANDER' }[boss.mech] || 'THE GENERAL', viewW / 2, y - 4);""",
    """    ctx.fillText({ tank: 'THE GENERAL', harvester: 'THE ENFORCER', foxcommander: 'THE FOX COMMANDER' }[boss.mech] || 'THE GENERAL', x + w / 2, y - 4);""",
    'boss bar label centering')

# ---- U4: endless platforms stay below the HUD zone ----
rep("""        const py = 760 + rnd() * 260;""",
    """        const py = 880 + rnd() * 180;""",
    'platform height cap')

# ---- version ----
g = re.sub(r"GAME_VERSION = '[^']+'", "GAME_VERSION = '1.1.7'", g, count=1)
print('ok: version')
io.open('game.js', 'w', encoding='utf-8', newline='\n').write(g)

# ---- B5: pause panel fits short screens ----
c = io.open('style.css', encoding='utf-8').read()
c += """
/* v1.1.7 — pause panel compaction on short landscape screens */
@media (max-height: 430px) {
  .pause-panel { max-height: 94vh; overflow-y: auto; padding: 12px 20px; gap: 6px; }
  .pause-panel h2 { font-size: 1.3rem; margin: 2px 0 4px; }
  .pause-panel button { padding: 8px 10px; font-size: 0.85rem; min-height: 0; }
}
"""
io.open('style.css', 'w', encoding='utf-8', newline='\n').write(c)
print('ok: pause css')

h = io.open('index.html', encoding='utf-8').read()
h = h.replace('game.js?v=1.1.6', 'game.js?v=1.1.7').replace('style.css?v=1.1.6', 'style.css?v=1.1.7').replace('cloud.js?v=1.1.6', 'cloud.js?v=1.1.7')
io.open('index.html', 'w', encoding='utf-8', newline='\n').write(h)
s = io.open('sw.js', encoding='utf-8').read()
s = s.replace('eggsec-v116', 'eggsec-v117')
io.open('sw.js', 'w', encoding='utf-8', newline='\n').write(s)
print('ok: versions bumped')
print('ALL APPLIED')
