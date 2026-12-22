# Review-batch 3: hold-to-fire, real aim assist, camera bias, WPN translucency, endless shape
src = open('game.js', encoding='utf-8').read()

# ---------- 1. hold-to-fire ----------
# semi-auto (one egg per tap) overcorrected the original autofire complaint:
# holding FIRE is the natural mobile playstyle, and the review playthrough
# showed a player holding fire for 10s kills nothing. Hold-to-fire is still
# fully input-driven — the weapon rate limiter is the pacing mechanism.
old = '''    if (input.shootEdgeT > 0) input.shootEdgeT -= dt;
    if (input.shootEdgeT > 0 && player.fireCooldown <= 0 && !player.dead) {
      input.shootEdgeT = 0;'''
new = '''    if (input.shootEdgeT > 0) input.shootEdgeT -= dt;
    if ((input.shoot || input.shootEdgeT > 0) && player.fireCooldown <= 0 && !player.dead) {
      input.shootEdgeT = 0;'''
assert old in src, 'fire gate not found'
src = src.replace(old, new, 1)
print('ok: hold-to-fire')

# ---------- 2. real aim assist ----------
# enemies on platforms above the shot line were outside the assist window
# entirely (240px vertical, 0.45x cap): running right and shooting hit nothing.
# widen the cone and let shots angle steeply enough to matter.
old = '''        for (const e of enemies) {
          if (e.dead) continue;
          const edx = (e.x + e.w / 2) - (player.x + player.w / 2);
          if (Math.sign(edx) !== player.facing || Math.abs(edx) > 660 || Math.abs(edx) < 40) continue;
          const edy = (e.y + e.h * 0.55) - (by + 12);
          if (Math.abs(edy) > 240) continue;'''
new = '''        for (const e of enemies) {
          if (e.dead) continue;
          const edx = (e.x + e.w / 2) - (player.x + player.w / 2);
          if (Math.sign(edx) !== player.facing || Math.abs(edx) > 780 || Math.abs(edx) < 40) continue;
          const edy = (e.y + e.h * 0.55) - (by + 12);
          if (Math.abs(edy) > 420) continue;'''
assert old in src, 'assist window not found'
src = src.replace(old, new, 1)

old = '''          assistVy = bestEdy / Math.max(bestT, 0.06);
          const cap = weapon.speed * 0.45;'''
new = '''          assistVy = bestEdy / Math.max(bestT, 0.06);
          const cap = weapon.speed * 0.72;'''
assert old in src, 'assist cap not found'
src = src.replace(old, new, 1)
print('ok: aim assist widened (780px range, 420px vertical, 0.72x cap)')

# ---------- 3. camera bias: less dead dirt ----------
old = '''    const targetY = Math.max(0, Math.min(Math.max(0, groundBottom - LOGICAL_H), player.y - LOGICAL_H * 0.52));'''
new = '''    // bias upward: ground-level play used to pin camY at max, leaving the
    // bottom ~28% of the screen as empty dirt. 640 shows enough pit depth
    // to read falls while keeping the playfield dominant.
    const targetY = Math.max(0, Math.min(640, player.y - LOGICAL_H * 0.52));'''
assert old in src, 'camera bias not found'
src = src.replace(old, new, 1)
print('ok: camera bias raised')

# ---------- 4. endless scaling shape ----------
# +12% compounding HP made wave 15 a bullet-sponge slog; flatten HP post-10,
# move the pressure into speed instead. corn shower capped so endless isn't
# a bypass around the one-time-corn economy.
old = '''      // waves harden as they go — this is the difficulty curve of the mode
      if (type !== 'boss') e.hp = Math.ceil(e.hp * (1 + (endless.wave - 1) * 0.12));'''
new = '''      // waves harden as they go — HP compounding flattens after wave 10 so
      // late waves are fast pressure instead of bullet sponges
      if (type !== 'boss') {
        const hpMul = endless.wave <= 10 ? 1 + (endless.wave - 1) * 0.12 : 2.08 + (endless.wave - 10) * 0.05;
        e.hp = Math.ceil(e.hp * hpMul);
        if (endless.wave > 8) e.speed = Math.min(e.speed * (1 + (endless.wave - 8) * 0.06), e.speed * 1.6);
      }'''
assert old in src, 'endless scaling not found'
src = src.replace(old, new, 1)

# corn shower: stops after wave 12 (max ~36 bonus corn per run — a reward,
# not a farm that bypasses the one-time-corn economy)
old = '''      if (!endless.pending && endless.wave > 0) {
        // wave cleared: corn shower + heart every third wave
        endless.pending = true;
        for (let i = 0; i < 3; i++) {
          pickups.push({ type: 'corn', x: player.x - 60 + i * 60, y: player.y - 30, taken: false, bob: 0 });
        }
        if (endless.wave % 3 === 0) {
          pickups.push({ type: 'heart', x: player.x + 120, y: player.y - 30, taken: false, bob: 0 });
        }
      }'''
new = '''      if (!endless.pending && endless.wave > 0) {
        // wave cleared: corn shower (capped at wave 12 — a reward, not a farm)
        // + heart every third wave
        endless.pending = true;
        if (endless.wave <= 12) {
          for (let i = 0; i < 3; i++) {
            pickups.push({ type: 'corn', x: player.x - 60 + i * 60, y: player.y - 30, taken: false, bob: 0 });
          }
        }
        if (endless.wave % 3 === 0) {
          pickups.push({ type: 'heart', x: player.x + 120, y: player.y - 30, taken: false, bob: 0 });
        }
      }'''
assert old in src, 'corn shower not found'
src = src.replace(old, new, 1)
print('ok: endless scaling flattened + speed pressure + corn cap')

src = src.replace("const GAME_VERSION = '0.7.3';", "const GAME_VERSION = '0.8.0';")
open('game.js', 'w', encoding='utf-8').write(src)

# ---------- style.css: WPN button translucency ----------
css = open('style.css', encoding='utf-8').read()
old = '''.weapon-button {
  width: 60px;
  height: 60px;
  font-size: 0.8rem;
  align-self: flex-start;
  margin-bottom: 46px;
  background: linear-gradient(160deg, #8a6fe8, #4a2fa8);
}'''
new = '''.weapon-button {
  width: 60px;
  height: 60px;
  font-size: 0.8rem;
  align-self: flex-start;
  margin-bottom: 46px;
  /* translucent like the other touch buttons — opaque purple was covering
     ground-level enemies approaching from the right */
  background: linear-gradient(160deg, rgba(138, 111, 232, 0.55), rgba(74, 47, 168, 0.55));
}'''
assert old in css, 'weapon button not found'
css = css.replace(old, new, 1)
open('style.css', 'w', encoding='utf-8').write(css)
print('ok: WPN translucency')

# ---------- index.html version refs ----------
html = open('index.html', encoding='utf-8').read()
html = html.replace('game.js?v=0.7.3', 'game.js?v=0.8.0').replace('cloud.js?v=0.7.3', 'cloud.js?v=0.8.0')
html = html.replace('content="0.7.3"', 'content="0.8.0"')
open('index.html', 'w', encoding='utf-8').write(html)

# ---------- sw.js: keep cache version in lockstep (single manual sync point) ----------
sw = open('sw.js', encoding='utf-8').read()
sw = sw.replace("const CACHE = 'eggsec-v072';", "const CACHE = 'eggsec-v080'; // MUST match GAME_VERSION in game.js — bump both together")
open('sw.js', 'w', encoding='utf-8').write(sw)
print('ok: versions bumped to 0.8.0 everywhere')
print('ALL PATCHES APPLIED')
