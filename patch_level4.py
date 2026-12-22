# v1.0.0 — Level 4: The Silo Citadel + harvester boss
src = open('game.js', encoding='utf-8').read()

# ---- 1. preload harvester frames + register the night background ----
old = "    'boss1', 'boss2', 'boss0', 'boss3', 'boss4'"
new = "    'boss1', 'boss2', 'boss0', 'boss3', 'boss4',\n    'harv-idle', 'harv-drive', 'harv-fire', 'harv-saw', 'harv-hurt', 'harv-wreck'"
assert old in src, 'preload'
src = src.replace(old, new, 1)

old = "  const BG_FILES = { 0: 'assets/bg-barnyard.jpg', 1: 'assets/bg-cornfield.jpg', 2: 'assets/bg-foxden.jpg' };"
new = "  const BG_FILES = { 0: 'assets/bg-barnyard.jpg', 1: 'assets/bg-cornfield.jpg', 2: 'assets/bg-foxden.jpg', 3: 'assets/bg-silo.jpg' };"
assert old in src, 'bg files'
src = src.replace(old, new, 1)

# ---- 2. level 4 scaling entry ----
old = '''  const LEVEL_SCALING = [
    { hpMul: 1.0, dmgMul: 1.0 },
    { hpMul: 1.25, dmgMul: 1.1 },
    { hpMul: 1.5, dmgMul: 1.2 }
  ];'''
new = '''  const LEVEL_SCALING = [
    { hpMul: 1.0, dmgMul: 1.0 },
    { hpMul: 1.25, dmgMul: 1.1 },
    { hpMul: 1.5, dmgMul: 1.2 },
    { hpMul: 1.7, dmgMul: 1.3 }
  ];'''
assert old in src, 'scaling'
src = src.replace(old, new, 1)

# ---- 3. boss mech variant passthrough ----
old = '''    if (def.type === 'boss') {
      // the Fox Syndicate General's tank — hp is fixed, not scaled: weapon
      // upgrades are the player's answer to it
      return Object.assign(base, {
        w: 300, h: 230, hp: 45, maxHp: 45, speed: 110, damage: 20, bulletDamage: 18,
        recoil: 0, state: 'drive', stateT: 0, fireTimer: 2.2, awake: false, ramCooldown: 4
      });
    }'''
new = '''    if (def.type === 'boss') {
      // boss hp is fixed, not scaled: weapon upgrades are the player's answer to it
      const isHarv = def.mech === 'harvester';
      return Object.assign(base, {
        mech: def.mech || 'tank',
        w: 300, h: 230, hp: isHarv ? 50 : 45, maxHp: isHarv ? 50 : 45, speed: isHarv ? 130 : 110,
        damage: 20, bulletDamage: 18,
        recoil: 0, state: 'drive', stateT: 0, fireTimer: 2.2, awake: false, ramCooldown: 4
      });
    }'''
assert old in src, 'boss def'
src = src.replace(old, new, 1)

# ---- 4. ram available from phase 2 for the harvester (sawblade charge is its signature) ----
old = '''          } else if (phase === 3 && e.ramCooldown <= 0 && Math.abs(dx) > 300) {'''
new = '''          } else if ((phase === 3 || (e.mech === 'harvester' && phase === 2)) && e.ramCooldown <= 0 && Math.abs(dx) > 300) {'''
assert old in src, 'ram phase'
src = src.replace(old, new, 1)

# ---- 5. drawBoss: harvester frame mapping ----
old = '''  function drawBoss(e) {
    // frame map: boss2 drive / boss1 telegraph / boss0 firing / boss3 heavily
    // damaged / boss4 wrecked. slight jitter while driving reads as tread rumble
    let frame = 'boss2';
    if (e.dead) frame = 'boss4';
    else if (e.hp / e.maxHp <= 0.33) frame = 'boss3';
    else if (e.state === 'telegraph' || e.state === 'ramwindup') frame = 'boss1';'''
new = '''  function drawBoss(e) {
    // tank frame map: boss2 drive / boss1 telegraph / boss0 firing / boss3 heavily
    // damaged / boss4 wrecked. harvester: drive/idle/fire/saw/hurt/wreck.
    // slight jitter while driving reads as tread rumble
    const harv = e.mech === 'harvester';
    let frame = harv ? 'harv-drive' : 'boss2';
    if (e.dead) frame = harv ? 'harv-wreck' : 'boss4';
    else if (e.hp / e.maxHp <= 0.33) frame = harv ? 'harv-hurt' : 'boss3';
    else if (e.state === 'ramwindup' || e.state === 'ram') frame = harv ? 'harv-saw' : 'boss1';
    else if (e.state === 'telegraph') frame = harv ? 'harv-fire' : 'boss1';'''
assert old in src, 'drawboss'
src = src.replace(old, new, 1)

# ---- 6. boss bar label per mech ----
old = '''    ctx.fillText('THE GENERAL', viewW / 2, y - 4);'''
new = '''    ctx.fillText(boss.mech === 'harvester' ? 'THE ENFORCER' : 'THE GENERAL', viewW / 2, y - 4);'''
assert old in src, 'bossbar'
src = src.replace(old, new, 1)

