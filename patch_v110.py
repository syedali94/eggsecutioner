import io, re

def load(fn):
    return io.open(fn, encoding='utf-8').read()

def save(fn, c):
    io.open(fn, 'w', encoding='utf-8', newline='').write(c)

c = load('game.js')

def rep(old, new, label, count=1):
    global c
    assert old in c, label + ': NOT FOUND: ' + old[:80].replace('\n', ' / ')
    assert c.count(old) == count, label + ': count %d != %d' % (c.count(old), count)
    c = c.replace(old, new)

# ========== 1. swap Fox Den (idx2) and Silo Citadel (idx3) ==========
# extract the two object literals by their unique anchors
fox_start = c.index("    {\n      name: 'The Fox Den',")
silo_start = c.index("    {\n      name: 'The Silo Citadel',")
assert fox_start < silo_start
fox_end_anchor = "      endX: 4280\n    },\n"
fox_end = c.index(fox_end_anchor) + len(fox_end_anchor)
silo_end_anchor = "      endX: 4680\n    }\n"
silo_end = c.index(silo_end_anchor) + len(silo_end_anchor)
fox_obj = c[fox_start:fox_end]      # includes trailing comma+newline
silo_obj = c[silo_start:silo_end]   # no trailing comma (was last)
# silo becomes idx2 (needs trailing comma), fox becomes idx3 (comma moves to it)
silo_as_first = silo_obj[:-2] + ',\n' if silo_obj.endswith('}\n') else silo_obj
# rebuild: silo_obj ends "    }\n" — need "    },\n"
silo_as_first = silo_obj[:silo_obj.rindex('    }\n')] + '    },\n'
fox_as_last = fox_obj[:fox_obj.rindex('    },\n')] + '    }\n'
c = c[:fox_start] + silo_as_first + fox_as_last + c[silo_end:]
print('level swap ok')

# ========== 2. HAY_BALES rekey: silo's bales move from key 3 to key 2 ==========
rep('''  const HAY_BALES = {
    0: [560, 3300, 6100],
    1: [1400, 4000, 7100],
    3: [700, 2300, 3900]
  };''',
'''  const HAY_BALES = {
    0: [560, 3300, 6100],
    1: [1400, 4000, 7100],
    2: [700, 2300, 3900]
  };''', 'hay-bales')
print('hay bales ok')

# ========== 3. BG_FILES: rekey for the swap + extend for levels 5-8 ==========
rep("  const BG_FILES = { 0: 'assets/bg-barnyard.jpg', 1: 'assets/bg-cornfield.jpg', 2: 'assets/bg-foxden.jpg', 3: 'assets/bg-silo.jpg' };",
    "  const BG_FILES = { 0: 'assets/bg-barnyard.jpg', 1: 'assets/bg-cornfield.jpg', 2: 'assets/bg-silo.jpg', 3: 'assets/bg-foxden.jpg', 4: 'assets/bg-mountain.jpg', 5: 'assets/bg-city.jpg', 6: 'assets/bg-scrapyard.jpg', 7: 'assets/bg-henhouse.jpg' };",
    'bg-files')
print('bg files ok')

# ========== 4. LEVEL_SCALING extended to 8 entries ==========
rep('''  const LEVEL_SCALING = [
    { hpMul: 1.0, dmgMul: 1.0 },
    { hpMul: 1.25, dmgMul: 1.1 },
    { hpMul: 1.5, dmgMul: 1.2 },
    { hpMul: 1.7, dmgMul: 1.3 }
  ];''',
'''  const LEVEL_SCALING = [
    { hpMul: 1.0, dmgMul: 1.0 },
    { hpMul: 1.25, dmgMul: 1.1 },
    { hpMul: 1.5, dmgMul: 1.2 },
    { hpMul: 1.7, dmgMul: 1.3 },
    { hpMul: 1.85, dmgMul: 1.4 },
    { hpMul: 2.0, dmgMul: 1.5 },
    { hpMul: 2.15, dmgMul: 1.55 },
    { hpMul: 2.3, dmgMul: 1.6 }
  ];''', 'level-scaling')
print('scaling ok')

