'use strict';
// Eggsecutioner — 2D action platformer. Canvas engine, no dependencies.
(() => {
  const GAME_VERSION = '0.2.3';
  const canvas = document.getElementById('gameCanvas');
  const ctx = canvas.getContext('2d');

  // ---------- world scaling ----------
  const LOGICAL_H = 720;
  let scale = 1, viewW = 1280, cssW = 1280, cssH = 720, dpr = 1;

  function resize() {
    cssW = Math.max(320, canvas.parentElement.offsetWidth || window.innerWidth);
    cssH = Math.max(320, canvas.parentElement.offsetHeight || window.innerHeight);
    scale = cssH / LOGICAL_H;
    viewW = cssW / scale;
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    ctx.setTransform(dpr * scale, 0, 0, dpr * scale, 0, 0);
  }
  window.addEventListener('resize', resize);
  resize();

  // ---------- audio (tiny synth) ----------
  const audio = {
    ctx: null,
    ensure() {
      if (!this.ctx) {
        try { this.ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { /* no audio */ }
      }
      if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume();
    },
    blip(freq, dur, type = 'square', vol = 0.12, slide = 0) {
      if (!this.ctx) return;
      const t = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, t);
      if (slide) osc.frequency.exponentialRampToValueAtTime(Math.max(30, freq + slide), t + dur);
      gain.gain.setValueAtTime(vol, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + dur);
      osc.connect(gain).connect(this.ctx.destination);
      osc.start(t);
      osc.stop(t + dur + 0.02);
    },
    shoot() { this.blip(880, 0.09, 'square', 0.07, -400); },
    jump() { this.blip(320, 0.14, 'sine', 0.1, 260); },
    doubleJump() { this.blip(420, 0.13, 'sine', 0.1, 340); },
    hit() { this.blip(140, 0.18, 'sawtooth', 0.13, -60); },
    enemyDie() { this.blip(520, 0.22, 'square', 0.1, -420); },
    pickup() { this.blip(660, 0.1, 'sine', 0.09, 300); },
    hurt() { this.blip(110, 0.3, 'sawtooth', 0.15, -50); },
    complete() { this.blip(520, 0.4, 'sine', 0.12, 380); }
  };

  // ---------- input ----------
  const input = { left: false, right: false, shoot: false, jumpHeld: false, jumpBuffer: 0 };

  function pressJump() {
    input.jumpBuffer = 0.12;
    input.jumpHeld = true;
  }
  function releaseJump() { input.jumpHeld = false; }

  const KEYMAP = {
    ArrowLeft: 'left', KeyA: 'left',
    ArrowRight: 'right', KeyD: 'right',
    ArrowUp: 'jump', KeyW: 'jump', Space: 'jump',
    KeyX: 'shoot', KeyK: 'shoot', KeyJ: 'shoot'
  };
  window.addEventListener('keydown', (e) => {
    const action = KEYMAP[e.code];
    if (!action) return;
    e.preventDefault();
    audio.ensure();
    if (action === 'jump') { if (!e.repeat) pressJump(); }
    else input[action] = true;
  });
  window.addEventListener('keyup', (e) => {
    const action = KEYMAP[e.code];
    if (!action) return;
    if (action === 'jump') releaseJump();
    else input[action] = false;
  });

  function bindTouchButton(id, onDown, onUp) {
    const el = document.getElementById(id);
    const down = (e) => { e.preventDefault(); audio.ensure(); el.classList.add('held'); onDown(); };
    const up = (e) => { e.preventDefault(); el.classList.remove('held'); onUp(); };
    el.addEventListener('pointerdown', down);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('pointerleave', up);
    el.addEventListener('contextmenu', (e) => e.preventDefault());
  }
  bindTouchButton('touchLeft', () => { input.left = true; }, () => { input.left = false; });
  bindTouchButton('touchRight', () => { input.right = true; }, () => { input.right = false; });
  bindTouchButton('touchJump', pressJump, releaseJump);
  bindTouchButton('touchShoot', () => { input.shoot = true; }, () => { input.shoot = false; });

  const IS_TOUCH = window.matchMedia?.('(pointer: coarse)').matches || 'ontouchstart' in window;

  // ---------- physics constants ----------
  const GRAVITY = 4000;
  const RUN_SPEED = 570;
  const RUN_ACCEL = 4800;
  const JUMP_VEL = -1520;
  const DOUBLE_JUMP_VEL = -1320;
  const JUMP_CUT = 0.45; // velocity multiplier when jump released early
  const COYOTE_TIME = 0.1;
  const PLAYER_W = 88, PLAYER_H = 104;

  // ---------- save ----------
  const SAVE_KEY = 'eggsecutioner-save';
  const save = Object.assign({
    corn: 0,
    unlockedLevel: 1,
    stars: {},       // levelIndex -> star count
    weapons: ['egg'],
    equipped: 'egg'
  }, JSON.parse(localStorage.getItem(SAVE_KEY) || '{}'));
  function persistSave() { localStorage.setItem(SAVE_KEY, JSON.stringify(save)); }

  // ---------- weapons ----------
  const WEAPONS = {
    egg:       { name: 'EGG',  fullName: 'Egg Lobber',   rate: 3.6, speed: 1120, damage: 1, spread: 1, cost: 0,
                 desc: 'Trusty arcing eggs. Never lets a chicken down.' },
    kernel:    { name: 'KRNL', fullName: 'Kernel Gun',   rate: 8,   speed: 1280, damage: 1, spread: 1, cost: 60,
                 desc: 'Rapid-fire corn kernels. Hoses down anything in front of you.', tint: '#ffd91a', size: 0.7 },
    scrambler: { name: 'SCRM', fullName: 'The Scrambler', rate: 2.2, speed: 1080, damage: 1, spread: 3, cost: 120,
                 desc: 'Three eggs at once in a tight fan. Crowd control.', tint: '#ffe9a8' },
    hardboiled:{ name: 'HARD', fullName: 'Hard-Boiled',  rate: 2.4, speed: 1000, damage: 3, spread: 1, cost: 200,
                 desc: 'Piercing heavy shell. Goes clean through a line of enemies.', tint: '#c8b88e', size: 1.25, pierce: true },
    golden:    { name: 'GOLD', fullName: 'Golden Egg',   rate: 1.5, speed: 920, damage: 4, spread: 1, cost: 320,
                 desc: 'Explodes on impact, damaging everything nearby.', tint: '#ffbf00', size: 1.3, blast: 190 }
  };

  // ---------- levels ----------
  // platforms: solid rects. enemies: rat (melee) / fox (ranged). killTarget stars etc.
  const LEVELS = [
    {
      name: 'The Barnyard',
      width: 3400,
      sky: ['#7ec8ff', '#c8ecff'],
      groundColor: '#8a5a2b',
      grassColor: '#3fae4a',
      spawn: { x: 80, y: 400 },
      killTarget: 8,
      platforms: [
        { x: 0, y: 620, w: 3400, h: 100 },     // ground
        { x: 420, y: 470, w: 220, h: 24 },
        { x: 800, y: 380, w: 200, h: 24 },
        { x: 1150, y: 480, w: 240, h: 24 },
        { x: 1500, y: 360, w: 200, h: 24 },
        { x: 1830, y: 480, w: 220, h: 24 },
        { x: 2200, y: 380, w: 200, h: 24 },
        { x: 2500, y: 470, w: 260, h: 24 },
        { x: 2900, y: 380, w: 200, h: 24 }
      ],
      enemies: [
        { type: 'rat', x: 500, y: 420, patrol: [430, 620] },
        { type: 'rat', x: 860, y: 330, patrol: [810, 980] },
        { type: 'rat', x: 1250, y: 560, patrol: [1100, 1420] },
        { type: 'fox', x: 1560, y: 300, patrol: [1510, 1680] },
        { type: 'rat', x: 1900, y: 430, patrol: [1840, 2030] },
        { type: 'fox', x: 2260, y: 320, patrol: [2210, 2380] },
        { type: 'rat', x: 2600, y: 560, patrol: [2450, 2780] },
        { type: 'fox', x: 2960, y: 320, patrol: [2910, 3080] }
      ],
      pickups: [
        { type: 'heart', x: 830, y: 330 },
        { type: 'heart', x: 2230, y: 330 },
        { type: 'corn', x: 460, y: 430 }, { type: 'corn', x: 540, y: 430 },
        { type: 'corn', x: 1180, y: 440 }, { type: 'corn', x: 1260, y: 440 },
        { type: 'corn', x: 1540, y: 320 }, { type: 'corn', x: 1620, y: 320 },
        { type: 'corn', x: 2540, y: 430 }, { type: 'corn', x: 2620, y: 430 },
        { type: 'corn', x: 2940, y: 340 }, { type: 'corn', x: 3020, y: 340 },
        { type: 'corn', x: 700, y: 580 }, { type: 'corn', x: 1700, y: 580 },
        { type: 'corn', x: 2400, y: 580 }, { type: 'corn', x: 3100, y: 580 }
      ],
      endX: 3280
    },
    {
      name: 'The Cornfields',
      width: 3800,
      sky: ['#ff9a3d', '#ffe3a1'],
      groundColor: '#7a4e24',
      grassColor: '#c9a227',
      spawn: { x: 80, y: 400 },
      killTarget: 10,
      platforms: [
        { x: 0, y: 620, w: 900, h: 100 },      // ground segments with small gaps
        { x: 990, y: 620, w: 860, h: 100 },
        { x: 1940, y: 620, w: 900, h: 100 },
        { x: 2930, y: 620, w: 870, h: 100 },
        { x: 420, y: 470, w: 200, h: 24 },
        { x: 750, y: 370, w: 180, h: 24 },
        { x: 1120, y: 460, w: 220, h: 24 },
        { x: 1450, y: 350, w: 190, h: 24 },
        { x: 1750, y: 470, w: 200, h: 24 },
        { x: 2100, y: 370, w: 190, h: 24 },
        { x: 2400, y: 480, w: 210, h: 24 },
        { x: 2700, y: 360, w: 190, h: 24 },
        { x: 3050, y: 460, w: 220, h: 24 },
        { x: 3350, y: 350, w: 180, h: 24 }
      ],
      enemies: [
        { type: 'rat', x: 500, y: 420, patrol: [430, 600] },
        { type: 'crow', x: 850, y: 200, patrol: [700, 1050] },
        { type: 'rat', x: 1180, y: 410, patrol: [1130, 1320] },
        { type: 'fox', x: 1500, y: 290, patrol: [1460, 1620] },
        { type: 'crow', x: 1900, y: 220, patrol: [1750, 2100] },
        { type: 'rat', x: 2150, y: 320, patrol: [2110, 2270] },
        { type: 'fox', x: 2450, y: 420, patrol: [2410, 2590] },
        { type: 'crow', x: 2750, y: 180, patrol: [2600, 2900] },
        { type: 'rat', x: 3120, y: 410, patrol: [3060, 3250] },
        { type: 'fox', x: 3400, y: 290, patrol: [3360, 3510] }
      ],
      pickups: [
        { type: 'heart', x: 1480, y: 300 },
        { type: 'heart', x: 3080, y: 410 },
        { type: 'corn', x: 450, y: 430 }, { type: 'corn', x: 530, y: 430 },
        { type: 'corn', x: 780, y: 330 }, { type: 'corn', x: 860, y: 330 },
        { type: 'corn', x: 1150, y: 420 }, { type: 'corn', x: 1230, y: 420 },
        { type: 'corn', x: 1780, y: 430 }, { type: 'corn', x: 1860, y: 430 },
        { type: 'corn', x: 2130, y: 330 }, { type: 'corn', x: 2210, y: 330 },
        { type: 'corn', x: 2430, y: 440 }, { type: 'corn', x: 2510, y: 440 },
        { type: 'corn', x: 2730, y: 320 }, { type: 'corn', x: 2810, y: 320 },
        { type: 'corn', x: 3380, y: 310 }, { type: 'corn', x: 3460, y: 310 },
        { type: 'corn', x: 1000, y: 580 }, { type: 'corn', x: 2300, y: 580 },
        { type: 'corn', x: 2950, y: 580 }
      ],
      endX: 3680
    },
    {
      name: 'The Fox Den',
      width: 4200,
      locked: true,
      sky: ['#232338', '#3c3c5c'],
      groundColor: '#3a3a46',
      grassColor: '#55556a',
      spawn: { x: 80, y: 400 },
      killTarget: 12,
      platforms: [{ x: 0, y: 620, w: 4200, h: 100 }],
      enemies: [],
      pickups: [],
      endX: 4080
    }
  ];

  // World scale: all level geometry is authored at half size and scaled x2 at
  // load, so characters occupy Killer Bean proportions (~15% of screen height).
  const WORLD_SCALE = 2;
  for (const lvl of LEVELS) {
    lvl.width *= WORLD_SCALE;
    lvl.endX *= WORLD_SCALE;
    lvl.spawn = { x: lvl.spawn.x * WORLD_SCALE, y: lvl.spawn.y * WORLD_SCALE };
    lvl.platforms = lvl.platforms.map((p) => ({ x: p.x * WORLD_SCALE, y: p.y * WORLD_SCALE, w: p.w * WORLD_SCALE, h: p.h * WORLD_SCALE }));
    lvl.enemies = lvl.enemies.map((e) => ({ ...e, x: e.x * WORLD_SCALE, y: e.y * WORLD_SCALE, patrol: e.patrol ? e.patrol.map((v) => v * WORLD_SCALE) : undefined }));
    lvl.pickups = lvl.pickups.map((p) => ({ ...p, x: p.x * WORLD_SCALE, y: p.y * WORLD_SCALE }));
  }

  // ---------- game state ----------
  let mode = 'title'; // title | levelselect | playing | paused | complete | dead
  let levelIndex = 0;
  let level = null;
  let player = null;
  let enemies = [];
  let bullets = [];
  let enemyBullets = [];
  let pickups = [];
  let particles = [];
  let camX = 0, camY = 0;
  let kills = 0, runCorn = 0, elapsed = 0;

  function makePlayer(spawn) {
    return {
      x: spawn.x, y: spawn.y, w: PLAYER_W, h: PLAYER_H,
      vx: 0, vy: 0, facing: 1, grounded: false,
      jumps: 0, coyote: 0, hp: 100, invincible: 0,
      fireCooldown: 0, dead: false, walkCycle: 0
    };
  }

  function makeEnemy(def) {
    const base = {
      type: def.type, x: def.x, y: def.y, vx: 0, vy: 0,
      patrol: def.patrol, dir: 1, grounded: false, dead: false,
      flash: 0, telegraph: 0, fireCooldown: 1 + Math.random(), walkCycle: Math.random() * 6
    };
    if (def.type === 'rat') {
      return Object.assign(base, { w: 80, h: 60, hp: 2, speed: 140, chargeSpeed: 380, damage: 12, recoil: 0 });
    }
    if (def.type === 'crow') {
      return Object.assign(base, {
        w: 84, h: 68, hp: 2, speed: 170, damage: 14,
        homeY: def.y, state: 'patrol', diveVX: 0, diveVY: 0, bobT: Math.random() * 6
      });
    }
    return Object.assign(base, { w: 92, h: 112, hp: 4, speed: 90, damage: 10, bulletDamage: 16, recoil: 0 });
  }

  function loadLevel(index) {
    levelIndex = index;
    level = LEVELS[index];
    player = makePlayer(level.spawn);
    enemies = level.enemies.map(makeEnemy);
    bullets = [];
    enemyBullets = [];
    pickups = level.pickups.map((p) => Object.assign({ taken: false, bob: Math.random() * 6 }, p));
    particles = [];
    kills = 0;
    runCorn = 0;
    elapsed = 0;
    camX = 0;
    input.jumpBuffer = 0;
  }

  // ---------- collision helpers ----------
  function overlaps(a, b) {
    return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
  }

  function moveWithCollisions(ent, dt) {
    // horizontal
    ent.x += ent.vx * dt;
    for (const p of level.platforms) {
      if (overlaps(ent, p)) {
        if (ent.vx > 0) ent.x = p.x - ent.w;
        else if (ent.vx < 0) ent.x = p.x + p.w;
        ent.vx = 0;
      }
    }
    // vertical
    ent.y += ent.vy * dt;
    ent.grounded = false;
    for (const p of level.platforms) {
      if (overlaps(ent, p)) {
        if (ent.vy > 0) {
          ent.y = p.y - ent.h;
          ent.vy = 0;
          ent.grounded = true;
        } else if (ent.vy < 0) {
          ent.y = p.y + p.h;
          ent.vy = 0;
        }
      }
    }
  }

  function spawnParticles(x, y, color, count, speed = 180) {
    for (let i = 0; i < count; i++) {
      const angle = Math.random() * Math.PI * 2;
      const v = speed * 2 * (0.4 + Math.random() * 0.8);
      particles.push({
        x, y, vx: Math.cos(angle) * v, vy: Math.sin(angle) * v - 80,
        life: 0.5 + Math.random() * 0.4, age: 0, color, size: 6 + Math.random() * 8
      });
    }
  }

  // ---------- player update ----------
  function damagePlayer(amount, fromX) {
    if (player.invincible > 0 || player.dead) return;
    player.hp -= amount;
    player.invincible = 1.2;
    player.vx = (player.x + player.w / 2 < fromX ? -1 : 1) * 520;
    player.vy = -640;
    audio.hurt();
    spawnParticles(player.x + player.w / 2, player.y + 20, '#ff2a4b', 10);
    if (player.hp <= 0) {
      player.hp = 0;
      player.dead = true;
      spawnParticles(player.x + player.w / 2, player.y + 20, '#ffffff', 24, 260);
      setTimeout(() => { if (mode === 'playing') showDeath(); }, 900);
    }
  }

  function updatePlayer(dt) {
    const weapon = WEAPONS[save.equipped] || WEAPONS.egg;

    // horizontal movement
    const moveDir = (input.right ? 1 : 0) - (input.left ? 1 : 0);
    if (moveDir !== 0) {
      player.vx += moveDir * RUN_ACCEL * dt;
      player.vx = Math.max(-RUN_SPEED, Math.min(RUN_SPEED, player.vx));
      player.facing = moveDir;
      player.walkCycle += dt * 10;
    } else {
      const decel = RUN_ACCEL * 1.4 * dt;
      if (Math.abs(player.vx) <= decel) player.vx = 0;
      else player.vx -= Math.sign(player.vx) * decel;
    }

    // jumping: buffer + coyote + double jump
    player.coyote = player.grounded ? COYOTE_TIME : Math.max(0, player.coyote - dt);
    if (player.grounded) player.jumps = 0;
    if (input.jumpBuffer > 0) {
      input.jumpBuffer -= dt;
      const canGroundJump = player.grounded || player.coyote > 0;
      const canDoubleJump = !canGroundJump && player.jumps < 2;
      if (canGroundJump) {
        player.vy = JUMP_VEL;
        player.jumps = 1;
        player.coyote = 0;
        input.jumpBuffer = 0;
        audio.jump();
        spawnParticles(player.x + player.w / 2, player.y + player.h, '#d8c8a8', 5, 90);
      } else if (canDoubleJump) {
        player.vy = DOUBLE_JUMP_VEL;
        player.jumps = 2;
        input.jumpBuffer = 0;
        audio.doubleJump();
        spawnParticles(player.x + player.w / 2, player.y + player.h - 8, '#ffffff', 8, 120);
      }
    }
    // variable jump height
    if (!input.jumpHeld && player.vy < 0) player.vy += GRAVITY * JUMP_CUT * dt * 2;

    player.vy += GRAVITY * dt;
    player.vy = Math.min(player.vy, 1200);
    moveWithCollisions(player, dt);

    // world bounds
    player.x = Math.max(0, Math.min(level.width - player.w, player.x));
    if (player.y > 1600) damagePlayer(999, player.x); // fell out of world

    if (player.invincible > 0) player.invincible -= dt;

    // shooting — flat horizontal, KB style
    player.fireCooldown -= dt;
    if (input.shoot && player.fireCooldown <= 0 && !player.dead) {
      player.fireCooldown = 1 / weapon.rate;
      const bx = player.facing > 0 ? player.x + player.w - 8 : player.x + 8 - 44;
      const by = player.y + 40;
      for (let s = 0; s < weapon.spread; s++) {
        bullets.push({
          x: bx, y: by + (s - (weapon.spread - 1) / 2) * 24,
          w: 32, h: 24, vx: weapon.speed * player.facing, damage: weapon.damage,
          weapon: save.equipped, spin: 0,
          pierce: Boolean(weapon.pierce), blast: weapon.blast || 0,
          size: weapon.size || 1, tint: weapon.tint || null, hitSet: null
        });
      }
      audio.shoot();
    }
  }

  // ---------- enemy update ----------
  function enemyOnSameBand(e) {
    return Math.abs((e.y + e.h) - (player.y + player.h)) < 260;
  }

  function updateEnemy(e, dt) {
    if (e.dead) return;
    e.flash = Math.max(0, e.flash - dt);
    e.walkCycle += dt * 8;

    const playerCX = player.x + player.w / 2;
    const eCX = e.x + e.w / 2;
    const dx = playerCX - eCX;

    if (e.type === 'crow') {
      e.bobT += dt;
      if (e.state === 'patrol') {
        e.vx = e.dir * e.speed;
        if (e.x < e.patrol[0]) e.dir = 1;
        if (e.x + e.w > e.patrol[1]) e.dir = -1;
        e.y = e.homeY + Math.sin(e.bobT * 2.2) * 10;
        // spot the player: dive if roughly below/ahead and not too far
        if (!player.dead && Math.abs(dx) < 680 && player.y > e.y + 120) {
          e.state = 'dive';
          const dist = Math.max(60, Math.abs(dx));
          e.diveVX = (dx / dist) * 460;
          e.diveVY = 600;
          audio.blip(700, 0.15, 'square', 0.05, 300);
        }
      } else if (e.state === 'dive') {
        e.vx = e.diveVX;
        e.y += e.diveVY * dt;
        e.x += 0; // horizontal applied via vx below
        if (e.y > 1120 || e.y + e.h >= player.y && Math.abs(dx) < 120) {
          e.state = 'return';
        }
      } else { // return to home height
        e.vx = e.dir * e.speed * 0.7;
        e.y -= 340 * dt;
        if (e.y <= e.homeY) {
          e.y = e.homeY;
          e.state = 'patrol';
        }
      }
      // crows fly: no gravity — move manually and skip the platform physics
      e.x += e.vx * dt;
      if (!player.dead && overlaps(player, e)) {
        const playerFeet = player.y + player.h;
        const stomping = player.vy > 240 && playerFeet - e.y < e.h * 0.55;
        if (stomping) {
          hitEnemy(e, { damage: 2, x: player.x, y: playerFeet });
          player.vy = -880;
          player.jumps = 1;
          audio.blip(500, 0.1, 'square', 0.09, 200);
        } else {
          damagePlayer(e.damage, e.x + e.w / 2);
          // crows retreat upward after a hit instead of sticking
          e.state = 'return';
        }
      }
      return;
    }

    if (e.recoil > 0) {
      // knocked away from the player briefly after landing a hit — this is
      // what stops enemies sticking to you and draining you by default
      e.recoil -= dt;
      e.vx = -Math.sign(dx || 1) * 260;
    } else if (e.type === 'rat') {
      const playerNear = Math.abs(dx) < 600 && enemyOnSameBand(e) && !player.dead;
      if (playerNear) {
        e.vx = Math.sign(dx) * e.chargeSpeed;
        // rats stop at arm's length instead of overlapping into you
        if (Math.abs(dx) < 70) e.vx = 0;
      } else {
        e.vx = e.dir * e.speed;
        if (e.x < e.patrol[0]) { e.dir = 1; }
        if (e.x + e.w > e.patrol[1]) { e.dir = -1; }
      }
    } else {
      // fox soldier: slow patrol, stops to shoot
      const inRange = Math.abs(dx) < 900 && enemyOnSameBand(e) && !player.dead;
      if (inRange) {
        e.vx = 0;
        e.dir = dx > 0 ? 1 : -1;
        e.fireCooldown -= dt;
        if (e.fireCooldown <= 0 && e.telegraph <= 0) {
          e.telegraph = 0.45;
          e.fireCooldown = 2.1 + Math.random() * 0.5;
        }
      } else {
        e.vx = e.dir * e.speed;
        if (e.x < e.patrol[0]) e.dir = 1;
        if (e.x + e.w > e.patrol[1]) e.dir = -1;
      }
      if (e.telegraph > 0) {
        e.telegraph -= dt;
        if (e.telegraph <= 0) {
          // fire slow readable orb horizontally toward the player's side
          const dir = dx > 0 ? 1 : -1;
          enemyBullets.push({
            x: eCX + dir * 40 - 16, y: e.y + 36, w: 32, h: 32,
            vx: dir * 350, vy: 0, damage: e.bulletDamage, glow: 0
          });
          audio.blip(240, 0.12, 'square', 0.05, -80);
        }
      }
    }

    e.vy += GRAVITY * dt;
    e.vy = Math.min(e.vy, 1100);
    moveWithCollisions(e, dt);
    if (e.y > 1600) { e.dead = true; kills++; }

    // contact: stomp if the player is falling onto the enemy's top half,
    // otherwise the player takes the hit
    if (!player.dead && overlaps(player, e)) {
      const playerFeet = player.y + player.h;
      const stomping = player.vy > 240 && playerFeet - e.y < e.h * 0.55;
      if (stomping) {
        hitEnemy(e, { damage: 2, x: player.x, y: playerFeet });
        player.vy = -880; // bounce
        player.jumps = 1; // stomp restores the double jump
        audio.blip(500, 0.1, 'square', 0.09, 200);
        spawnParticles(eCX, e.y, '#ffffff', 8, 140);
      } else {
        damagePlayer(e.damage, eCX);
        if (!e.dead) e.recoil = 0.7; // the enemy backs off after a successful hit
      }
    }
  }

  function hitEnemy(e, bullet) {
    e.hp -= bullet.damage;
    e.flash = 0.12;
    spawnParticles(bullet.x, bullet.y, '#ffe9a8', 5, 110);
    if (e.hp <= 0) {
      e.dead = true;
      kills++;
      audio.enemyDie();
      spawnParticles(e.x + e.w / 2, e.y + e.h / 2, e.type === 'rat' ? '#9a8a7a' : '#ff8c3a', 16, 220);
      // corn drop
      if (Math.random() < 0.6) {
        pickups.push({ type: 'corn', x: e.x + e.w / 2 - 10, y: e.y, taken: false, bob: 0 });
      }
      updateHud();
    }
  }

  // ---------- projectiles & pickups ----------
  function updateProjectiles(dt) {
    for (const b of bullets) {
      b.x += b.vx * dt;
      b.spin += dt * 12;
      let hitSomething = false;
      for (const p of level.platforms) {
        if (overlaps(b, p)) { hitSomething = true; break; }
      }
      // golden eggs explode on any impact; blast handled below
      if (!hitSomething) {
        for (const e of enemies) {
          if (e.dead || !overlaps(b, e)) continue;
          if (b.pierce) {
            if (!b.hitSet) b.hitSet = new Set();
            if (b.hitSet.has(e)) continue;
            b.hitSet.add(e);
            hitEnemy(e, b);
            // piercing continues flying
          } else {
            hitEnemy(e, b);
            hitSomething = true;
            break;
          }
        }
      }
      if (hitSomething) {
        if (b.blast) {
          spawnParticles(b.x + 8, b.y + 6, '#ffbf00', 22, 260);
          spawnParticles(b.x + 8, b.y + 6, '#ff6b00', 14, 180);
          audio.blip(180, 0.25, 'sawtooth', 0.12, -120);
          const blastCX = b.x + 8;
          const blastCY = b.y + 6;
          for (const e of enemies) {
            if (e.dead) continue;
            const dx = (e.x + e.w / 2) - blastCX;
            const dy = (e.y + e.h / 2) - blastCY;
            if (Math.hypot(dx, dy) < b.blast) hitEnemy(e, b);
          }
        } else {
          spawnParticles(b.x + 8, b.y + 6, '#fff5d8', 6, 120);
        }
        b.dead = true;
      }
      if (b.x < camX - 100 || b.x > camX + viewW + 100) b.dead = true;
    }
    bullets = bullets.filter((b) => !b.dead);

    for (const b of enemyBullets) {
      b.x += b.vx * dt;
      b.glow += dt * 8;
      let hit = false;
      for (const p of level.platforms) {
        if (overlaps(b, p)) { hit = true; break; }
      }
      if (!hit && !player.dead && overlaps(b, player)) {
        damagePlayer(b.damage, b.x);
        hit = true;
      }
      if (hit) {
        spawnParticles(b.x + 8, b.y + 8, '#ff5a4a', 8, 130);
        b.dead = true;
      }
      if (b.x < camX - 100 || b.x > camX + viewW + 100) b.dead = true;
    }
    enemyBullets = enemyBullets.filter((b) => !b.dead);
  }

  function updatePickups(dt) {
    for (const p of pickups) {
      if (p.taken) continue;
      p.bob += dt * 3;
      const box = { x: p.x, y: p.y, w: 44, h: 44 };
      if (!player.dead && overlaps(player, box)) {
        p.taken = true;
        audio.pickup();
        if (p.type === 'heart') {
          player.hp = Math.min(100, player.hp + 30);
          spawnParticles(p.x + 11, p.y + 11, '#ff2a4b', 10, 120);
        } else {
          runCorn += 1;
          spawnParticles(p.x + 11, p.y + 11, '#ffd91a', 8, 110);
        }
        updateHud();
      }
    }
  }

  function updateParticles(dt) {
    for (const p of particles) {
      p.age += dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.vy += 1800 * dt;
    }
    particles = particles.filter((p) => p.age < p.life);
  }

  // ---------- camera ----------
  function updateCamera(dt) {
    const target = player.x + player.w / 2 - viewW * 0.42;
    camX += (target - camX) * Math.min(1, dt * 6);
    camX = Math.max(0, Math.min(Math.max(0, level.width - viewW), camX));
    // vertical follow: bias slightly below the player so more sky stays visible
    const groundBottom = 1440;
    const targetY = Math.max(0, Math.min(Math.max(0, groundBottom - LOGICAL_H), player.y - LOGICAL_H * 0.52));
    camY += (targetY - camY) * Math.min(1, dt * 5);
  }

  // ---------- rendering ----------
  function drawBackground() {
    const grad = ctx.createLinearGradient(0, 0, 0, LOGICAL_H);
    grad.addColorStop(0, level.sky[0]);
    grad.addColorStop(1, level.sky[1]);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, viewW + 2, LOGICAL_H);

    // parallax clouds
    ctx.fillStyle = 'rgba(255,255,255,0.75)';
    for (let i = 0; i < 6; i++) {
      const cx = ((i * 620 - camX * 0.3) % (viewW + 300) + viewW + 300) % (viewW + 300) - 150;
      const cy = 60 + (i % 3) * 70;
      ctx.beginPath();
      ctx.ellipse(cx, cy, 60, 22, 0, 0, Math.PI * 2);
      ctx.ellipse(cx + 34, cy + 6, 44, 18, 0, 0, Math.PI * 2);
      ctx.fill();
    }

    // distant barn silhouettes on level 1 — sit on the horizon, subtle
    if (levelIndex === 0) {
      ctx.fillStyle = 'rgba(140, 30, 55, 0.22)';
      for (const baseX of [700, 2100, 3300]) {
        const bx = baseX - camX * 0.5;
        if (bx < -320 || bx > viewW + 100) continue;
        ctx.fillRect(bx, 500, 180, 120);
        ctx.beginPath();
        ctx.moveTo(bx - 14, 500);
        ctx.lineTo(bx + 90, 440);
        ctx.lineTo(bx + 194, 500);
        ctx.closePath();
        ctx.fill();
      }
    }
  }

  function drawPlatforms() {
    for (const p of level.platforms) {
      const sx = p.x - camX;
      if (sx + p.w < -50 || sx > viewW + 50) continue;
      const isGround = p.h >= 120;
      const py = p.y - camY;
      if (isGround) {
        const dg = ctx.createLinearGradient(0, py, 0, py + p.h);
        dg.addColorStop(0, level.groundColor);
        dg.addColorStop(1, '#5c3a1a');
        ctx.fillStyle = dg;
        ctx.fillRect(sx, py, p.w, p.h);
        ctx.fillStyle = 'rgba(0,0,0,0.15)';
        for (let wx = Math.floor(p.x / 90) * 90; wx < p.x + p.w; wx += 90) {
          const dx = wx - camX + ((wx * 7) % 31);
          const dy = py + 40 + ((wx * 13) % 60);
          if (dx > sx - 10 && dx < sx + p.w) ctx.fillRect(dx, dy, 8, 5);
        }
        ctx.fillStyle = level.grassColor;
        ctx.fillRect(sx, py, p.w, 28);
        ctx.fillStyle = 'rgba(255,255,255,0.22)';
        ctx.fillRect(sx, py, p.w, 7);
        ctx.fillStyle = level.grassColor;
        for (let wx = Math.floor(p.x / 130) * 130; wx < p.x + p.w; wx += 130) {
          const tx = wx - camX + 30;
          if (tx < sx - 10 || tx > sx + p.w - 10) continue;
          ctx.beginPath();
          ctx.moveTo(tx, py);
          ctx.lineTo(tx + 7, py - 18);
          ctx.lineTo(tx + 13, py);
          ctx.closePath();
          ctx.fill();
        }
      } else {
        const wg = ctx.createLinearGradient(0, py, 0, py + p.h);
        wg.addColorStop(0, '#c89a5e');
        wg.addColorStop(0.35, '#a8763e');
        wg.addColorStop(1, '#7a5228');
        ctx.fillStyle = wg;
        ctx.fillRect(sx, py, p.w, p.h);
        ctx.fillStyle = 'rgba(255,255,255,0.28)';
        ctx.fillRect(sx, py, p.w, 5);
        ctx.fillStyle = 'rgba(0,0,0,0.3)';
        ctx.fillRect(sx, py + p.h - 5, p.w, 5);
        ctx.strokeStyle = 'rgba(0,0,0,0.25)';
        ctx.lineWidth = 3;
        for (let wx = Math.ceil(p.x / 96) * 96; wx < p.x + p.w; wx += 96) {
          const lx = wx - camX;
          ctx.beginPath();
          ctx.moveTo(lx, py + 3);
          ctx.lineTo(lx, py + p.h - 3);
          ctx.stroke();
        }
        ctx.strokeStyle = 'rgba(30,27,46,0.5)';
        ctx.lineWidth = 2.5;
        ctx.strokeRect(sx, py, p.w, p.h);
      }
    }
  }

  function drawChicken() {
    if (player.dead) return;
    if (player.invincible > 0 && Math.floor(player.invincible * 12) % 2 === 0) return; // blink
    const cx = player.x - camX + player.w / 2;
    const cy = player.y - camY;
    const f = player.facing;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(f * 2, 2);
    const H = player.h / 2;

    const legSwing = player.grounded && Math.abs(player.vx) > 20 ? Math.sin(player.walkCycle) * 5 : 0;
    // legs
    ctx.strokeStyle = '#ff8c00';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(-6, H - 12);
    ctx.lineTo(-6 + legSwing, H);
    ctx.moveTo(6, H - 12);
    ctx.lineTo(6 - legSwing, H);
    ctx.stroke();

    // body
    ctx.fillStyle = '#fff8ea';
    ctx.strokeStyle = '#1e1b2e';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.ellipse(0, H / 2 + 2, 20, 24, -0.12, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // wing — flaps on double jump / airborne
    const flap = player.grounded ? 0 : Math.sin(elapsed * 26) * 0.5;
    ctx.fillStyle = '#f0e2c8';
    ctx.beginPath();
    ctx.ellipse(-6, H / 2 + 4, 12, 9, -0.5 - flap, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // head
    ctx.fillStyle = '#fff8ea';
    ctx.beginPath();
    ctx.arc(12, 8, 12, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // comb
    ctx.fillStyle = '#ff2a4b';
    ctx.beginPath();
    ctx.arc(6, -3, 4.5, 0, Math.PI * 2);
    ctx.arc(12, -6, 5, 0, Math.PI * 2);
    ctx.arc(18, -3, 4.5, 0, Math.PI * 2);
    ctx.fill();
    // beak
    ctx.fillStyle = '#ff8c00';
    ctx.beginPath();
    ctx.moveTo(22, 6);
    ctx.lineTo(33, 10);
    ctx.lineTo(22, 14);
    ctx.closePath();
    ctx.fill();
    // eye — angry operative eye
    ctx.fillStyle = '#1e1b2e';
    ctx.beginPath();
    ctx.arc(15, 5, 2.6, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#1e1b2e';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(10, 0);
    ctx.lineTo(19, 2.5);
    ctx.stroke();

    // futuristic energy SMG — angular gunmetal body, glowing plasma core
    const weaponDef = WEAPONS[save.equipped] || WEAPONS.egg;
    const glowColor = { egg: '#37e0ff', kernel: '#ffd91a', scrambler: '#7cff6b', hardboiled: '#ff9a3d', golden: '#ffbf00' }[save.equipped] || '#37e0ff';
    const firing = player.fireCooldown > 0;
    // rear stock
    ctx.fillStyle = '#23232e';
    ctx.beginPath();
    ctx.moveTo(10, 14);
    ctx.lineTo(22, 15);
    ctx.lineTo(22, 26);
    ctx.lineTo(11, 27);
    ctx.closePath();
    ctx.fill();
    // main angular body
    const bodyGrad = ctx.createLinearGradient(20, 14, 20, 28);
    bodyGrad.addColorStop(0, '#5a5a70');
    bodyGrad.addColorStop(0.5, '#3a3a4c');
    bodyGrad.addColorStop(1, '#26262f');
    ctx.fillStyle = bodyGrad;
    ctx.beginPath();
    ctx.moveTo(20, 13);
    ctx.lineTo(42, 13);
    ctx.lineTo(46, 17);
    ctx.lineTo(44, 25);
    ctx.lineTo(24, 26);
    ctx.lineTo(20, 21);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = '#15151d';
    ctx.lineWidth = 1.2;
    ctx.stroke();
    // barrel shroud
    ctx.fillStyle = '#2e2e3a';
    ctx.fillRect(44, 15, 12, 8);
    ctx.fillStyle = '#1c1c26';
    ctx.fillRect(54, 16.5, 5, 5);
    // glowing plasma core
    ctx.fillStyle = glowColor;
    ctx.globalAlpha = firing ? 1 : 0.75 + Math.sin(elapsed * 5) * 0.15;
    ctx.beginPath();
    ctx.roundRect(26, 16.5, 12, 6, 2);
    ctx.fill();
    // emitter tip glow
    ctx.beginPath();
    ctx.arc(58, 19, firing ? 4.5 : 2.4, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = 1;
    // grip
    ctx.fillStyle = '#2a2a36';
    ctx.beginPath();
    ctx.moveTo(24, 26);
    ctx.lineTo(30, 26);
    ctx.lineTo(28, 34);
    ctx.lineTo(23, 34);
    ctx.closePath();
    ctx.fill();

    ctx.restore();
  }

  function drawRat(e) {
    if (e.dead) return;
    const cx = e.x - camX + e.w / 2;
    const cy = e.y - camY;
    e = Object.assign({}, e, { w: e.w / 2, h: e.h / 2 });
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(e.dir * 2, 2);
    // tail
    ctx.strokeStyle = '#c8a0a0';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(-e.w / 2, e.h - 8);
    ctx.quadraticCurveTo(-e.w / 2 - 16, e.h - 12, -e.w / 2 - 20, e.h - 22);
    ctx.stroke();
    // body
    ctx.fillStyle = e.flash > 0 ? '#ffffff' : '#8a7a72';
    ctx.strokeStyle = '#1e1b2e';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.ellipse(0, e.h / 2, e.w / 2, e.h / 2 - 2, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // ear + eye + nose
    ctx.fillStyle = '#c8a0a0';
    ctx.beginPath();
    ctx.arc(8, 4, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#1e1b2e';
    ctx.beginPath();
    ctx.arc(12, e.h / 2 - 4, 2.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#ff8ca0';
    ctx.beginPath();
    ctx.arc(e.w / 2 - 1, e.h / 2, 2.8, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawFox(e) {
    if (e.dead) return;
    const cx = e.x - camX + e.w / 2;
    const cy = e.y - camY;
    e = Object.assign({}, e, { w: e.w / 2, h: e.h / 2 });
    const flash = e.flash > 0;
    const telegraphing = e.telegraph > 0;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(e.dir * 2, 2);

    // body
    ctx.fillStyle = flash ? '#ffffff' : '#ff8c3a';
    ctx.strokeStyle = '#1e1b2e';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.ellipse(0, e.h / 2 + 2, 17, 25, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // white chest
    ctx.fillStyle = flash ? '#ffffff' : '#fff0dc';
    ctx.beginPath();
    ctx.ellipse(4, e.h / 2 + 8, 9, 15, 0, 0, Math.PI * 2);
    ctx.fill();
    // head
    ctx.fillStyle = flash ? '#ffffff' : '#ff8c3a';
    ctx.beginPath();
    ctx.moveTo(2, 2);
    ctx.lineTo(26, 12);
    ctx.lineTo(2, 22);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // ears
    ctx.beginPath();
    ctx.moveTo(2, 4);
    ctx.lineTo(-2, -8);
    ctx.lineTo(8, 2);
    ctx.closePath();
    ctx.fill();
    // nose + eye
    ctx.fillStyle = '#1e1b2e';
    ctx.beginPath();
    ctx.arc(25, 12, 2.8, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(11, 10, 2.4, 0, Math.PI * 2);
    ctx.fill();
    // tail
    ctx.fillStyle = flash ? '#ffffff' : '#ff8c3a';
    ctx.beginPath();
    ctx.ellipse(-20, e.h - 18, 12, 7, 0.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#fff0dc';
    ctx.beginPath();
    ctx.ellipse(-28, e.h - 22, 5, 4, 0.5, 0, Math.PI * 2);
    ctx.fill();
    // rifle — flashes when telegraphing
    ctx.fillStyle = telegraphing && Math.floor(elapsed * 12) % 2 === 0 ? '#ffed4a' : '#3a3a48';
    ctx.fillRect(8, e.h / 2 - 2, 30, 7);
    ctx.fillRect(32, e.h / 2 - 4, 8, 5);

    ctx.restore();
  }

  function drawCrow(e) {
    if (e.dead) return;
    const cx = e.x - camX + e.w / 2;
    const cy = e.y - camY;
    const faceDir = e.state === 'dive' ? Math.sign(e.diveVX) || 1 : e.dir;
    const flap = Math.sin(e.bobT * 14) * 0.55;
    ctx.save();
    ctx.translate(cx, cy + e.h / 2);
    ctx.scale(faceDir * 2, 2);
    // wings
    ctx.fillStyle = e.flash > 0 ? '#ffffff' : '#2e2e3e';
    ctx.strokeStyle = '#1e1b2e';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.ellipse(-4, -6, 18, 6, -0.45 - flap, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // body
    ctx.beginPath();
    ctx.ellipse(0, 2, 15, 10, 0.1, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // head + beak
    ctx.beginPath();
    ctx.arc(12, -3, 7, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#ffb400';
    ctx.beginPath();
    ctx.moveTo(17, -4);
    ctx.lineTo(27, -1);
    ctx.lineTo(17, 2);
    ctx.closePath();
    ctx.fill();
    // eye
    ctx.fillStyle = '#ff2a4b';
    ctx.beginPath();
    ctx.arc(13, -4, 2, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawProjectiles() {
    for (const b of bullets) {
      const sx = b.x - camX;
      const sy = b.y - camY;
      ctx.save();
      ctx.translate(sx + 16, sy + 12);
      ctx.rotate(Math.sin(b.spin) * 0.4);
      if (b.tint === '#ffbf00') {
        ctx.fillStyle = 'rgba(255, 191, 0, 0.3)';
        ctx.beginPath();
        ctx.arc(0, 0, 12, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.fillStyle = b.tint || '#fff8ea';
      ctx.strokeStyle = '#c8b88e';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.ellipse(0, 0, 15 * (b.size || 1), 10.5 * (b.size || 1), 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }
    for (const b of enemyBullets) {
      const sx = b.x - camX;
      const sy = b.y - camY;
      const pulse = 1 + Math.sin(b.glow) * 0.15;
      ctx.save();
      ctx.translate(sx + 16, sy + 16);
      ctx.fillStyle = 'rgba(255, 60, 40, 0.35)';
      ctx.beginPath();
      ctx.arc(0, 0, 24 * pulse, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#ff4030';
      ctx.beginPath();
      ctx.arc(0, 0, 12 * pulse, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#ffd0c8';
      ctx.beginPath();
      ctx.arc(-3, -3, 4.4, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }

  function drawPickups() {
    for (const p of pickups) {
      if (p.taken) continue;
      const bobY = Math.sin(p.bob) * 4;
      const sx = p.x - camX;
      const sy = p.y - camY + bobY;
      if (sx < -40 || sx > viewW + 40) continue;
      ctx.save();
      ctx.translate(sx + 22, sy + 22);
      ctx.scale(2, 2);
      if (p.type === 'heart') {
        ctx.fillStyle = '#ff2a4b';
        ctx.beginPath();
        ctx.moveTo(0, 8);
        ctx.bezierCurveTo(-12, -2, -7, -10, 0, -4);
        ctx.bezierCurveTo(7, -10, 12, -2, 0, 8);
        ctx.fill();
      } else {
        ctx.rotate(0.3);
        ctx.fillStyle = '#ffd91a';
        ctx.strokeStyle = '#c89500';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.ellipse(0, 0, 6, 11, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = '#3fae4a';
        ctx.beginPath();
        ctx.ellipse(-5, 6, 3, 7, 0.5, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
  }

  function drawParticles() {
    for (const p of particles) {
      const alpha = 1 - p.age / p.life;
      ctx.globalAlpha = alpha;
      ctx.fillStyle = p.color;
      ctx.fillRect(p.x - camX - p.size / 2, p.y - camY - p.size / 2, p.size, p.size);
    }
    ctx.globalAlpha = 1;
  }

  function drawEndFlag() {
    const sx = level.endX - camX;
    if (sx < -120 || sx > viewW + 120) return;
    // coop exit: red barn door sitting on the ground
    const gy = 1240 - camY;
    ctx.fillStyle = '#c2173a';
    ctx.fillRect(sx - 40, gy - 200, 160, 200);
    ctx.fillStyle = '#8a0e26';
    ctx.beginPath();
    ctx.moveTo(sx - 56, gy - 200);
    ctx.lineTo(sx + 40, gy - 280);
    ctx.lineTo(sx + 136, gy - 200);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = '#6b0a1c';
    ctx.lineWidth = 5;
    ctx.strokeRect(sx - 40, gy - 200, 160, 200);
    ctx.fillStyle = '#5c5c6e';
    ctx.fillRect(sx + 8, gy - 110, 64, 110);
    ctx.fillStyle = '#ffd91a';
    ctx.font = '900 30px system-ui';
    ctx.textAlign = 'center';
    ctx.fillText('COOP', sx + 40, gy - 140);
  }

  function render() {
    ctx.save();
    ctx.clearRect(0, 0, viewW + 2, LOGICAL_H);
    drawBackground();
    if (level) {
      drawEndFlag();
      drawPlatforms();
      drawPickups();
      for (const e of enemies) {
        if (e.type === 'rat') drawRat(e);
        else if (e.type === 'crow') drawCrow(e);
        else drawFox(e);
      }
      drawProjectiles();
      if (player) drawChicken();
      drawParticles();
    }
    ctx.restore();
  }

  // ---------- HUD ----------
  const ui = {
    hud: document.getElementById('hud'),
    killCount: document.getElementById('killCount'),
    killTarget: document.getElementById('killTarget'),
    healthValue: document.getElementById('healthValue'),
    cornCount: document.getElementById('cornCount'),
    weaponIcon: document.getElementById('weaponIcon'),
    touchControls: document.getElementById('touchControls'),
    titleOverlay: document.getElementById('titleOverlay'),
    levelSelectOverlay: document.getElementById('levelSelectOverlay'),
    pauseOverlay: document.getElementById('pauseOverlay'),
    completeOverlay: document.getElementById('completeOverlay'),
    deadOverlay: document.getElementById('deadOverlay'),
    levelGrid: document.getElementById('levelGrid'),
    starRow: document.getElementById('starRow'),
    completeStats: document.getElementById('completeStats'),
    completeTitle: document.getElementById('completeTitle'),
    deadStats: document.getElementById('deadStats'),
    controlsHint: document.getElementById('controlsHint')
  };

  function updateHud() {
    ui.killCount.textContent = kills;
    ui.killTarget.textContent = level ? level.killTarget : 0;
    ui.healthValue.textContent = Math.max(0, Math.round(player ? player.hp : 100));
    ui.cornCount.textContent = save.corn + runCorn;
    ui.weaponIcon.textContent = (WEAPONS[save.equipped] || WEAPONS.egg).name;
  }

  function setOverlay(el, visible) {
    el.classList.toggle('visible', visible);
  }
  function clearOverlays() {
    for (const el of [ui.titleOverlay, ui.levelSelectOverlay, ui.pauseOverlay, ui.completeOverlay, ui.deadOverlay, armoryOverlay]) {
      setOverlay(el, false);
    }
  }

  // ---------- flow ----------
  function startLevel(index) {
    loadLevel(index);
    mode = 'playing';
    clearOverlays();
    ui.hud.hidden = false;
    ui.touchControls.hidden = !IS_TOUCH;
    updateHud();
  }

  function showLevelSelect() {
    mode = 'levelselect';
    clearOverlays();
    ui.levelGrid.innerHTML = '';
    LEVELS.forEach((lvl, i) => {
      const tile = document.createElement('button');
      const locked = i + 1 > save.unlockedLevel || lvl.locked;
      tile.className = 'level-tile' + (locked ? ' locked' : '');
      const stars = save.stars[i] || 0;
      tile.innerHTML = locked
        ? `<span>&#128274;</span><span class="level-name">${lvl.name}</span>`
        : `<span>${i + 1}</span><span class="stars">${'★'.repeat(stars)}${'☆'.repeat(3 - stars)}</span><span class="level-name">${lvl.name}</span>`;
      if (!locked) {
        tile.addEventListener('click', () => { audio.ensure(); startLevel(i); });
      }
      ui.levelGrid.appendChild(tile);
    });
    setOverlay(ui.levelSelectOverlay, true);
  }

  function computeStars() {
    let stars = 1; // completed
    if (kills >= level.killTarget) stars += 1;
    if (player.hp >= 70) stars += 1;
    return stars;
  }

  function showComplete() {
    mode = 'complete';
    audio.complete();
    const stars = computeStars();
    save.stars[levelIndex] = Math.max(save.stars[levelIndex] || 0, stars);
    save.unlockedLevel = Math.max(save.unlockedLevel, Math.min(LEVELS.length, levelIndex + 2));
    save.corn += runCorn;
    persistSave();
    ui.completeTitle.textContent = `${level.name} Complete`;
    ui.starRow.textContent = '★'.repeat(stars) + '☆'.repeat(3 - stars);
    ui.completeStats.textContent = `Kills ${kills}/${level.killTarget} · Corn +${runCorn} · Health ${Math.round(player.hp)}`;
    document.getElementById('nextLevelButton').style.display = levelIndex + 1 < LEVELS.length ? '' : 'none';
    setOverlay(ui.completeOverlay, true);
  }

  function showDeath() {
    mode = 'dead';
    ui.deadStats.textContent = `Kills ${kills}/${level.killTarget} · Corn lost (bank it by finishing!)`;
    setOverlay(ui.deadOverlay, true);
  }

  function checkLevelEnd() {
    if (player.dead || mode !== 'playing') return;
    if (player.x + player.w >= level.endX) {
      showComplete();
    }
  }

  function togglePause() {
    if (mode === 'playing') {
      mode = 'paused';
      setOverlay(ui.pauseOverlay, true);
    } else if (mode === 'paused') {
      mode = 'playing';
      setOverlay(ui.pauseOverlay, false);
    }
  }

  // ---------- armory ----------
  const armoryOverlay = document.getElementById('armoryOverlay');
  const weaponListEl = document.getElementById('weaponList');
  const armoryCornEl = document.getElementById('armoryCorn');

  function renderArmory() {
    armoryCornEl.textContent = save.corn;
    weaponListEl.innerHTML = '';
    for (const [key, w] of Object.entries(WEAPONS)) {
      const owned = save.weapons.includes(key);
      const equipped = save.equipped === key;
      const row = document.createElement('div');
      row.className = 'weapon-row' + (equipped ? ' equipped' : '');
      const info = document.createElement('div');
      info.style.flex = '1';
      info.innerHTML = `<div class="w-name">${w.fullName}</div><div class="w-desc">${w.desc}</div>`;
      const btn = document.createElement('button');
      btn.className = 'w-action' + (owned ? ' owned' : '');
      if (equipped) {
        btn.textContent = 'Equipped';
        btn.disabled = true;
      } else if (owned) {
        btn.textContent = 'Equip';
        btn.addEventListener('click', () => {
          save.equipped = key;
          persistSave();
          renderArmory();
        });
      } else {
        btn.textContent = `${w.cost} corn`;
        btn.disabled = save.corn < w.cost;
        btn.addEventListener('click', () => {
          if (save.corn < w.cost) return;
          save.corn -= w.cost;
          save.weapons.push(key);
          save.equipped = key;
          persistSave();
          renderArmory();
        });
      }
      row.appendChild(info);
      row.appendChild(btn);
      weaponListEl.appendChild(row);
    }
  }

  document.getElementById('armoryButton').addEventListener('click', () => {
    clearOverlays();
    renderArmory();
    setOverlay(armoryOverlay, true);
  });
  document.getElementById('armoryBackButton').addEventListener('click', () => {
    clearOverlays();
    showLevelSelect();
  });
  document.getElementById('armoryCloseX').addEventListener('click', () => {
    clearOverlays();
    showLevelSelect();
  });

  // ---------- UI wiring ----------
  document.getElementById('playButton').addEventListener('click', () => { audio.ensure(); showLevelSelect(); });
  document.getElementById('levelBackButton').addEventListener('click', () => {
    mode = 'title';
    clearOverlays();
    setOverlay(ui.titleOverlay, true);
  });
  document.getElementById('pauseButton').addEventListener('click', togglePause);
  document.getElementById('resumeButton').addEventListener('click', togglePause);
  document.getElementById('restartButton').addEventListener('click', () => startLevel(levelIndex));
  document.getElementById('quitButton').addEventListener('click', () => {
    clearOverlays();
    ui.hud.hidden = true;
    ui.touchControls.hidden = true;
    showLevelSelect();
  });
  document.getElementById('retryButton').addEventListener('click', () => startLevel(levelIndex));
  document.getElementById('deadMenuButton').addEventListener('click', () => {
    clearOverlays();
    ui.hud.hidden = true;
    ui.touchControls.hidden = true;
    showLevelSelect();
  });
  document.getElementById('nextLevelButton').addEventListener('click', () => startLevel(levelIndex + 1));
  document.getElementById('replayButton').addEventListener('click', () => startLevel(levelIndex));
  document.getElementById('completeMenuButton').addEventListener('click', () => {
    clearOverlays();
    ui.hud.hidden = true;
    ui.touchControls.hidden = true;
    showLevelSelect();
  });
  window.addEventListener('keydown', (e) => {
    if (e.code === 'Escape' && (mode === 'playing' || mode === 'paused')) togglePause();
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && mode === 'playing') togglePause();
  });
  if (IS_TOUCH) {
    ui.controlsHint.textContent = 'Left pad to move · UP to jump ×2 · FIRE to shoot';
  }

  // ---------- main loop ----------
  let lastTime = performance.now();
  let accumulator = 0;
  const STEP = 1 / 120;

  function frame(now) {
    requestAnimationFrame(frame);
    let dt = Math.min(0.1, (now - lastTime) / 1000);
    lastTime = now;
    if (mode !== 'playing') {
      render();
      return;
    }
    accumulator += dt;
    while (accumulator >= STEP) {
      accumulator -= STEP;
      elapsed += STEP;
      updatePlayer(STEP);
      if (!player.dead) {
        for (const e of enemies) updateEnemy(e, STEP);
      } else {
        for (const e of enemies) {
          e.vx = 0;
          e.vy += GRAVITY * STEP;
          moveWithCollisions(e, STEP);
        }
      }
      updateProjectiles(STEP);
      updatePickups(STEP);
      updateParticles(STEP);
      updateCamera(STEP);
      checkLevelEnd();
    }
    updateHud();
    render();
  }

  // title screen backdrop: load level 1 silently for the scenery
  loadLevel(0);
  camX = 0;
  requestAnimationFrame(frame);
})();
