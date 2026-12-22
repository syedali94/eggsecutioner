import io
src = io.open('game.js', encoding='utf-8').read()

# --- fix armory stat row for beam weapons: they have no rate/damage/spread, only dps ---
old = """      const dps = (w.rate * w.damage * w.spread).toFixed(1);
      const dpsFrac = Math.min(1, (w.rate * w.damage * w.spread) / 10.8);
      info.innerHTML = `<div class="w-name">${w.fullName}</div><div class="w-desc">${w.desc}</div>` +
        `<div class="w-stats"><span class="w-stat">DMG ${w.damage}</span><span class="w-stat">RATE ${w.rate}/s</span>` +
        (w.spread > 1 ? `<span class="w-stat">×${w.spread} SHOT</span>` : '') +
        `<div class="w-dpsbar"><div class="w-dpsfill" style="width:${Math.round(dpsFrac * 100)}%"></div></div><span class="w-stat">DPS ${dps}</span></div>`;"""
new = """      const rawDps = w.beam ? w.dps : w.rate * w.damage * w.spread;
      const dps = rawDps.toFixed(1);
      const dpsFrac = Math.min(1, rawDps / 10.8);
      info.innerHTML = `<div class="w-name">${w.fullName}</div><div class="w-desc">${w.desc}</div>` +
        `<div class="w-stats">` +
        (w.beam
          ? `<span class="w-stat">CONTINUOUS BEAM</span><span class="w-stat">560 RANGE</span>`
          : `<span class="w-stat">DMG ${w.damage}</span><span class="w-stat">RATE ${w.rate}/s</span>`) +
        (!w.beam && w.spread > 1 ? `<span class="w-stat">×${w.spread} SHOT</span>` : '') +
        `<div class="w-dpsbar"><div class="w-dpsfill" style="width:${Math.round(dpsFrac * 100)}%"></div></div><span class="w-stat">DPS ${dps}</span></div>`;"""
assert old in src, 'armory stat block not found'
src = src.replace(old, new)
io.open('game.js', 'w', encoding='utf-8').write(src)
print('OK armory beam stats fixed')