# ========== 5. levels 5-8 appended (fox object is now last, ends "    }\n" before "  ];") ==========
new_levels = '''    },
    {
      name: 'Highland Pass',
      width: 4400,
      sky: ['#ff8c5a', '#ffd9a0'],
      groundColor: '#6a4a2e',
      grassColor: '#4a9a4a',
      spawn: { x: 80, y: 400 },
      killTarget: 11, // rope-bridge gaps and thermal-riding crows — a platforming exam
      platforms: [
        { x: 0, y: 620, w: 1000, h: 100 },
        { x: 1130, y: 620, w: 700, h: 100 },
        { x: 1960, y: 620, w: 780, h: 100 },
        { x: 2870, y: 620, w: 680, h: 100 },
        { x: 3680, y: 620, w: 720, h: 100 },
        { x: 420, y: 470, w: 180, h: 24 },
        { x: 760, y: 380, w: 170, h: 24 },
        { x: 1020, y: 480, w: 140, h: 24 },     // rope-bridge planks over the first gap
        { x: 1400, y: 460, w: 190, h: 24 },
        { x: 1720, y: 370, w: 170, h: 24 },
        { x: 1880, y: 480, w: 140, h: 24 },     // planks over gap two
        { x: 2200, y: 450, w: 180, h: 24 },
        { x: 2520, y: 360, w: 170, h: 24 },
        { x: 2760, y: 470, w: 140, h: 24 },     // planks over gap three
        { x: 3050, y: 440, w: 180, h: 24 },
        { x: 3340, y: 360, w: 160, h: 24 },
        { x: 3570, y: 470, w: 140, h: 24 },     // planks over gap four
        { x: 3900, y: 450, w: 180, h: 24 }
      ],
      enemies: [
        { type: 'rat', x: 500, y: 420, patrol: [430, 640] },
        { type: 'crow', x: 850, y: 200, patrol: [700, 1050] },
        { type: 'rat', x: 1250, y: 410, patrol: [1180, 1420] },
        { type: 'crow', x: 1550, y: 180, patrol: [1400, 1800] },
        { type: 'fox', x: 1760, y: 310, patrol: [1710, 1880] },
        { type: 'crow', x: 2150, y: 190, patrol: [2000, 2400] },
        { type: 'rat', x: 2300, y: 400, patrol: [2230, 2460] },
        { type: 'fox', x: 2560, y: 300, patrol: [2510, 2680] },
        { type: 'crow', x: 3000, y: 180, patrol: [2850, 3300] },
        { type: 'rat', x: 3150, y: 390, patrol: [3080, 3320] },
        { type: 'crow', x: 3700, y: 190, patrol: [3550, 3950] }
      ],
      pickups: [
        { type: 'heart', x: 1740, y: 320 },
        { type: 'heart', x: 3360, y: 310 },
        { type: 'corn', x: 450, y: 430 }, { type: 'corn', x: 530, y: 430 },
        { type: 'corn', x: 790, y: 340 }, { type: 'corn', x: 860, y: 340 },
        { type: 'corn', x: 1050, y: 440 }, { type: 'corn', x: 1120, y: 440 },
        { type: 'corn', x: 1430, y: 420 }, { type: 'corn', x: 1510, y: 420 },
        { type: 'corn', x: 1900, y: 440 }, { type: 'corn', x: 1970, y: 440 },
        { type: 'corn', x: 2230, y: 410 }, { type: 'corn', x: 2310, y: 410 },
        { type: 'corn', x: 2780, y: 430 }, { type: 'corn', x: 2850, y: 430 },
        { type: 'corn', x: 3080, y: 400 }, { type: 'corn', x: 3160, y: 400 },
        { type: 'corn', x: 3590, y: 430 }, { type: 'corn', x: 3660, y: 430 },
        { type: 'corn', x: 3930, y: 410 }, { type: 'corn', x: 4010, y: 410 },
        { type: 'corn', x: 700, y: 580 }, { type: 'corn', x: 2100, y: 580 },
        { type: 'corn', x: 3100, y: 580 }, { type: 'corn', x: 3950, y: 580 }
      ],
      endX: 4280
    },
    {
      name: 'Rooftop Run',
      width: 4600,
      groundStyle: 'concrete',
      sky: ['#2a3450', '#5a4a6a'],
      groundColor: '#3a3a46',
      grassColor: '#4e4e5e',
      spawn: { x: 80, y: 400 },
      killTarget: 12, // rain-slick rooftops: building gaps, crow ambushes, shield foxes on the ledges
      platforms: [
        { x: 0, y: 620, w: 900, h: 100 },       // rooftop 1
        { x: 1040, y: 620, w: 800, h: 100 },    // rooftop 2
        { x: 1980, y: 620, w: 700, h: 100 },    // rooftop 3
        { x: 2820, y: 620, w: 760, h: 100 },    // rooftop 4
        { x: 3720, y: 620, w: 880, h: 100 },    // rooftop 5 + coop
        { x: 380, y: 470, w: 180, h: 24 },      // water towers and AC units as stepping platforms
        { x: 700, y: 380, w: 160, h: 24 },
        { x: 950, y: 480, w: 130, h: 24 },      // plank over alley one
        { x: 1250, y: 450, w: 180, h: 24 },
        { x: 1560, y: 370, w: 160, h: 24 },
        { x: 1890, y: 480, w: 130, h: 24 },     // plank over alley two
        { x: 2150, y: 440, w: 180, h: 24 },
        { x: 2470, y: 360, w: 160, h: 24 },
        { x: 2730, y: 480, w: 130, h: 24 },     // plank over alley three
        { x: 2980, y: 450, w: 180, h: 24 },
        { x: 3290, y: 370, w: 160, h: 24 },
        { x: 3630, y: 480, w: 130, h: 24 },     // plank over alley four
        { x: 3900, y: 440, w: 180, h: 24 }
      ],
      enemies: [
        { type: 'rat', x: 450, y: 420, patrol: [400, 620] },
        { type: 'crow', x: 800, y: 190, patrol: [650, 1000] },
        { type: 'foxx', x: 1150, y: 400, patrol: [1080, 1320] },
        { type: 'crow', x: 1500, y: 170, patrol: [1350, 1800] },
        { type: 'rat', x: 1650, y: 320, patrol: [1590, 1770] },
        { type: 'fox', x: 2200, y: 390, patrol: [2130, 2350] },
        { type: 'crowx', x: 2500, y: 160, patrol: [2350, 2700] },
        { type: 'rat', x: 2900, y: 410, patrol: [2840, 3060] },
        { type: 'crow', x: 3150, y: 180, patrol: [3000, 3400] },
        { type: 'foxx', x: 3350, y: 310, patrol: [3290, 3460] },
        { type: 'crowx', x: 3900, y: 170, patrol: [3750, 4150] },
        { type: 'fox', x: 4100, y: 390, patrol: [4040, 4260] }
      ],
      pickups: [
        { type: 'heart', x: 1590, y: 320 },
        { type: 'heart', x: 3320, y: 320 },
        { type: 'corn', x: 410, y: 430 }, { type: 'corn', x: 490, y: 430 },
        { type: 'corn', x: 730, y: 340 }, { type: 'corn', x: 800, y: 340 },
        { type: 'corn', x: 970, y: 440 }, { type: 'corn', x: 1040, y: 440 },
        { type: 'corn', x: 1280, y: 410 }, { type: 'corn', x: 1360, y: 410 },
        { type: 'corn', x: 1910, y: 440 }, { type: 'corn', x: 1980, y: 440 },
        { type: 'corn', x: 2180, y: 400 }, { type: 'corn', x: 2260, y: 400 },
        { type: 'corn', x: 2750, y: 440 }, { type: 'corn', x: 2820, y: 440 },
        { type: 'corn', x: 3010, y: 410 }, { type: 'corn', x: 3090, y: 410 },
        { type: 'corn', x: 3650, y: 440 }, { type: 'corn', x: 3720, y: 440 },
        { type: 'corn', x: 3930, y: 400 }, { type: 'corn', x: 4010, y: 400 },
        { type: 'corn', x: 600, y: 580 }, { type: 'corn', x: 2300, y: 580 },
        { type: 'corn', x: 3200, y: 580 }, { type: 'corn', x: 4200, y: 580 }
      ],
      endX: 4480
    },
    {
      name: 'The Scrapyard',
      width: 4800,
      groundStyle: 'concrete',
      sky: ['#3a1408', '#8a3a10'],
      groundColor: '#2e2622',
      grassColor: '#4a3a2e',
      spawn: { x: 80, y: 400 },
      killTarget: 13, // the syndicate's furnace: every variant at once, no boss — the fight IS the level
      platforms: [
        { x: 0, y: 620, w: 1300, h: 100 },
        { x: 1420, y: 620, w: 1100, h: 100 },
        { x: 2640, y: 620, w: 1000, h: 100 },
        { x: 3760, y: 620, w: 1040, h: 100 },
        { x: 420, y: 470, w: 200, h: 24 },
        { x: 780, y: 380, w: 180, h: 24 },
        { x: 1500, y: 460, w: 200, h: 24 },
        { x: 1850, y: 370, w: 180, h: 24 },
        { x: 2200, y: 460, w: 190, h: 24 },
        { x: 2750, y: 450, w: 200, h: 24 },
        { x: 3120, y: 360, w: 180, h: 24 },
        { x: 3480, y: 460, w: 190, h: 24 },
        { x: 3950, y: 450, w: 200, h: 24 },
        { x: 4280, y: 370, w: 180, h: 24 }
      ],
      enemies: [
        { type: 'ratx', x: 500, y: 420, patrol: [430, 660] },
        { type: 'rat', x: 850, y: 320, patrol: [790, 960] },
        { type: 'crowx', x: 1100, y: 180, patrol: [950, 1350] },
        { type: 'foxx', x: 1550, y: 400, patrol: [1480, 1700] },
        { type: 'crow', x: 1900, y: 170, patrol: [1750, 2150] },
        { type: 'ratx', x: 2250, y: 410, patrol: [2180, 2400] },
        { type: 'fox', x: 2500, y: 390, patrol: [2430, 2610] },
        { type: 'crowx', x: 2900, y: 160, patrol: [2750, 3150] },
        { type: 'foxx', x: 3200, y: 400, patrol: [3130, 3350] },
        { type: 'rat', x: 3550, y: 410, patrol: [3480, 3700] },
        { type: 'crow', x: 3900, y: 180, patrol: [3750, 4150] },
        { type: 'ratx', x: 4150, y: 400, patrol: [4080, 4300] },
        { type: 'crowx', x: 4400, y: 170, patrol: [4250, 4650] }
      ],
      pickups: [
        { type: 'heart', x: 1880, y: 320 },
        { type: 'heart', x: 3150, y: 310 },
        { type: 'heart', x: 3820, y: 560 },      // breather before the last gauntlet
        { type: 'corn', x: 450, y: 430 }, { type: 'corn', x: 530, y: 430 },
        { type: 'corn', x: 810, y: 340 }, { type: 'corn', x: 890, y: 340 },
        { type: 'corn', x: 1530, y: 420 }, { type: 'corn', x: 1610, y: 420 },
        { type: 'corn', x: 1880, y: 330 }, { type: 'corn', x: 1960, y: 330 },
        { type: 'corn', x: 2230, y: 420 }, { type: 'corn', x: 2310, y: 420 },
        { type: 'corn', x: 2780, y: 410 }, { type: 'corn', x: 2860, y: 410 },
        { type: 'corn', x: 3150, y: 320 }, { type: 'corn', x: 3230, y: 320 },
        { type: 'corn', x: 3510, y: 420 }, { type: 'corn', x: 3590, y: 420 },
        { type: 'corn', x: 3980, y: 410 }, { type: 'corn', x: 4060, y: 410 },
        { type: 'corn', x: 4310, y: 330 }, { type: 'corn', x: 4390, y: 330 },
        { type: 'corn', x: 1100, y: 580 }, { type: 'corn', x: 2400, y: 580 },
        { type: 'corn', x: 3400, y: 580 }, { type: 'corn', x: 4400, y: 580 }
      ],
      endX: 4680
    },
    {
      name: 'The Henhouse Gates',
      width: 5000,
      sky: ['#ff9a5a', '#ffe3b0'],
      groundColor: '#8a5a2b',
      grassColor: '#3fae4a',
      spawn: { x: 80, y: 400 },
      killTarget: 8, // the syndicate's last stand — then the Fox Commander himself
      platforms: [
        { x: 0, y: 620, w: 1400, h: 100 },
        { x: 1520, y: 620, w: 1200, h: 100 },
        { x: 2840, y: 620, w: 2160, h: 100 },   // long run into the final arena
        { x: 420, y: 470, w: 200, h: 24 },
        { x: 800, y: 380, w: 190, h: 24 },
        { x: 1600, y: 460, w: 210, h: 24 },
        { x: 1950, y: 370, w: 180, h: 24 },
        { x: 2300, y: 470, w: 200, h: 24 },
        { x: 2950, y: 460, w: 210, h: 24 },
        { x: 3300, y: 370, w: 180, h: 24 },
        { x: 3650, y: 470, w: 200, h: 24 }
      ],
      enemies: [
        { type: 'rat', x: 520, y: 420, patrol: [450, 680] },
        { type: 'fox', x: 860, y: 320, patrol: [810, 980] },
        { type: 'crow', x: 1250, y: 190, patrol: [1100, 1500] },
        { type: 'ratx', x: 1700, y: 410, patrol: [1630, 1850] },
        { type: 'foxx', x: 2150, y: 400, patrol: [2080, 2300] },
        { type: 'crowx', x: 2600, y: 170, patrol: [2450, 2850] },
        { type: 'fox', x: 3050, y: 390, patrol: [2980, 3200] },
        { type: 'boss', x: 4500, y: 390, patrol: [4150, 4880], mech: 'foxcommander' }
      ],
      pickups: [
        { type: 'heart', x: 830, y: 330 },
        { type: 'heart', x: 2330, y: 420 },
        { type: 'heart', x: 3900, y: 560 },      // breather before the arena
        { type: 'corn', x: 450, y: 430 }, { type: 'corn', x: 530, y: 430 },
        { type: 'corn', x: 830, y: 340 }, { type: 'corn', x: 910, y: 340 },
        { type: 'corn', x: 1640, y: 420 }, { type: 'corn', x: 1720, y: 420 },
        { type: 'corn', x: 1980, y: 330 }, { type: 'corn', x: 2060, y: 330 },
        { type: 'corn', x: 2330, y: 430 }, { type: 'corn', x: 2410, y: 430 },
        { type: 'corn', x: 2980, y: 420 }, { type: 'corn', x: 3060, y: 420 },
        { type: 'corn', x: 3330, y: 330 }, { type: 'corn', x: 3410, y: 330 },
        { type: 'corn', x: 3680, y: 430 }, { type: 'corn', x: 3760, y: 430 },
        { type: 'corn', x: 1100, y: 580 }, { type: 'corn', x: 2500, y: 580 },
        { type: 'corn', x: 3500, y: 580 }
      ],
      endX: 4880
    }
  ];
'''
# fox object now ends the array: "      endX: 4280\n    }\n  ];"
rep('      endX: 4280\n    }\n  ];', new_levels.replace('    },\n    {', '      endX-MARKER\n    },\n    {', 1).replace('      endX-MARKER', '      endX: 4280', 1), 'levels-5-8')
print('levels 5-8 ok')

