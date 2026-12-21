# Review-batch 2 fixes: version badge, rotate hint, theme-color, boss HP, play gate, SW
import re

# ---------- index.html ----------
html = open('index.html', encoding='utf-8').read()

# 1. version badge must exist BEFORE game.js executes — it was after the script
#    tag, so getElementById returned null and the badge sat stuck on "v?" forever
badge = '    <div id="versionBadge" style="position:fixed;bottom:6px;right:10px;font:600 12px system-ui;color:rgba(255,255,255,0.45);z-index:5;pointer-events:none;">v?</div>\n'
assert badge in html
html = html.replace(badge, '')
html = html.replace(
    '  <meta name="game-version" content="0.7.1" />',
    badge.strip() + '\n  <meta name="game-version" content="0.7.2" />'
)

# 2. duplicate theme-color — keep the dark one, drop the green
html = html.replace('  <meta name="theme-color" content="#3fae4a" />\n', '')

# 3. disable Play until assets are ready (loading overlap fix)
html = html.replace(
    '<button id="playButton" class="primary-button" type="button">Play</button>',
    '<button id="playButton" class="primary-button" type="button" disabled>Loading…</button>'
)

# version bumps for cache busting
html = html.replace('game.js?v=0.7.1', 'game.js?v=0.7.2')
html = html.replace('cloud.js?v=0.7.1', 'cloud.js?v=0.7.2')
open('index.html', 'w', encoding='utf-8').write(html)
print('index.html: badge ordering, theme-color, play gate, version refs')

# ---------- style.css ----------
css = open('style.css', encoding='utf-8').read()
# 4. rotate hint must persist until the orientation actually changes — fading out
#    after 6s abandons the player to sideways text with zero guidance
css = css.replace('    animation: rotateHintFade 6s forwards;\n', '')
# the keyframes can stay (unused) or go — remove cleanly
css = re.sub(r'@keyframes rotateHintFade \{[^}]*\}[^}]*\}\n', '', css)
open('style.css', 'w', encoding='utf-8').write(css)
print('style.css: rotate hint persistent')

# ---------- game.js ----------
src = open('game.js', encoding='utf-8').read()

# 5. boss HP 24 -> 45: golden egg (10.8 dps) killed the tank in ~2.2s, skipping
#    the entire phase arc before the ram ever happened
src = src.replace(
    'w: 300, h: 230, hp: 24, maxHp: 24, speed: 110, damage: 20, bulletDamage: 18,',
    'w: 300, h: 230, hp: 45, maxHp: 45, speed: 110, damage: 20, bulletDamage: 18,'
)

# 6. enable Play once assets land
old = 'Promise.all(jobs).then(() => { assetsReady = true; });'
new = '''Promise.all(jobs).then(() => {
      assetsReady = true;
      const pb = document.getElementById('playButton');
      if (pb) { pb.disabled = false; pb.textContent = 'Play'; }
    });'''
assert old in src
src = src.replace(old, new, 1)

src = src.replace("const GAME_VERSION = '0.7.1';", "const GAME_VERSION = '0.7.2';")
open('game.js', 'w', encoding='utf-8').write(src)
print('game.js: boss hp 45, play gate wired, version 0.7.2')

# ---------- sw.js ----------
sw = open('sw.js', encoding='utf-8').read()
# 7. cache name must track the game version or returning players hold stale assets;
#    cloud.js is core game code now and belongs in the precache
sw = sw.replace("const CACHE = 'eggsec-v041';", "const CACHE = 'eggsec-v072';")
sw = sw.replace(
    "const CORE = ['./', './index.html', './style.css', './game.js', './manifest.json'];",
    "const CORE = ['./', './index.html', './style.css', './game.js', './cloud.js', './manifest.json'];"
)
open('sw.js', 'w', encoding='utf-8').write(sw)
print('sw.js: cache v072, cloud.js precached')
print('ALL PATCHES APPLIED')
