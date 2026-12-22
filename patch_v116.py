# v1.1.6 — new chicken art, level tile thumbnails, armory header, version bump
import io

# ---------- game.js ----------
g = io.open('game.js', encoding='utf-8').read()
def rep(old, new, label):
    global g
    assert old in g, 'MISSING: ' + label
    g = g.replace(old, new, 1)
    print('ok:', label)

# 1) load new chicken frames
rep("""    'wpn-egg', 'wpn-kernel', 'wpn-scrambler', 'wpn-hardboiled', 'wpn-golden', 'wpn-drumstick', 'wpn-heatlamp',""",
    """    'ck-idle', 'ck-walk1', 'ck-walk2', 'ck-flap', 'ck-hurt', 'ck-sprint', 'ck-dead', 'ck-aim', 'ck-celebrate',
    'wpn-egg', 'wpn-kernel', 'wpn-scrambler', 'wpn-hardboiled', 'wpn-golden', 'wpn-drumstick', 'wpn-heatlamp',""",
    'sprite list')

# 2) frame mapping — prefer new art, fall back to old
rep("""    let frame;
    if (player.dead) frame = 'chicken-r2c2';
    else if (player.invincible > 0.8) frame = 'chicken-r2c1'; // hurt recoil, first moments after a hit
    else if (!player.grounded) frame = 'chicken-r2c0'; // flap
    else if (Math.abs(player.vx) > 30) {
      const run = ['chicken-r0c1', 'chicken-r1c0', 'chicken-r0c2', 'chicken-r1c1'];
      frame = run[Math.floor(player.walkCycle * 0.9) % run.length];
    } else frame = 'chicken-r0c0';""",
    """    const ck = (n, fallback) => SPRITES[n] ? n : fallback;
    let frame;
    if (player.dead) frame = ck('ck-dead', 'chicken-r2c2');
    else if (player.invincible > 0.8) frame = ck('ck-hurt', 'chicken-r2c1'); // hurt recoil, first moments after a hit
    else if (!player.grounded) frame = ck('ck-flap', 'chicken-r2c0'); // flap
    else if (Math.abs(player.vx) > 30) {
      const run = SPRITES['ck-walk1'] ? ['ck-walk1', 'ck-sprint', 'ck-walk2', 'ck-sprint']
        : ['chicken-r0c1', 'chicken-r1c0', 'chicken-r0c2', 'chicken-r1c1'];
      frame = run[Math.floor(player.walkCycle * 0.9) % run.length];
    }
    else if (input.shoot && SPRITES['ck-aim']) frame = 'ck-aim'; // leaned-in firing stance
    else frame = ck('ck-idle', 'chicken-r0c0');""",
    'frame mapping')

# 3) tile art backgrounds — level tiles
rep("tile.style.background = `linear-gradient(160deg, ${L.tileColors[0]}, ${L.tileColors[1]})`;",
    """tile.style.background = `linear-gradient(rgba(8,10,20,0.18), rgba(8,10,20,0.62)), url('assets/tiles/tile-${i}.jpg') center/cover, linear-gradient(160deg, ${L.tileColors[0]}, ${L.tileColors[1]})`;""",
    'campaign tile art')

# 4) endless + daily tiles — same treatment
rep("""    etile.className = 'level-tile endless-tile';
    const best = save.endlessBest || 0;""",
    """    etile.className = 'level-tile endless-tile';
    etile.style.background = `linear-gradient(rgba(8,10,20,0.18), rgba(8,10,20,0.62)), url('assets/tiles/tile-coop.jpg') center/cover`;
    const best = save.endlessBest || 0;""",
    'coop tile art')
rep("""    dtile.className = 'level-tile daily-tile';
    const today = todaySeed();""",
    """    dtile.className = 'level-tile daily-tile';
    dtile.style.background = `linear-gradient(rgba(8,10,20,0.18), rgba(8,10,20,0.62)), url('assets/tiles/tile-daily.jpg') center/cover`;
    const today = todaySeed();""",
    'daily tile art')

# 5) version bump
import re
g = re.sub(r"GAME_VERSION = '[^']+'", "GAME_VERSION = '1.1.6'", g, count=1)
print('ok: version')
io.open('game.js', 'w', encoding='utf-8', newline='\n').write(g)

# ---------- index.html ----------
h = io.open('index.html', encoding='utf-8').read()
# armory header art
old = """        <h2>The Armory</h2>
        <p class="armory-corn">"""
new = """        <img class="armory-header-img" src="assets/armory-header.jpg" alt="" />
        <h2>The Armory</h2>
        <p class="armory-corn">"""
assert old in h, 'MISSING: armory header'
h = h.replace(old, new, 1)
print('ok: armory header')
h = h.replace('game.js?v=1.1.5', 'game.js?v=1.1.6').replace('style.css?v=1.1.5', 'style.css?v=1.1.6').replace('cloud.js?v=1.1.5', 'cloud.js?v=1.1.6')
io.open('index.html', 'w', encoding='utf-8', newline='\n').write(h)

# ---------- style.css ----------
c = io.open('style.css', encoding='utf-8').read()
# text legibility over art + armory header styling
c += """
/* v1.1.6 — tile art legibility + armory header */
.level-tile span { text-shadow: 0 2px 6px rgba(0,0,0,.9), 0 0 3px rgba(0,0,0,.8); }
.level-tile .level-name { text-shadow: 0 2px 6px rgba(0,0,0,.95), 0 0 4px rgba(0,0,0,.9); }
.armory-header-img { width: calc(100% + 48px); margin: -20px -24px 8px; border-radius: 18px 18px 0 0; display: block; max-height: 148px; object-fit: cover; object-position: center 38%; }
"""
io.open('style.css', 'w', encoding='utf-8', newline='\n').write(c)
print('ok: css')

# ---------- sw.js cache ----------
s = io.open('sw.js', encoding='utf-8').read()
s = s.replace('eggsec-v115', 'eggsec-v116')
io.open('sw.js', 'w', encoding='utf-8', newline='\n').write(s)
print('ok: sw')
print('ALL SECTIONS APPLIED')