# ========== 6. fxc sprites in preload ==========
rep("    'harv-idle', 'harv-drive', 'harv-fire', 'harv-saw', 'harv-hurt', 'harv-wreck'",
    "    'harv-idle', 'harv-drive', 'harv-fire', 'harv-saw', 'harv-hurt', 'harv-wreck',\n    'fxc-idle', 'fxc-walk', 'fxc-fire', 'fxc-barrage', 'fxc-hurt', 'fxc-wreck'",
    'fxc-preload')
print('fxc preload ok')

# ========== 7. generalized boss stats ==========
rep('''      const isHarv = def.mech === 'harvester';
      return Object.assign(base, {
        mech: def.mech || 'tank',
        w: 300, h: 230, hp: isHarv ? 50 : 45, maxHp: isHarv ? 50 : 45, speed: isHarv ? 130 : 110,
        damage: 20, bulletDamage: 18,''',
'''      const mech = def.mech || 'tank';
      const bossHp = { tank: 45, harvester: 50, foxcommander: 65 }[mech] || 45;
      return Object.assign(base, {
        mech,
        w: 300, h: 230, hp: bossHp, maxHp: bossHp, speed: mech === 'harvester' ? 130 : mech === 'foxcommander' ? 100 : 110,
        damage: 15, bulletDamage: 18,''', 'boss-stats')
