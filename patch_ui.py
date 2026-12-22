# v0.9.0 UI mega-patch — reviewer round 3
import re

# ============ index.html ============
html = open('index.html', encoding='utf-8').read()

# 1. Google display font (Bungee) — progressive enhancement, falls back to system-ui offline
old = '  <link rel="stylesheet" href="./style.css?v=0.4.0" />'
new = '''  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bungee&display=swap" />
  <link rel="stylesheet" href="./style.css?v=0.9.0" />'''
assert old in html
html = html.replace(old, new, 1)

# 2. HUD: sprite icons + health bar + clearer weapon badge
old = '''      <div class="hud-top-left">
        <div id="weaponBadge" class="weapon-badge"><span id="weaponIcon">EGG</span></div>
        <div class="hud-stat"><span class="hud-icon skull"></span><strong id="killCount">0</strong>/<span id="killTarget">0</span></div>
        <div class="hud-stat"><span class="hud-icon heart"></span><strong id="healthValue">100</strong></div>
        <div class="hud-stat corn-stat"><span class="hud-icon corn"></span><strong id="cornCount">0</strong></div>
      </div>'''
new = '''      <div class="hud-top-left">
        <div id="weaponBadge" class="weapon-badge"><img class="wb-egg" src="assets/frames/prop6.png" alt="" /><span id="weaponIcon">EGG</span></div>
        <div class="hud-stat" id="killStat"><img class="hud-img" src="assets/frames/rat-r0c0.png" alt="enemies" /><strong id="killCount">0</strong>/<span id="killTarget">0</span></div>
        <div class="hud-stat hud-health"><img class="hud-img" src="assets/frames/prop2.png" alt="health" /><div class="hp-bar"><div id="hpBarFill" class="hp-fill"></div></div><strong id="healthValue">100</strong></div>
        <div class="hud-stat corn-stat"><img class="hud-img" src="assets/frames/prop0.png" alt="corn" /><strong id="cornCount">0</strong></div>
      </div>'''
assert old in html
html = html.replace(old, new, 1)

# 3. Touch buttons: icons instead of plain text
old = '''        <button id="touchWeapon" class="control-button weapon-button" type="button" aria-label="Switch weapon">WPN</button>
        <button id="touchShoot" class="control-button shoot-button" type="button" aria-label="Shoot">FIRE</button>
        <button id="touchJump" class="control-button jump-button" type="button" aria-label="Jump">UP</button>'''
new = '''        <button id="touchWeapon" class="control-button weapon-button" type="button" aria-label="Switch weapon"><span class="cb-icon">&#8646;</span><span class="cb-label">WPN</span></button>
        <button id="touchShoot" class="control-button shoot-button" type="button" aria-label="Shoot"><img class="cb-egg" src="assets/frames/prop6.png" alt="" /><span class="cb-label">FIRE</span></button>
        <button id="touchJump" class="control-button jump-button" type="button" aria-label="Jump"><span class="cb-icon">&#8679;</span><span class="cb-label">JUMP</span></button>'''
assert old in html
html = html.replace(old, new, 1)

# 4. Title screen: chicken art, story as real button, fixed hint, mute access, version footer
old = '''      <div class="panel title-panel">
        <img class="game-logo" src="./assets/logo-tight.png" alt="EGGSECUTIONER" />
        <p class="tagline">They scrambled the wrong chicken.</p>
        <button id="playButton" class="primary-button" type="button" disabled>Loading…</button>
        <button id="introButton" class="link-button" type="button">Watch the story</button>
        <p class="controls-hint" id="controlsHint">Arrows / AD to move &middot; Space to jump &times;2 &middot; X or K to shoot</p>
      </div>'''
new = '''      <div class="panel title-panel">
        <button id="titleMuteButton" class="round-button title-mute" type="button" aria-label="Toggle sound">&#128266;</button>
        <div class="title-hero">
          <img class="game-logo" src="./assets/logo-tight.png" alt="EGGSECUTIONER" />
          <img class="title-chicken" src="assets/frames/chicken-r0c0.png" alt="The Eggsecutioner" />
        </div>
        <p class="tagline">They scrambled the wrong chicken.</p>
        <button id="playButton" class="primary-button" type="button" disabled>Loading…</button>
        <button id="introButton" class="secondary-button" type="button">Watch the story</button>
        <p class="controls-hint" id="controlsHint">&#9664;&#9654; move &middot; UP jump &times;2 &middot; FIRE shoot &middot; WPN swap</p>
        <p class="title-version" id="versionBadge">v?</p>
      </div>'''
assert old in html
html = html.replace(old, new, 1)

# 5. Level select: trophy button for leaderboard
old = '''      <div class="panel level-panel">
        <h2>Select Level</h2>
        <div id="levelGrid" class="level-grid"></div>'''
new = '''      <div class="panel level-panel">
        <button id="lbTrophyButton" class="round-button trophy-button" type="button" aria-label="Leaderboard">&#127942;</button>
        <h2>Select Level</h2>
        <div id="levelGrid" class="level-grid"></div>
        <div id="lbPanel" class="lb-panel" style="display:none;">
          <div class="lb-panel-head">COOP DEFENSE LEADERBOARD <button id="lbPanelClose" class="panel-close-inline" type="button">&#10005;</button></div>
          <div id="lbPanelRows" class="lb-panel-rows"></div>
        </div>'''
assert old in html
html = html.replace(old, new, 1)

# 6. COOP OPEN toast element
old = '''    <section id="deadOverlay" class="overlay">'''
new = '''    <div id="coopToast" class="coop-toast" aria-hidden="true">COOP OPEN!</div>

    <section id="deadOverlay" class="overlay">'''
assert old in html
html = html.replace(old, new, 1)

# 7. remove the fixed version badge div (now lives in the title panel)
old = '''<div id="versionBadge" style="position:fixed;bottom:6px;left:50%;transform:translateX(-50%);font:600 12px system-ui;color:rgba(255,255,255,0.45);z-index:5;pointer-events:none;">v?</div>
  '''
assert old in html
html = html.replace(old, '', 1)

# 8. armory scroll fade
old = '''        <div id="weaponList" class="weapon-list"></div>'''
new = '''        <div class="armory-scroll"><div id="weaponList" class="weapon-list"></div><div class="armory-fade"></div></div>'''
assert old in html
html = html.replace(old, new, 1)

# version bumps
html = html.replace('content="0.8.0"', 'content="0.9.0"')
html = html.replace('cloud.js?v=0.8.0', 'cloud.js?v=0.9.0')
html = html.replace('game.js?v=0.8.0', 'game.js?v=0.9.0')
open('index.html', 'w', encoding='utf-8').write(html)
print('html ok')
