# v1.0.0 features: settings, play-direct, armory access, haptics, share, endless pause, how-to-play

# ============ index.html ============
html = open('index.html', encoding='utf-8').read()

# title: Choose Level secondary button + how-to-play + settings gear
old = '''        <button id="introButton" class="secondary-button" type="button">Watch the story</button>'''
new = '''        <button id="chooseLevelButton" class="secondary-button" type="button">Choose level</button>
        <button id="introButton" class="link-button2" type="button">Watch the story</button>
        <div class="title-footer-row">
          <button id="howtoButton" class="mini-button" type="button">How to play</button>
          <button id="settingsButton" class="mini-button" type="button">&#9881; Settings</button>
        </div>'''
assert old in html
html = html.replace(old, new, 1)

# pause panel: armory + settings + howto access
old = '''        <button id="resumeButton" class="primary-button" type="button">Resume</button>
        <button id="muteButton" class="secondary-button" type="button">Sound: On</button>
        <button id="restartButton" class="secondary-button" type="button">Restart Level</button>
        <button id="quitButton" class="secondary-button" type="button">Quit to Menu</button>'''
new = '''        <p id="pauseStats" class="pause-stats" style="display:none;"></p>
        <button id="resumeButton" class="primary-button" type="button">Resume</button>
        <button id="pauseArmoryButton" class="secondary-button" type="button">Armory</button>
        <button id="pauseHowtoButton" class="secondary-button" type="button">How to play</button>
        <button id="pauseSettingsButton" class="secondary-button" type="button">Settings</button>
        <button id="muteButton" class="secondary-button" type="button">Sound: On</button>
        <button id="restartButton" class="secondary-button" type="button">Restart Level</button>
        <button id="quitButton" class="secondary-button" type="button">Quit to Menu</button>'''
assert old in html
html = html.replace(old, new, 1)

# complete panel: armory access
old = '''        <button id="nextLevelButton" class="primary-button" type="button">Next Level</button>
        <button id="replayButton" class="secondary-button" type="button">Replay</button>'''
new = '''        <button id="nextLevelButton" class="primary-button" type="button">Next Level</button>
        <button id="completeArmoryButton" class="secondary-button" type="button">Spend corn in the Armory</button>
        <button id="replayButton" class="secondary-button" type="button">Replay</button>'''
assert old in html
html = html.replace(old, new, 1)

# dead panel: share button for endless runs
old = '''        <button id="retryButton" class="primary-button" type="button">Retry</button>'''
new = '''        <button id="shareButton" class="secondary-button share-button" type="button" style="display:none;">&#128279; Share score</button>
        <button id="retryButton" class="primary-button" type="button">Retry</button>'''
assert old in html
html = html.replace(old, new, 1)

# settings + how-to overlays before dead overlay
old = '''    <div id="coopToast" class="coop-toast" aria-hidden="true">COOP OPEN!</div>'''
new = '''    <div id="coopToast" class="coop-toast" aria-hidden="true">COOP OPEN!</div>

    <section id="settingsOverlay" class="overlay">
      <div class="panel settings-panel">
        <button id="settingsCloseX" class="panel-close" type="button" aria-label="Close">&#10005;</button>
        <h2>Settings</h2>
        <div class="setting-row">
          <label for="setBtnSize">Button size</label>
          <input id="setBtnSize" type="range" min="0.85" max="1.25" step="0.05" value="1" />
        </div>
        <div class="setting-row">
          <label for="setBtnOpacity">Button opacity</label>
          <input id="setBtnOpacity" type="range" min="0.45" max="1" step="0.05" value="0.78" />
        </div>
        <div class="setting-row toggle-row">
          <label for="setLefty">Left-handed layout</label>
          <input id="setLefty" type="checkbox" />
        </div>
        <div class="setting-row toggle-row">
          <label for="setShake">Screen shake</label>
          <input id="setShake" type="checkbox" checked />
        </div>
      </div>
    </section>

    <section id="howtoOverlay" class="overlay">
      <div class="panel howto-panel">
        <button id="howtoCloseX" class="panel-close" type="button" aria-label="Close">&#10005;</button>
        <h2>How to Play</h2>
        <div class="howto-list">
          <p><strong>&#9664;&#9654;</strong> Move &middot; <strong>UP</strong> jump — press again mid-air to <strong>double jump</strong></p>
          <p><strong>FIRE</strong> shoot — <em>hold it down</em>, eggs angle toward nearby enemies on their own</p>
          <p><strong>Stomp</strong> enemies by landing on them — armored ones shrug it off</p>
          <p><strong>WPN</strong> swap weapons mid-level once you own more than one</p>
          <p>The <strong>coop is locked</strong> until every enemy in the level is eliminated — check the counter top-left</p>
          <p><strong>Corn</strong> buys weapons in the Armory. Placed corn is one-time per level — grab it all</p>
          <p><strong>Stars</strong>: finish the level, hit the kill target, end with 70+ health</p>
          <p><strong>Coop Defense</strong>: endless waves. How long can the coop hold?</p>
        </div>
      </div>
    </section>'''
assert old in html
html = html.replace(old, new, 1)

open('index.html', 'w', encoding='utf-8').write(html)
print('html features ok')

# ============ style.css ============
css = open('style.css', encoding='utf-8').read()
css += '''
/* ---------- v1.0.0 features ---------- */
.link-button2 {
  background: none;
  border: none;
  color: #ffe9a8;
  text-decoration: underline;
  font: 600 14px system-ui;
  cursor: pointer;
  margin-top: 8px;
  opacity: 0.8;
  min-height: 32px;
}
.title-footer-row {
  display: flex;
  justify-content: center;
  gap: 18px;
  margin-top: 4px;
}
.mini-button {
  background: none;
  border: none;
  color: rgba(255, 233, 168, 0.75);
  font: 700 13px system-ui;
  cursor: pointer;
  min-height: 32px;
  padding: 2px 6px;
}
.mini-button:active { color: #fff; }

.pause-stats {
  margin: 2px 0 8px;
  font: 800 0.95rem system-ui;
  color: var(--yellow);
}

.setting-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 10px 2px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
  font-weight: 700;
}
.setting-row label { font-size: 0.95rem; }
.setting-row input[type="range"] { width: 150px; accent-color: var(--yellow); }
.setting-row input[type="checkbox"] { width: 24px; height: 24px; accent-color: var(--yellow); }

.howto-panel { text-align: left; }
.howto-panel h2 { text-align: center; }
.howto-list p {
  margin: 8px 0;
  font-size: 0.85rem;
  line-height: 1.45;
  font-weight: 600;
}
.howto-list strong { color: var(--yellow); }

.share-button { border-color: rgba(0, 180, 255, 0.5); color: #aee6ff; }

/* left-handed layout: mirror the touch clusters */
body.lefty .touch-left { left: auto; right: max(14px, env(safe-area-inset-right)); flex-direction: row-reverse; }
body.lefty .touch-right { right: auto; left: max(14px, env(safe-area-inset-left)); flex-direction: row-reverse; }

/* configurable button size/opacity via CSS vars set from settings */
.control-button {
  transform: scale(var(--btnscale, 1));
  opacity: var(--btnopacity, 0.78);
}
.control-button:active,
.control-button.held {
  transform: scale(calc(var(--btnscale, 1) * 0.94));
  opacity: 1;
}
'''
open('style.css', 'w', encoding='utf-8').write(css)
print('css features ok')
