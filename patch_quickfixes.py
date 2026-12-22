# v1.0.0 quick fixes batch
import re

# ---------- game.js ----------
src = open('game.js', encoding='utf-8').read()

# 1. controls-hint regression: match the new HTML string
old = "    ui.controlsHint.textContent = 'Left pad to move · UP to jump ×2 · FIRE to shoot';"
new = "    ui.controlsHint.textContent = '\u25c0\u25b6 move \u00b7 UP jump \u00d72 \u00b7 FIRE shoot \u00b7 WPN swap';"
assert old in src, 'hint'
src = src.replace(old, new, 1)

# 2. behind-you text gets the same dark pill as the banner above it
old = '''    if (behind > 0) {
      const pulse = 0.7 + Math.sin(elapsed * 5) * 0.3;
      ctx.font = '800 26px system-ui';
      ctx.fillStyle = `rgba(255, 217, 26, ${pulse})`;
      ctx.fillText(`◀ ${behind} behind you`, sx, gy + 38);
    }'''
new = '''    if (behind > 0) {
      const pulse = 0.7 + Math.sin(elapsed * 5) * 0.3;
      ctx.font = '800 26px system-ui';
      ctx.fillStyle = 'rgba(15, 18, 35, 0.8)';
      ctx.beginPath();
      ctx.roundRect(sx - 150, gy + 12, 300, 48, 12);
      ctx.fill();
      ctx.fillStyle = `rgba(255, 217, 26, ${pulse})`;
      ctx.fillText(`◀ ${behind} behind you`, sx, gy + 44);
    }'''
assert old in src, 'behind pill'
src = src.replace(old, new, 1)

# 3. combo meter: move down so it never overlaps the widened HUD pill
old = '''    ctx.strokeText(label, viewW / 2, 108);
    ctx.fillText(label, viewW / 2, 108);'''
new = '''    ctx.strokeText(label, viewW / 2, 168);
    ctx.fillText(label, viewW / 2, 168);'''
assert old in src, 'combo pos'
src = src.replace(old, new, 1)
old = '''    ctx.fillRect(viewW / 2 - 70, 118, 140, 8);
    ctx.fillStyle = '#ffbf00';
    ctx.fillRect(viewW / 2 - 70, 118, 140 * (comboT / 4), 8);'''
new = '''    ctx.fillRect(viewW / 2 - 70, 178, 140, 8);
    ctx.fillStyle = '#ffbf00';
    ctx.fillRect(viewW / 2 - 70, 178, 140 * (comboT / 4), 8);'''
assert old in src, 'combo bar pos'
src = src.replace(old, new, 1)

open('game.js', 'w', encoding='utf-8').write(src)
print('game.js quick fixes ok')

# ---------- index.html ----------
html = open('index.html', encoding='utf-8').read()

# 4. kill icon: explosion splat reads as "kills" better than a rat
html = html.replace('src="assets/frames/rat-r0c0.png" alt="enemies"', 'src="assets/frames/prop3.png" alt="kills"')

# 5. iOS zoom-on-focus: leaderboard input needs 16px font
html = html.replace('font:600 15px system-ui;width:170px;', 'font:600 16px system-ui;width:170px;')

open('index.html', 'w', encoding='utf-8').write(html)
print('html quick fixes ok')

# ---------- style.css ----------
css = open('style.css', encoding='utf-8').read()

# 6. mute to top-left so the chicken never overlaps it
css += '''
/* v1.0.0 quick fixes */
.title-mute { right: auto; left: 12px; }

/* DPS number label clarity is handled in JS text; icons tinted per weapon */
.w-icon.tint-kernel { filter: sepia(1) hue-rotate(-10deg) saturate(3.2) brightness(1.05); }
.w-icon.tint-scrambler { filter: sepia(0.6) hue-rotate(10deg) saturate(1.4) brightness(1.15); }
.w-icon.tint-hardboiled { filter: sepia(1) hue-rotate(-30deg) saturate(1.8) brightness(0.8); }
.w-icon.tint-golden { filter: sepia(1) hue-rotate(5deg) saturate(5) brightness(1.1) drop-shadow(0 0 4px rgba(255,191,0,0.7)); }

/* armory compaction: all 5 rows visible at 390px-tall landscape */
@media (max-height: 500px) {
  .weapon-row { padding: 4px 8px; gap: 6px; }
  .weapon-row .w-desc { font-size: 0.66rem; line-height: 1.15; }
  .w-icon { width: 30px; height: 27px; }
  .w-stats { margin-top: 1px; }
  .weapon-list { gap: 4px; margin-bottom: 4px; }
  .armory-panel h2 { font-size: 1rem; }
  .armory-corn { font-size: 0.8rem; margin: 0 0 4px; }
}
'''
open('style.css', 'w', encoding='utf-8').write(css)
print('css quick fixes ok')