# ---- 7. hay bales for level 4 ----
old = '''  const HAY_BALES = {
    0: [560, 3300, 6100],
    1: [1400, 4000, 7100]
  };'''
new = '''  const HAY_BALES = {
    0: [560, 3300, 6100],
    1: [1400, 4000, 7100],
    3: [700, 2300, 3900]
  };'''
assert old in src, 'bales'
src = src.replace(old, new, 1)

# ---- 8. the level itself — inserted after The Fox Den definition ----
# find the end of the LEVELS array: the Fox Den block ends with "endX: ..." then "];" or similar
import re
# locate "endX:" occurrences — the Fox Den one is the last before the array close
m = re.search(r'(endX: 4280\s*\n\s*\},?\s*\n)\s*\];', src)
if not m:
    # try alternate: find the closing of LEVELS array directly
    m2 = re.search(r'endX: \d+\s*\n(\s*\},?\s*\n\s*\];)', src)
    print('regex fallback', bool(m2))
    raise SystemExit('need manual inspection')

level4 = '''endX: 4280
    },
    {
      name: 'The Silo Citadel',
      width: 4800,
      groundStyle: 'concrete',
      sky: ['#0d0d24', '#2a2450'],
      groundColor: '#2e2e3c',
      grassColor: '#3c4a44',
      spawn: { x: 80, y: 400 },
      killTarget: 11, // variant gauntlet + the Enforcer's harvester mech
      platforms: [
        { x: 0, y: 620, w: 1400, h: 100 },      // section 1: armored rat grounds
        { x: 1520, y: 620, w: 1100, h: 100 },   // section 2: shield fox platforms
        { x: 2740, y: 620, w: 960, h: 100 },    // section 3: kamikaze alley
        { x: 3820, y: 620, w: 980, h: 100 },    // section 4 + boss arena
        { x: 420, y: 470, w: 200, h: 24 },
        { x: 820, y: 380, w: 190, h: 24 },
        { x: 1620, y: 460, w: 210, h: 24 },
        { x: 1980, y: 370, w: 180, h: 24 },
        { x: 2380, y: 460, w: 190, h: 24 },
        { x: 2880, y: 440, w: 200, h: 24 },
        { x: 3220, y: 360, w: 180, h: 24 },
        { x: 3560, y: 460, w: 190, h: 24 },
        { x: 3980, y: 450, w: 200, h: 24 }
      ],
      enemies: [
        // section 1 — armored rats taught alone: stomps clang off, keep firing
        { type: 'ratx', x: 520, y: 420, patrol: [440, 680] },
        { type: 'ratx', x: 940, y: 320, patrol: [860, 1080] },
        // section 2 — shield foxes taught alone: frontal shots deflect, flank or stomp
        { type: 'foxx', x: 1700, y: 400, patrol: [1620, 1840] },
        { type: 'foxx', x: 2240, y: 400, patrol: [2160, 2380] },
        // section 3 — kamikaze crows over the pits: shoot early or sidestep the dive
        { type: 'crowx', x: 2900, y: 180, patrol: [2780, 3120] },
        { type: 'crowx', x: 3300, y: 160, patrol: [3150, 3480] },
        { type: 'crowx', x: 3620, y: 190, patrol: [3480, 3760] },
        // section 4 — mixed gauntlet before the arena
        { type: 'ratx', x: 3920, y: 420, patrol: [3860, 4060] },
        { type: 'foxx', x: 4060, y: 390, patrol: [4000, 4200] },
        { type: 'crowx', x: 4150, y: 170, patrol: [4040, 4300] },
        // the Enforcer's harvester mech guards the silo gate
        { type: 'boss', x: 4450, y: 390, patrol: [4120, 4730], mech: 'harvester' }
      ],
      pickups: [
        { type: 'heart', x: 860, y: 320 },
        { type: 'heart', x: 2420, y: 420 },
        { type: 'heart', x: 3860, y: 540 },      // breather before the arena
        { type: 'corn', x: 460, y: 430 }, { type: 'corn', x: 540, y: 430 },
        { type: 'corn', x: 860, y: 340 }, { type: 'corn', x: 940, y: 340 },
        { type: 'corn', x: 1660, y: 420 }, { type: 'corn', x: 1740, y: 420 },
        { type: 'corn', x: 2020, y: 330 }, { type: 'corn', x: 2100, y: 330 },
        { type: 'corn', x: 2420, y: 420 }, { type: 'corn', x: 2500, y: 420 },
        { type: 'corn', x: 2920, y: 400 }, { type: 'corn', x: 3000, y: 400 },
        { type: 'corn', x: 3260, y: 320 }, { type: 'corn', x: 3340, y: 320 },
        { type: 'corn', x: 3600, y: 420 }, { type: 'corn', x: 3680, y: 420 },
        { type: 'corn', x: 4020, y: 410 }, { type: 'corn', x: 4100, y: 410 },
        { type: 'corn', x: 1100, y: 580 }, { type: 'corn', x: 2100, y: 580 },
        { type: 'corn', x: 3300, y: 580 }
      ],
      endX: 4680
    }
  ];'''
src = src[:m.start(1)] + level4 + src[m.end(1):]

open('game.js', 'w', encoding='utf-8').write(src)
print('level 4 ok')