print('boss stats ok')

# ========== 8. boss draw frames via per-mech map ==========
rep('''    const harv = e.mech === 'harvester';
    let frame = harv ? 'harv-drive' : 'boss2';
    if (e.dead) frame = harv ? 'harv-wreck' : 'boss4';
    else if (e.hp / e.maxHp <= 0.33) frame = harv ? 'harv-hurt' : 'boss3';
    else if (e.state === 'ramwindup' || e.state === 'ram') frame = harv ? 'harv-saw' : 'boss1';
    else if (e.state === 'telegraph') frame = harv ? 'harv-fire' : 'boss1';''',
'''    const BOSS_FRAMES = {
      tank: { base: 'boss2', dead: 'boss4', hurt: 'boss3', ram: 'boss1', telegraph: 'boss1' },
      harvester: { base: 'harv-drive', dead: 'harv-wreck', hurt: 'harv-hurt', ram: 'harv-saw', telegraph: 'harv-fire' },
      foxcommander: { base: 'fxc-walk', dead: 'fxc-wreck', hurt: 'fxc-hurt', ram: 'fxc-barrage', telegraph: 'fxc-fire' }
    };
    const fm = BOSS_FRAMES[e.mech] || BOSS_FRAMES.tank;
    let frame = fm.base;
    if (e.dead) frame = fm.dead;
    else if (e.hp / e.maxHp <= 0.33) frame = fm.hurt;
    else if (e.state === 'ramwindup' || e.state === 'ram') frame = fm.ram;
    else if (e.state === 'telegraph') frame = fm.telegraph;
    else if (e.mech === 'foxcommander' && !e.awake) frame = 'fxc-idle';''', 'boss-frames')
