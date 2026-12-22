# v0.9.0 CSS pass
css = open('style.css', encoding='utf-8').read()

# fix the stray orphan brace after rotateWiggle keyframes
old = '''@keyframes rotateWiggle {
  0%, 100% { transform: rotate(0deg); }
  50% { transform: rotate(90deg); }
}
}
'''
new = '''@keyframes rotateWiggle {
  0%, 100% { transform: rotate(0deg); }
  50% { transform: rotate(90deg); }
}
'''
assert old in css
css = css.replace(old, new, 1)

css += '''
/* ================= v0.9.0 — UI identity pass ================= */

/* display font for headings — falls back to system-ui offline */
h2, .primary-button, .coop-toast, .weapon-badge {
  font-family: Bungee, Inter, ui-rounded, system-ui, sans-serif;
  letter-spacing: 0.02em;
}

/* ---------- panel pop-in transitions ---------- */
.overlay.visible .panel {
  animation: panelPop 140ms ease-out;
}
@keyframes panelPop {
  from { transform: scale(0.92) translateY(10px); opacity: 0; }
  to   { transform: scale(1) translateY(0); opacity: 1; }
}
.secondary-button:active { transform: translateY(2px); filter: brightness(1.25); }

/* destructive/exit actions stay quiet; resume dominates */
#quitButton, #deadMenuButton, #completeMenuButton {
  opacity: 0.65;
  font-size: 0.9rem;
  min-height: 42px;
}

/* hide touch controls while paused — they invite taps that do nothing */
body.paused #touchControls { display: none; }

/* ---------- HUD sprite icons + health bar ---------- */
.hud-img {
  width: 26px;
  height: 26px;
  object-fit: contain;
  filter: drop-shadow(0 2px 2px rgba(0,0,0,0.5));
}
.hud-health { gap: 7px; }
.hp-bar {
  width: 64px;
  height: 12px;
  border-radius: 999px;
  background: rgba(0,0,0,0.55);
  border: 2px solid rgba(255,255,255,0.35);
  overflow: hidden;
}
.hp-fill {
  height: 100%;
  width: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #ff2a4b, #ff7d6b);
  transition: width 160ms ease-out;
}
.hp-fill.low { animation: hpFlash 0.6s ease-in-out infinite; }
@keyframes hpFlash {
  0%, 100% { filter: brightness(1); }
  50% { filter: brightness(1.9); }
}
#killStat.target-met strong, #killStat.target-met span {
  color: #7dff6b;
  text-shadow: 0 0 12px rgba(125, 255, 107, 0.8);
}

/* weapon badge: bigger, readable at a glance */
.weapon-badge {
  width: 64px;
  height: 58px;
  font-size: 0.72rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1px;
  line-height: 1;
}
.weapon-badge .wb-egg {
  width: 26px;
  height: 24px;
  object-fit: contain;
}

/* ---------- touch button icons ---------- */
.control-button {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0;
  line-height: 1;
}
.cb-icon { font-size: 1.7rem; font-weight: 900; }
.cb-label { font-size: 0.55rem; font-weight: 800; opacity: 0.9; letter-spacing: 0.04em; margin-top: 2px; }
.cb-egg { width: 40px; height: 36px; object-fit: contain; }
.shoot-button .cb-label { margin-top: 0; }

/* ---------- COOP OPEN toast ---------- */
.coop-toast {
  position: absolute;
  top: 18%;
  left: 50%;
  transform: translateX(-50%) scale(0.5);
  z-index: 15;
  padding: 14px 34px;
  border-radius: 18px;
  background: linear-gradient(180deg, #7dff6b, #2fae2f);
  color: #0c2a0c;
  font-size: 1.6rem;
  font-weight: 900;
  border: 3px solid rgba(255,255,255,0.7);
  box-shadow: 0 8px 30px rgba(0,0,0,0.5), 0 0 40px rgba(125,255,107,0.45);
  opacity: 0;
  pointer-events: none;
}
.coop-toast.show {
  animation: toastPop 2.6s ease-out forwards;
}
@keyframes toastPop {
  0% { opacity: 0; transform: translateX(-50%) scale(0.5); }
  12% { opacity: 1; transform: translateX(-50%) scale(1.12); }
  20% { transform: translateX(-50%) scale(1); }
  80% { opacity: 1; transform: translateX(-50%) scale(1); }
  100% { opacity: 0; transform: translateX(-50%) scale(0.95) translateY(-14px); }
}

/* ---------- title screen ---------- */
.title-hero {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}
.title-chicken {
  width: 92px;
  height: 92px;
  object-fit: contain;
  filter: drop-shadow(0 6px 12px rgba(0,0,0,0.5));
  animation: chickenBob 2.4s ease-in-out infinite;
}
@keyframes chickenBob {
  0%, 100% { transform: translateY(0) rotate(-2deg); }
  50% { transform: translateY(-8px) rotate(2deg); }
}
.title-mute {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 46px;
  height: 46px;
  min-height: 46px;
  font-size: 1.1rem;
}
.title-version {
  margin: 14px 0 0;
  font-size: 0.7rem;
  opacity: 0.45;
  font-weight: 600;
}
#introButton { margin-top: 10px; }
.link-button { display: none; } /* superseded by the real secondary button */

/* ---------- level select ---------- */
.trophy-button {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 46px;
  height: 46px;
  min-height: 46px;
  font-size: 1.2rem;
}
.level-tile .stars {
  font-size: 1.05rem;
  letter-spacing: 0.06em;
}
.level-tile .unlock-hint {
  font-size: 0.55rem;
  font-weight: 700;
  opacity: 0.75;
  text-transform: none;
  line-height: 1.2;
  padding: 0 4px;
}
.endless-tile {
  background: linear-gradient(160deg, #6a3fd4, #33205e) !important;
  border-color: rgba(178, 132, 255, 0.6) !important;
}
.endless-tile .level-name { color: #d8c2ff; }
.lb-panel {
  margin-top: 12px;
  padding: 12px 14px;
  border-radius: 14px;
  border: 2px solid rgba(255, 217, 26, 0.35);
  background: rgba(0,0,0,0.4);
  text-align: left;
}
.lb-panel-head {
  font: 800 12px system-ui;
  letter-spacing: 1px;
  color: var(--yellow);
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}
.panel-close-inline {
  background: none;
  border: none;
  color: white;
  font-size: 1rem;
  min-height: 28px;
  padding: 0 6px;
  opacity: 0.7;
}
.lb-panel-rows {
  font: 500 13px/1.7 system-ui;
  color: #ffe9a8;
  max-height: 160px;
  overflow-y: auto;
}

/* ---------- armory fixes ---------- */
.armory-scroll { position: relative; }
.armory-fade {
  position: sticky;
  bottom: 0;
  height: 34px;
  margin-top: -34px;
  pointer-events: none;
  background: linear-gradient(180deg, transparent, rgba(20, 14, 34, 0.95));
  border-radius: 0 0 14px 14px;
}
.weapon-row .w-action:disabled {
  opacity: 1; /* we style the disabled state fully instead of fading */
  background: rgba(255,255,255,0.1);
  color: rgba(255,255,255,0.5);
  border: 2px solid rgba(255,255,255,0.15);
  cursor: not-allowed;
  box-shadow: none;
}
.weapon-row .w-action.owned:disabled {
  border-color: rgba(255, 217, 26, 0.4);
  color: rgba(255, 217, 26, 0.7);
}
.w-icon {
  width: 40px;
  height: 36px;
  object-fit: contain;
  flex-shrink: 0;
}
.w-stats {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 3px;
}
.w-stat {
  font-size: 0.6rem;
  font-weight: 800;
  opacity: 0.75;
  white-space: nowrap;
}
.w-dpsbar {
  flex: 1;
  height: 6px;
  border-radius: 999px;
  background: rgba(0,0,0,0.5);
  overflow: hidden;
  min-width: 40px;
}
.w-dpsfill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #ffd91a, #ff6b00);
}
.armory-corn .hud-img { width: 22px; height: 22px; vertical-align: -5px; margin-right: 3px; }

/* never shrink armory text below readable on short screens */
@media (max-height: 500px) {
  .weapon-row .w-desc { font-size: 0.7rem; }
  .w-stat { font-size: 0.58rem; }
}
'''
open('style.css', 'w', encoding='utf-8').write(css)
print('css ok')