print('boss frames ok')

# ========== 9. boss name map ==========
rep("    ctx.fillText(boss.mech === 'harvester' ? 'THE ENFORCER' : 'THE GENERAL', viewW / 2, y - 4);",
    "    ctx.fillText({ tank: 'THE GENERAL', harvester: 'THE ENFORCER', foxcommander: 'THE FOX COMMANDER' }[boss.mech] || 'THE GENERAL', viewW / 2, y - 4);",
    'boss-name')
print('boss name ok')

# ========== 10. fox commander missile barrage instead of a ram ==========
rep('''        } else if (e.state === 'ramwindup') {
          e.vx = 0;
          e.dir = dx > 0 ? 1 : -1;
          if (e.stateT <= 0) {
            e.state = 'ram';
            e.stateT = 0.85;
            audio.blip(90, 0.4, 'sawtooth', 0.12, 60);
          }
        }''',
'''        } else if (e.state === 'ramwindup') {
          e.vx = 0;
          e.dir = dx > 0 ? 1 : -1;
          if (e.stateT <= 0) {
            if (e.mech === 'foxcommander') {
              // missile barrage instead of a charge: arcing shells force the
              // player to keep moving or eat the rain
              const bdir = dx > 0 ? 1 : -1;
              for (let i = 0; i < 5; i++) {
                enemyBullets.push({
                  x: eCX - 40 + i * 20, y: e.y - 30, w: 34, h: 24,
                  vx: bdir * (150 + i * 120), vy: -760 - (i % 2) * 140, grav: 900,
                  damage: e.bulletDamage, glow: Math.random() * 4, shell: true
                });
              }
              audio.blip(160, 0.4, 'sawtooth', 0.14, 200);
              shake(7, 0.3);
              e.state = 'drive';
              e.ramCooldown = 5 + Math.random() * 2;
            } else {
              e.state = 'ram';
              e.stateT = 0.85;
              audio.blip(90, 0.4, 'sawtooth', 0.12, 60);
            }
          }
        }''', 'fxc-barrage')
print('fxc barrage ok')

save('game.js', c)
print('GAME.JS PATCH COMPLETE')
