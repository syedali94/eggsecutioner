'use strict';
// Eggsecutioner — 2D action platformer. Canvas engine, no dependencies.
(() => {
  const GAME_VERSION = '1.2.4';
  const canvas = document.getElementById('gameCanvas');
  const ctx = canvas.getContext('2d');

  // ---------- world scaling ----------
  const LOGICAL_H = 720;
  let scale = 1, viewW = 1280, cssW = 1280, cssH = 720, dpr = 1, viewYOff = 0;

  function resize() {
    cssW = Math.max(320, canvas.parentElement.offsetWidth || window.innerWidth);
    cssH = Math.max(320, canvas.parentElement.offsetHeight || window.innerHeight);
    scale = cssH / LOGICAL_H;
    viewW = cssW / scale;
    // never let the viewport go narrower than fox aggro range — on 4:3 tablets
    // foxes could shoot from offscreen. Zoom out and center instead.
    if (viewW < 1080) {
      scale = cssW / 1080;
      viewW = 1080;
    }
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    // vertical centering offset when zoomed out (world is shorter than canvas)
    viewYOff = Math.max(0, (cssH / scale - LOGICAL_H) / 2);
    ctx.setTransform(dpr * scale, 0, 0, dpr * scale, 0, dpr * scale * viewYOff);
  }
  window.addEventListener('resize', resize);
  resize();

  // viewport zoom is a game-breaking gesture on mobile: a two-thumb combat grip
  // reads as a pinch, the page zooms, and the fixed touch buttons fly offscreen.
  // iOS Safari ignores user-scalable=no, so the only defense is eating the gestures.
  // Panels keep their scroll, buttons keep their clicks — only bare game surface is locked.
  document.addEventListener('gesturestart', (e) => e.preventDefault());
  document.addEventListener('gesturechange', (e) => e.preventDefault());
  document.addEventListener('gestureend', (e) => e.preventDefault());
  document.addEventListener('touchstart', (e) => {
    if (e.target.closest('.panel, button, input, textarea, select, a')) return;
    e.preventDefault();
  }, { passive: false });
  document.addEventListener('touchmove', (e) => {
    if (e.target.closest('.panel')) return; // armory/settings panels must scroll
    e.preventDefault();
  }, { passive: false });
  document.addEventListener('dblclick', (e) => {
    if (!e.target.closest('.panel, button, input')) e.preventDefault();
  });

  // ---------- sprite assets ----------
  const SPRITES = {};
  const SPRITE_FILES = [
    'chicken-r0c0', 'chicken-r0c1', 'chicken-r0c2', 'chicken-r1c0', 'chicken-r1c1',
    'chicken-r2c0', 'chicken-r2c1', 'chicken-r2c2',
    'rat-r0c0', 'rat-r0c1', 'rat-r0c2', 'rat-r1c0', 'rat-r1c1', 'rat-r1c2',
    'fox-r0c0', 'fox-r0c1', 'fox-r0c2', 'fox-r1c0', 'fox-r1c1', 'fox-r1c2',
    'crow-r0c0', 'crow-r0c1', 'crow-r1c0', 'crow-r1c1', 'crow-r1c2',
    'ratx-r0c0', 'ratx-r0c1', 'ratx-r0c2', 'ratx-r1c0', 'ratx-r1c1', 'ratx-r1c2',
    'foxx-r0c0', 'foxx-r0c1', 'foxx-r0c2', 'foxx-r1c0', 'foxx-r1c1', 'foxx-r1c2',
    'crowx-r0c0', 'crowx-r0c1', 'crowx-r1c0', 'crowx-r1c1', 'crowx-r1c2',
    'env0', 'env1', 'env2', 'env3', 'env4', 'env5', 'env6', 'env7', 'env8', 'env9', 'grass-strip',
    'prop0', 'prop2', 'prop3', 'prop4', 'prop5', 'prop6',
    'boss1', 'boss2', 'boss0', 'boss3', 'boss4',
    'harv-idle', 'harv-drive', 'harv-fire', 'harv-saw', 'harv-hurt', 'harv-wreck',
    'fxc-idle', 'fxc-walk', 'fxc-fire', 'fxc-barrage', 'fxc-hurt', 'fxc-wreck', 'coop',
    'ck-idle', 'ck-walk1', 'ck-walk2', 'ck-flap', 'ck-hurt', 'ck-sprint', 'ck-dead', 'ck-aim', 'ck-celebrate',
    'wpn-egg', 'wpn-kernel', 'wpn-scrambler', 'wpn-hardboiled', 'wpn-golden', 'wpn-drumstick', 'wpn-heatlamp',
    'proj-egg', 'proj-kernel', 'proj-scrambler', 'proj-hardboiled', 'proj-golden', 'proj-drumstick', 'proj-beam'
  ];
  const BG_FILES = { 0: 'assets/bg-barnyard.jpg', 1: 'assets/bg-cornfield.jpg', 2: 'assets/bg-silo.jpg', 3: 'assets/bg-foxden.jpg', 4: 'assets/bg-mountain.jpg', 5: 'assets/bg-city.jpg', 6: 'assets/bg-scrapyard.jpg', 7: 'assets/bg-henhouse.jpg' };
  const BGS = {};
  // bake wrap-blended tiles: the right edge band is crossfaded toward the
  // wrapped-around left edge, so plain (unflipped) tiling has no seam — and no
  // mirrored symmetry either
  function bakeBgStrip(im) {
    // offset-tile method: shift the image half a width so the tile EDGES come
    // from the continuous middle of the source — seamless by construction.
    // the original seam relocates to the tile center, where it is hidden by a
    // narrow reversed-mirror dissolve: continuous at both ends, no hard line,
    // and no full-tile mirror symmetry (the old artifact).
    const W = im.width, H = im.height;
    const half = Math.floor(W / 2);
    const strip = document.createElement('canvas');
    strip.width = W;
    strip.height = H;
    const c = strip.getContext('2d');
    const cx = W - half; // seam x in tile space
    c.drawImage(im, half, 0, W - half, H, 0, 0, W - half, H);
    c.drawImage(im, 0, 0, half, H, cx, 0, half, H);
    const B = Math.round(W * 0.18);
    const slices = 48;
    for (let i = 0; i < slices; i++) {
      const frac = i / slices;
      const colW = Math.ceil(B / slices) + 1;
      const destX = cx - B + frac * B;
      const srcX = Math.max(0, (1 - frac) * B - colW);
      c.save();
      c.globalAlpha = frac * frac; // ease in: most blending happens near the seam
      c.drawImage(im, srcX, 0, colW, H, destX, 0, colW, H);
      c.restore();
    }
    return strip;
  }
  const BGSTRIPS = {};
  let assetsReady = false;
  {
    const jobs = [];
    for (const name of SPRITE_FILES) {
      jobs.push(new Promise((res) => {
        const im = new Image();
        im.onload = () => { SPRITES[name] = im; res(); };
        im.onerror = () => res();
        im.src = 'assets/frames/' + name + '.png';
      }));
    }
    for (const [k, file] of Object.entries(BG_FILES)) {
      jobs.push(new Promise((res) => {
        const im = new Image();
        im.onload = () => { BGS[k] = im; BGSTRIPS[k] = bakeBgStrip(im); res(); };
        im.onerror = () => res();
        im.src = file;
      }));
    }
    Promise.all(jobs).then(() => {
      assetsReady = true;
      const pb = document.getElementById('playButton');
      if (pb) { pb.disabled = false; pb.textContent = 'Play'; }
    if (typeof refreshPlayLabel === 'function') refreshPlayLabel();
    });
  }

  // draw a sprite centered at (cx, cy)
  function drawSpriteCentered(img, cx, cy, h, flip, alpha) {
    if (!img) return;
    const w = h * (img.width / img.height);
    ctx.save();
    ctx.translate(cx, cy);
    if (flip) ctx.scale(-1, 1);
    if (alpha !== undefined) ctx.globalAlpha = alpha;
    ctx.drawImage(img, -w / 2, -h / 2, w, h);
    ctx.restore();
  }

  // draw a sprite anchored bottom-center at world coords, scaled to height h
  function drawSprite(img, cx, bottomY, h, flip, alpha) {
    if (!img) return;
    const w = h * (img.width / img.height);
    ctx.save();
    ctx.translate(cx, bottomY);
    if (flip) ctx.scale(-1, 1);
    if (alpha !== undefined) ctx.globalAlpha = alpha;
    ctx.drawImage(img, -w / 2, -h, w, h);
    ctx.restore();
  }

  // ---------- audio (tiny synth) ----------
  const audio = {
    ctx: null,
    ensure() {
      if (!this.ctx) {
        try { this.ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { /* no audio */ }
      }
      if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume();
    },
    muted: localStorage.getItem('eggsecutioner-muted') === '1',
    blip(freq, dur, type = 'square', vol = 0.12, slide = 0) {
      if (!this.ctx || this.muted) return;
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
    complete() { this.blip(520, 0.4, 'sine', 0.12, 380); },
    // tiny step-sequenced bass+hat loop — no audio files, a few hundred bytes
    music: {
      timer: null, step: 0,
      // driving minor-key bass groove (Hz); 0 = rest
      bass: [110, 0, 110, 0, 130.8, 0, 110, 0, 98, 0, 98, 0, 123.5, 0, 146.8, 130.8],
      start(audio) {
        if (this.timer || !audio.ctx) return;
        this.timer = setInterval(() => {
          if (audio.muted || !audio.ctx) return;
          const s = this.step % 16;
          const f = this.bass[s];
          if (f) audio.blip(f, 0.16, 'sawtooth', 0.045, 0);
          if (s % 2 === 0) audio.blip(4200, 0.03, 'square', 0.012, 0); // hat tick
          if (s === 0 || s === 8) audio.blip(55, 0.1, 'sine', 0.07, -20);  // kick thump
          this.step++;
        }, 160);
      }
    }
  };

  // ---------- input ----------
  const input = { left: false, right: false, shoot: false, shootEdgeT: 0, jumpHeld: false, jumpBuffer: 0 };

  function pressJump() {
    input.jumpBuffer = 0.12;
    input.jumpHeld = true;
  }
  function releaseJump() { input.jumpHeld = false; }

  const KEYMAP = {
    ArrowLeft: 'left', KeyA: 'left',
    ArrowRight: 'right', KeyD: 'right',
    ArrowUp: 'jump', KeyW: 'jump', Space: 'jump',
    KeyX: 'shoot', KeyK: 'shoot', KeyJ: 'shoot',
    KeyQ: 'weapon', KeyE: 'weapon'
  };
  window.addEventListener('keydown', (e) => {
    const action = KEYMAP[e.code];
    if (!action) return;
    e.preventDefault();
    audio.ensure();
    if (action === 'jump') { if (!e.repeat) pressJump(); }
    else if (action === 'weapon') { if (!e.repeat) cycleWeapon(); }
    else if (action === 'shoot') {
      if (!e.repeat) input.shootEdgeT = 0.25;
      input.shoot = true;
    } else input[action] = true;
  });
  window.addEventListener('keyup', (e) => {
    const action = KEYMAP[e.code];
    if (!action) return;
    if (action === 'jump') releaseJump();
    else input[action] = false;
  });

  // releasing every input when the page loses focus — without this a held
  // touch/key stays latched forever if a call or notification interrupts play
  function clearAllInputs() {
    input.left = input.right = input.shoot = input.jump = false;
    input.jumpBuffer = 0;
    document.querySelectorAll('.held').forEach((el) => el.classList.remove('held'));
  }
  window.addEventListener('blur', clearAllInputs);
  document.addEventListener('visibilitychange', () => { if (document.hidden) clearAllInputs(); });

  // rotate through owned weapons mid-level — the armory shouldn't be menu-only
  function cycleWeapon() {
    if (!save.weapons || save.weapons.length < 2) return;
    const i = save.weapons.indexOf(save.equipped);
    save.equipped = save.weapons[(i + 1) % save.weapons.length];
    updateHud();
    audio.pickup();
    spawnParticles(player.x + player.w / 2, player.y + 20, '#a8e8ff', 6, 120);
  }

  function bindTouchButton(id, onDown, onUp) {
    const el = document.getElementById(id);
    const down = (e) => {
      e.preventDefault();
      audio.ensure();
      // capture the pointer so sliding a thumb off the button keeps the press alive
      try { el.setPointerCapture(e.pointerId); } catch (err) { /* older browsers */ }
      el.classList.add('held');
      onDown();
    };
    const up = (e) => { e.preventDefault(); el.classList.remove('held'); onUp(); };
    el.addEventListener('pointerdown', down);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('contextmenu', (e) => e.preventDefault());
  }
  // long-pressing any image (the FIRE button's egg sprite especially) must never
  // pop the browser save-image/share sheet — suppress context menus game-wide
  document.addEventListener('contextmenu', (e) => e.preventDefault());
  document.addEventListener('dragstart', (e) => e.preventDefault());
  bindTouchButton('touchLeft', () => { input.left = true; }, () => { input.left = false; });
  bindTouchButton('touchRight', () => { input.right = true; }, () => { input.right = false; });
  bindTouchButton('touchJump', pressJump, releaseJump);
  bindTouchButton('touchShoot', () => { input.shootEdgeT = 0.25; input.shoot = true; }, () => { input.shoot = false; });
  bindTouchButton('touchWeapon', cycleWeapon, () => {});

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
  let loadedSave = {};
  try {
    loadedSave = JSON.parse(localStorage.getItem(SAVE_KEY) || '{}') || {};
  } catch (e) {
    loadedSave = {}; // one corrupt write should never white-screen the game
  }
  const save = Object.assign({
    version: 1,
    corn: 0,
    unlockedLevel: 1,
    stars: {},       // levelIndex -> star count
    weapons: ['egg'],
    equipped: 'egg',
    introSeen: false,
    cornCollected: {},  // levelIndex -> [pickup indices] already banked (one-time corn)
    settings: { btnSize: 1, btnOpacity: 0.78, lefty: false, shake: true }
  }, loadedSave);
  function mergeCloudSave(cloud) {
    if (!cloud) return;
    save.corn = Math.max(save.corn, cloud.corn || 0);
    save.unlockedLevel = Math.max(save.unlockedLevel, cloud.unlocked_level || 1);
    save.endlessBest = Math.max(save.endlessBest || 0, cloud.endless_best || 0);
    const cstars = cloud.stars || {};
    for (const k of Object.keys(cstars)) save.stars[k] = Math.max(save.stars[k] || 0, cstars[k] || 0);
    const cw = cloud.weapons || [];
    for (const w of cw) if (!save.weapons.includes(w)) save.weapons.push(w);
    const cc = cloud.corn_collected || {};
    for (const lv of Object.keys(cc)) {
      const mine = save.cornCollected[lv] || [];
      save.cornCollected[lv] = [...new Set([...mine, ...cc[lv]])];
    }
    save.introSeen = save.introSeen || !!cloud.intro_seen;
    persistSave();
  }
  let cloudSyncReady = !(window.__eggCloud && window.__eggCloud.configured);
  if (!cloudSyncReady) {
    window.__eggCloud.pullSave()
      .then((cloud) => { cloudSyncReady = true; mergeCloudSave(cloud); })
      .catch(() => { cloudSyncReady = true; });
  }
  if (!save.settings) save.settings = { btnSize: 1, btnOpacity: 0.78, lefty: false, shake: true };

  function applySettings() {
    const s = save.settings;
    document.documentElement.style.setProperty('--btnscale', s.btnSize);
    document.documentElement.style.setProperty('--btnopacity', s.btnOpacity);
    document.body.classList.toggle('lefty', !!s.lefty);
  }

  function persistSave() {
    localStorage.setItem(SAVE_KEY, JSON.stringify(save));
    if (window.__eggCloud && cloudSyncReady) window.__eggCloud.pushSave(save);
  }

  // ---------- weapons ----------
  const WEAPONS = {
    egg:       { name: 'EGG',  fullName: 'Egg Lobber',   rate: 3.6, speed: 1120, damage: 1, spread: 1, cost: 0,
                 desc: 'Trusty straight shots. Never lets a chicken down.' },
    kernel:    { name: 'KRNL', fullName: 'Kernel Gun',   rate: 6,   speed: 1280, damage: 1, spread: 1, cost: 50,
                 desc: 'Rapid-fire corn. Hoses down anything ahead.', tint: '#ffd91a', size: 0.7 },
    scrambler: { name: 'SCRM', fullName: 'The Scrambler', rate: 2.2, speed: 1080, damage: 1, spread: 3, cost: 120,
                 desc: 'Three eggs at once in a tight fan. Crowd control.', tint: '#ffe9a8' },
    hardboiled:{ name: 'HARD', fullName: 'Hard-Boiled',  rate: 2.4, speed: 1000, damage: 3, spread: 1, cost: 200,
                 desc: 'Piercing heavy shell. Cleans through a line.', tint: '#c8b88e', size: 1.25, pierce: true },
    golden:    { name: 'GOLD', fullName: 'Golden Egg',   rate: 1.8, speed: 920, damage: 6, spread: 1, cost: 320,
                 desc: 'Explodes on impact. Splash damage.', tint: '#ffbf00', size: 1.3, blast: 190 },
    drumstick: { name: 'DRUM', fullName: 'Drumstick Boomerang', rate: 1.7, speed: 1150, damage: 2, spread: 1, cost: 260,
                 desc: 'Flies out, comes back. Hits everything twice.',
                 tint: '#c98a4a', size: 1.2, pierce: true, boomerang: true },
    heatlamp:  { name: 'HEAT', fullName: 'The Heat Lamp', rate: 0, speed: 0, damage: 0, spread: 1, cost: 420,
                 desc: 'Continuous beam. Everything in the line cooks.',
                 tint: '#ff7a2a', beam: true, dps: 13 }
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
        { type: 'rat', x: 680, y: 560, patrol: [640, 790] },
        { type: 'rat', x: 860, y: 330, patrol: [810, 980] },
        { type: 'rat', x: 1250, y: 560, patrol: [1100, 1420] },
        { type: 'fox', x: 1560, y: 300, patrol: [1510, 1680] },
        { type: 'rat', x: 2090, y: 560, patrol: [2050, 2190] },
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
        { x: 0, y: 620, w: 1200, h: 100 },     // pit-free opening third — learn crows first
        { x: 1290, y: 620, w: 560, h: 100 },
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
        { type: 'rat', x: 700, y: 560, patrol: [640, 820] },
        { type: 'crow', x: 850, y: 200, patrol: [700, 1050] },
        { type: 'rat', x: 1180, y: 410, patrol: [1130, 1320] },
        { type: 'fox', x: 1500, y: 290, patrol: [1460, 1620] },
        { type: 'crow', x: 1900, y: 220, patrol: [1750, 2100] },
        { type: 'rat', x: 2150, y: 320, patrol: [2110, 2270] },
        { type: 'fox', x: 2450, y: 420, patrol: [2410, 2590] },
        { type: 'crowx', x: 2750, y: 180, patrol: [2600, 2900] },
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
        { type: 'rat', x: 700, y: 560, patrol: [640, 860] },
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
    },
    {
      name: 'The Fox Den',
      width: 4400,
      groundStyle: 'concrete',
      sky: ['#1c1c2e', '#38384e'],
      groundColor: '#34343f',
      grassColor: '#4e4e62',
      spawn: { x: 80, y: 400 },
      killTarget: 11, // 10 syndicate guards + the General's tank
      platforms: [
        { x: 0, y: 620, w: 1150, h: 100 },      // ground with two pits
        { x: 1260, y: 620, w: 1150, h: 100 },
        { x: 2520, y: 620, w: 1880, h: 100 },   // long run into the boss arena
        { x: 420, y: 470, w: 200, h: 24 },
        { x: 760, y: 380, w: 190, h: 24 },
        { x: 1350, y: 460, w: 210, h: 24 },
        { x: 1700, y: 370, w: 180, h: 24 },
        { x: 2050, y: 470, w: 200, h: 24 },
        { x: 2620, y: 460, w: 210, h: 24 },
        { x: 2950, y: 370, w: 180, h: 24 },
        { x: 3280, y: 470, w: 200, h: 24 }
      ],
      enemies: [
        { type: 'rat', x: 700, y: 560, patrol: [640, 830] },
        { type: 'fox', x: 820, y: 320, patrol: [770, 940] },
        { type: 'crow', x: 1150, y: 200, patrol: [1000, 1350] },
        { type: 'fox', x: 1420, y: 400, patrol: [1360, 1560] },
        { type: 'rat', x: 1760, y: 320, patrol: [1710, 1880] },
        { type: 'fox', x: 2120, y: 410, patrol: [2060, 2240] },
        { type: 'ratx', x: 2680, y: 410, patrol: [2620, 2820] },
        { type: 'crowx', x: 2980, y: 180, patrol: [2830, 3180] },
        { type: 'fox', x: 3020, y: 310, patrol: [2960, 3130] },
        { type: 'foxx', x: 3350, y: 410, patrol: [3290, 3470] },
        { type: 'boss', x: 3950, y: 390, patrol: [3620, 4230] }
      ],
      pickups: [
        { type: 'heart', x: 780, y: 330 },
        { type: 'heart', x: 2960, y: 320 },
        { type: 'heart', x: 3560, y: 560 },      // breather before the arena
        { type: 'corn', x: 450, y: 430 }, { type: 'corn', x: 530, y: 430 },
        { type: 'corn', x: 1380, y: 420 }, { type: 'corn', x: 1460, y: 420 },
        { type: 'corn', x: 1730, y: 330 }, { type: 'corn', x: 1810, y: 330 },
        { type: 'corn', x: 2080, y: 430 }, { type: 'corn', x: 2160, y: 430 },
        { type: 'corn', x: 2650, y: 420 }, { type: 'corn', x: 2730, y: 420 },
        { type: 'corn', x: 3310, y: 430 }, { type: 'corn', x: 3390, y: 430 },
        { type: 'corn', x: 700, y: 580 }, { type: 'corn', x: 1900, y: 580 },
        { type: 'corn', x: 2900, y: 580 }
      ],
      endX: 4280
    },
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
        { type: 'rat', x: 690, y: 560, patrol: [630, 800] },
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
        { type: 'rat', x: 640, y: 560, patrol: [590, 760] },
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
        { type: 'rat', x: 700, y: 560, patrol: [640, 860] },
        { type: 'ratx', x: 850, y: 320, patrol: [790, 960] },
        { type: 'crowx', x: 1100, y: 180, patrol: [950, 1350] },
        { type: 'foxx', x: 1550, y: 400, patrol: [1480, 1700] },
        { type: 'crow', x: 1900, y: 170, patrol: [1750, 2150] },
        { type: 'ratx', x: 2250, y: 410, patrol: [2180, 2400] },
        { type: 'fox', x: 2500, y: 390, patrol: [2380, 2500] },
        { type: 'crowx', x: 2900, y: 160, patrol: [2750, 3150] },
        { type: 'foxx', x: 3200, y: 400, patrol: [3130, 3350] },
        { type: 'rat', x: 3550, y: 410, patrol: [3480, 3620] },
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
        { type: 'rat', x: 700, y: 560, patrol: [640, 860] },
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


  // World scale: all level geometry is authored at half size and scaled x2 at
  // load, so characters occupy Killer Bean proportions (~15% of screen height).
  const WORLD_SCALE = 2;
  const GROUND_TOP = 620 * WORLD_SCALE; // 1240 — top face of the ground band
  for (const lvl of LEVELS) {
    lvl.width *= WORLD_SCALE;
    lvl.endX *= WORLD_SCALE;
    lvl.spawn = { x: lvl.spawn.x * WORLD_SCALE, y: lvl.spawn.y * WORLD_SCALE };
    lvl.platforms = lvl.platforms.map((p) => ({ x: p.x * WORLD_SCALE, y: p.y * WORLD_SCALE, w: p.w * WORLD_SCALE, h: p.h * WORLD_SCALE }));
    lvl.enemies = lvl.enemies.map((e) => ({ ...e, x: e.x * WORLD_SCALE, y: e.y * WORLD_SCALE, patrol: e.patrol ? [e.patrol[0] * WORLD_SCALE + 26, e.patrol[1] * WORLD_SCALE - 26] : undefined }));
    lvl.pickups = lvl.pickups.map((p) => ({ ...p, x: p.x * WORLD_SCALE, y: p.y * WORLD_SCALE }));
    // compress floating-platform vertical spread toward the ground (~0.72):
    // jump apex is ~290px, so platforms must sit within reach of each other
    for (const p of lvl.platforms) {
      if (p.h < 120 && !p.decor) {
        p.y = GROUND_TOP - (GROUND_TOP - p.y) * 0.72;
      }
    }
  }

  // solid hay bale obstacles — jumpable cover, placed clear of patrol paths.
  // authored in world (post-scale) coords directly, sitting on the ground.
  const HAY_BALES = {
    0: [560, 3300, 6100],
    1: [1400, 4000, 7100],
    2: [700, 2300, 3900]
  };
  for (const [li, xs] of Object.entries(HAY_BALES)) {
    const lvl = LEVELS[li];
    xs.forEach((x, xi) => {
      // skip if the spot falls in a ground gap
      const onGround = lvl.platforms.some((p) => p.h >= 120 && x > p.x + 60 && x + 190 < p.x + p.w - 60);
      if (!onGround) return;
      // the very first bale in level 1 is half-height: a teaching hop that can't
      // wall a running player who hasn't learned jump timing yet
      const h = (+li === 0 && xi === 0) ? 70 : 140;
      lvl.platforms.push({ x, y: GROUND_TOP - h, w: 190, h, decor: 'hay' });
    });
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
  let kills = 0, runCorn = 0, elapsed = 0, combo = 0, comboT = 0;
  // endless Coop Defense: waves of syndicate attackers, score = waves survived
  const endless = { active: false, wave: 0, breakT: 0, pending: false, daily: null, rng: Math.random };
  // deterministic RNG for daily runs: same date = same waves for every player
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function todaySeed() {
    // UTC date: a player in Tokyo and a player in Toronto compete on the same seed
    const d = new Date();
    return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}-${String(d.getUTCDate()).padStart(2, '0')}`;
  }
  function seedDaysBack(n) {
    const d = new Date(Date.now() - n * 86400000);
    return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}-${String(d.getUTCDate()).padStart(2, '0')}`;
  }
  function seedToInt(s) {
    let h = 2166136261;
    for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  let hitStop = 0;
  let shakeT = 0, shakeMag = 0, shakeDur = 1;

  function shake(mag, dur) {
    if (save.settings && save.settings.shake === false) return;
    shakeMag = Math.max(shakeMag, mag);
    shakeT = dur;
    shakeDur = dur;
  }

  function makePlayer(spawn) {
    return {
      x: spawn.x, y: spawn.y, w: PLAYER_W, h: PLAYER_H,
      vx: 0, vy: 0, facing: 1, grounded: false,
      jumps: 0, coyote: 0, hp: 100, invincible: 0,
      fireCooldown: 0, dead: false, walkCycle: 0, muzzle: 0
    };
  }

  const LEVEL_SCALING = [
    { hpMul: 1.0, dmgMul: 1.0 },
    { hpMul: 1.2, dmgMul: 1.1 },
    { hpMul: 1.35, dmgMul: 1.2 },
    { hpMul: 1.45, dmgMul: 1.3 },
    { hpMul: 1.5, dmgMul: 1.3 },
    { hpMul: 1.55, dmgMul: 1.3 },
    { hpMul: 1.6, dmgMul: 1.3 },
    { hpMul: 1.6, dmgMul: 1.3 }
  ];

  function makeEnemy(def) {
    const scaling = LEVEL_SCALING[Math.min(levelIndex, LEVEL_SCALING.length - 1)] || LEVEL_SCALING[0];
    const base = {
      type: def.type, x: def.x, y: def.y, vx: 0, vy: 0,
      patrol: def.patrol, dir: 1, grounded: false, dead: false,
      flash: 0, telegraph: 0, fireCooldown: 1 + Math.random(), walkCycle: Math.random() * 6
    };
    if (def.type === 'rat') {
      return Object.assign(base, { w: 80, h: 60, hp: Math.ceil(2 * scaling.hpMul), speed: 140, chargeSpeed: 640, damage: Math.round(12 * scaling.dmgMul), recoil: 0, rstate: 'patrol', rtimer: 0 });
    }
    if (def.type === 'ratx') {
      // armored rat: double hp, immune to stomps, slower but relentless burst
      return Object.assign(base, { w: 84, h: 62, hp: Math.ceil(4 * scaling.hpMul), speed: 130, chargeSpeed: 500, damage: Math.round(14 * scaling.dmgMul), recoil: 0, rstate: 'patrol', rtimer: 0, armored: true });
    }
    if (def.type === 'crowx') {
      // kamikaze crow: 1 hp, fast steep dive, explodes on contact
      return Object.assign(base, {
        w: 84, h: 68, hp: 1, speed: 190, damage: Math.round(22 * scaling.dmgMul),
        homeY: def.y, state: 'patrol', diveVX: 0, diveVY: 0, bobT: Math.random() * 6, kamikaze: true
      });
    }
    if (def.type === 'foxx') {
      // shield fox: frontal shots clang off the riot shield — flank or stomp it
      return Object.assign(base, { w: 96, h: 112, hp: Math.ceil(4 * scaling.hpMul), speed: 80, damage: Math.round(10 * scaling.dmgMul), bulletDamage: Math.round(16 * scaling.dmgMul), recoil: 0, shielded: true });
    }
    if (def.type === 'crow') {
      return Object.assign(base, {
        w: 84, h: 68, hp: Math.ceil(2 * scaling.hpMul), speed: 170, damage: Math.round(14 * scaling.dmgMul),
        homeY: def.y, state: 'patrol', diveVX: 0, diveVY: 0, bobT: Math.random() * 6
      });
    }
    if (def.type === 'boss') {
      // boss hp is fixed, not scaled: weapon upgrades are the player's answer to it
      const mech = def.mech || 'tank';
      const bossHp = { tank: 45, harvester: 50, foxcommander: 65 }[mech] || 45;
      return Object.assign(base, {
        mech,
        w: 300, h: 230, hp: bossHp, maxHp: bossHp, speed: mech === 'harvester' ? 190 : mech === 'foxcommander' ? 150 : 160,
        damage: 15, bulletDamage: 18,
        recoil: 0, state: 'drive', stateT: 0, fireTimer: 2.2, awake: false, ramCooldown: 4
      });
    }
    return Object.assign(base, { w: 92, h: 112, hp: Math.ceil(4 * scaling.hpMul), speed: 90, damage: Math.round(10 * scaling.dmgMul), bulletDamage: Math.round(16 * scaling.dmgMul), recoil: 0 });
  }

  function loadLevel(index) {
    combo = 0; comboT = 0;
    endless.active = false;
    levelIndex = index;
    level = LEVELS[index];
    player = makePlayer(level.spawn);
    enemies = level.enemies.map(makeEnemy);
    bullets = [];
    enemyBullets = [];
    const banked = (save.cornCollected && save.cornCollected[levelIndex]) || [];
    pickups = level.pickups.map((p, i) => {
      const pk = Object.assign({ taken: false, bob: Math.random() * 6, idx: i, placed: true }, p);
      // corn collected on a previous run does not respawn — kills infinite farming
      if (pk.type === 'corn' && banked.includes(i)) pk.taken = true;
      return pk;
    });
    // lift any pickup that ended up inside solid geometry (e.g. hay bales)
    // so it floats just above the obstacle instead of being unreachable
    for (const pk of pickups) {
      for (const pl of level.platforms) {
        if (pl.h >= 120) continue;
        const insideX = pk.x + 22 > pl.x && pk.x + 22 < pl.x + pl.w;
        const insideY = pk.y + 22 > pl.y && pk.y + 22 < pl.y + pl.h + 30;
        if (insideX && insideY) pk.y = pl.y - 58;
      }
    }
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
    player.invincible = 1.6;
    player.vx = (player.x + player.w / 2 < fromX ? -1 : 1) * 520;
    player.vy = -640;
    shake(9, 0.28);
    audio.hurt();
    if (navigator.vibrate) navigator.vibrate(30);
    spawnParticles(player.x + player.w / 2, player.y + 20, '#ff2a4b', 10);
    if (player.hp <= 0) {
      player.hp = 0;
      player.dead = true;
      spawnParticles(player.x + player.w / 2, player.y + 20, '#ffffff', 24, 260);
      const tc = document.getElementById('touchControls');
      if (tc) tc.hidden = true;
      setTimeout(() => { if (mode === 'playing') showDeath(); }, 420);
    }
  }

  function updatePlayer(dt) {
    const weapon = WEAPONS[save.equipped] || WEAPONS.egg;
    const wasAirborne = !player.grounded;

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
        player.stretch = 1; // takeoff stretch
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
    // landing squash: touched ground while falling fast
    if (wasAirborne && player.grounded) {
      if (player.vyLand > 500) {
        player.squash = 1;
        spawnParticles(player.x + player.w / 2, player.y + player.h, '#d8c8a8', 4, 80);
      }
    }
    player.vyLand = player.vy;

    // world bounds
    player.x = Math.max(0, Math.min(level.width - player.w, player.x));
    if (player.y > 1600 && !player.dead) {
      // falling in a pit hurts and throws you back onto the last safe ground —
      // instant death for a beginner-level gap feels unfair
      damagePlayer(25, player.x);
      player.x = player.lastSafeX !== undefined ? player.lastSafeX : level.spawn.x;
      player.y = (player.lastSafeY !== undefined ? player.lastSafeY : level.spawn.y) - 10;
      player.vx = 0;
      player.vy = 0;
      // spawn protection: crows can't chain a dive onto a respawning player
      player.invincible = Math.max(player.invincible, 2.2);
    }
    // remember the last grounded position as the pit respawn point
    if (player.grounded && player.invincible <= 0) {
      player.lastSafeX = player.x;
      player.lastSafeY = player.y;
    }

    if (player.invincible > 0) player.invincible -= dt;

    // shooting — flat horizontal, KB style
    player.fireCooldown -= dt;
    // the gun visibly tracks the aim target even between shots
    {
      const aimNow = weapon.beam ? null : computeAim(weapon, player.y + 40);
      const target = aimNow ? Math.atan2(aimNow.vy, Math.abs(aimNow.vx)) : 0;
      // snap fast toward a target, relax back to level slowly
      const rate = aimNow ? 14 : 6;
      player.aimAngle = (player.aimAngle || 0) + (target - (player.aimAngle || 0)) * Math.min(1, rate * dt);
    }
    if (input.shootEdgeT > 0) input.shootEdgeT -= dt;
    player.beamOn = false;
    if (weapon.beam && input.shoot && !player.dead) {
      // continuous beam: damage ticks every frame while the trigger is held.
      // no projectiles — everything in the line cooks
      player.beamOn = true;
      const dir = player.facing;
      const bx0 = player.x + player.w / 2, by0 = player.y + 42;
      const LEN = 560;
      for (const e of enemies) {
        if (e.dead) continue;
        const ecx = e.x + e.w / 2, ecy = e.y + e.h * 0.5;
        const fwd = (ecx - bx0) * dir;
        if (fwd < -20 || fwd > LEN) continue;
        if (Math.abs(ecy - by0) > e.h * 0.5 + 55) continue;
        // riot shield still clanks — the beam splashes off the front plate
        if (e.shielded && dir === -e.dir) {
          e.beamFxT = (e.beamFxT || 0) - dt;
          if (e.beamFxT <= 0) { spawnParticles(ecx - dir * 30, ecy, '#a8c8e8', 3, 120); e.beamFxT = 0.3; }
          continue;
        }
        e.hp -= weapon.dps * dt;
        e.flash = Math.max(e.flash || 0, 0.05);
        e.beamFxT = (e.beamFxT || 0) - dt;
        if (e.beamFxT <= 0) { spawnParticles(ecx, ecy, '#ffab3d', 2, 90); e.beamFxT = 0.18; }
        if (e.hp <= 0) hitEnemy(e, { damage: 0, x: ecx, y: ecy });
      }
      player.muzzle = 0.07;
    }
    if (!weapon.beam && (input.shoot || input.shootEdgeT > 0) && player.fireCooldown <= 0 && !player.dead) {
      input.shootEdgeT = 0;
      player.fireCooldown = 1 / weapon.rate;
      const bx = player.facing > 0 ? player.x + player.w - 8 : player.x + 8 - 44;
      const by = player.y + 40;
      // aim assist: true directional intercept, shared with the gun-pointing
      // visual so the weapon in the chicken's wing tracks the same target
      let assistVx = weapon.speed * player.facing, assistVy = 0;
      {
        const aim = computeAim(weapon, by);
        if (aim) { assistVx = aim.vx; assistVy = aim.vy; }
      }
      for (let s = 0; s < weapon.spread; s++) {
        bullets.push({
          x: bx, y: by + (s - (weapon.spread - 1) / 2) * 24,
          w: 32, h: 24, vx: assistVx, vy: assistVy, damage: weapon.damage,
          weapon: save.equipped, spin: 0, noCollideT: 0.09,
          pierce: Boolean(weapon.pierce), blast: weapon.blast || 0, boomerang: Boolean(weapon.boomerang),
          size: weapon.size || 1, tint: weapon.tint || null, hitSet: null
        });
      }
      // ejected casing flipping backward — pure arcade texture
      particles.push({
        x: bx, y: by + 6, vx: -player.facing * (120 + Math.random() * 80), vy: -260 - Math.random() * 80,
        life: 0.7, age: 0, color: '#d8a832', size: 7, grav: 1400
      });
      audio.shoot();
      player.muzzle = 0.07;
    }
    if (player.muzzle > 0) player.muzzle -= dt;
  }

  // shared aim-target solve: nearest valid enemy in the forward cone, with
  // intercept lead. returns the shot velocity vector, or null for flat fire
  function computeAim(weapon, muzzleY) {
    let bestD = 1e9, bestVx = 0, bestVy = 0, found = false;
    const by = muzzleY;
    for (const e of enemies) {
      if (e.dead) continue;
      const edx = (e.x + e.w / 2) - (player.x + player.w / 2);
      const edy = (e.y + e.h * 0.55) - (by + 12);
      const forward = Math.sign(edx) === player.facing;
      if (!forward && Math.abs(edx) > 60) continue;
      if (Math.abs(edx) > 620) continue;
      if (edy < -460 || edy > 620) continue;
      const evx = e.state === 'dive' ? e.diveVX : (e.vx || 0);
      const evy = e.state === 'dive' ? e.diveVY : (e.vy || 0);
      const dist = Math.max(1, Math.hypot(edx, edy));
      const T = Math.max(0.05, dist / weapon.speed);
      let tx = edx + evx * T * 0.85, ty = edy + evy * T * 0.85;
      if (Math.abs(ty) < 70) ty = 0;
      const len = Math.max(1, Math.hypot(tx, ty));
      let vx = (tx / len) * weapon.speed, vy = (ty / len) * weapon.speed;
      const minFx = weapon.speed * 0.18;
      if (vx * player.facing < minFx) {
        vx = minFx * player.facing;
        vy = Math.sign(ty || 1) * Math.sqrt(Math.max(0, weapon.speed * weapon.speed - vx * vx));
      }
      if (dist < bestD) {
        bestD = dist; bestVx = vx; bestVy = vy; found = true;
      }
    }
    return found ? { vx: bestVx, vy: bestVy } : null;
  }

  // ---------- enemy update ----------
  function enemyOnSameBand(e) {
    // 230px: a hopping player is still inside the rats' world — otherwise
    // hopspam makes you invisible to ground enemies, which neither fights
    // nor teaches anything
    return Math.abs((e.y + e.h) - (player.y + player.h)) < 230;
  }

  function updateEnemy(e, dt) {
    if (e.dead) {
      // corpses obey gravity — nothing floats in mid-air after dying
      if (!e.corpseRest) {
        e.vy = Math.min((e.vy || 0) + GRAVITY * dt, 1000);
        e.vx = 0;
        moveWithCollisions(e, dt);
        if (e.grounded) e.corpseRest = true;
      }
      return;
    }
    e.flash = Math.max(0, e.flash - dt);
    e.walkCycle += dt * 8;

    const playerCX = player.x + player.w / 2;
    const eCX = e.x + e.w / 2;
    const dx = playerCX - eCX;

    if (e.type === 'boss') {
      // activation: sleeps until the player steps into the arena approach
      if (!e.awake && Math.abs(dx) < 1000 && !player.dead) {
        e.awake = true;
        audio.blip(140, 0.5, 'sawtooth', 0.12, -60);
        shake(8, 0.4);
      }
      if (e.awake && !player.dead) {
        const frac = e.hp / e.maxHp;
        const phase = frac <= 0.33 ? 3 : frac <= 0.66 ? 2 : 1;
        e.stateT -= dt;
        e.ramCooldown -= dt;
        e.animT = (e.animT || 0) + dt;
        if (e.fireVis > 0) e.fireVis -= dt;
        // battle damage smokes: phase 2 occasionally, phase 3 constantly
        e.smokeT = (e.smokeT || 0) - dt;
        if (!e.dead && phase >= 2 && e.smokeT <= 0) {
          spawnParticles(eCX + (Math.random() - 0.5) * 120, e.y + 40, '#555566', 2, 60);
          e.smokeT = phase === 3 ? 0.28 : 0.8;
        }

        if (e.state === 'drive') {
          // trundle toward the player, staying inside the arena bounds
          const want = Math.sign(dx) * e.speed * (phase === 3 ? 1.5 : 1);
          e.vx = want;
          if (e.x < e.patrol[0]) e.vx = Math.abs(e.vx);
          if (e.x + e.w > e.patrol[1]) e.vx = -Math.abs(e.vx);
          if (Math.abs(dx) > 90) e.dir = dx > 0 ? 1 : -1;
          e.fireTimer -= dt;
          if (e.fireTimer <= 0) {
            e.state = 'telegraph';
            e.stateT = 0.7;
            e.vx = 0;
          } else if ((phase === 3 || (e.mech === 'harvester' && phase === 2)) && e.ramCooldown <= 0 && Math.abs(dx) > 200) {
            e.state = 'ramwindup';
            e.stateT = 0.55;
            e.vx = 0;
          }
        } else if (e.state === 'telegraph') {
          e.vx = Math.sign(dx) * e.speed * 0.45;
          if (e.x < e.patrol[0]) e.vx = Math.abs(e.vx);
          if (e.x + e.w > e.patrol[1]) e.vx = -Math.abs(e.vx);
          if (e.stateT <= 0) {
            // cannon volley — ballistic-solved at the player's position with
            // slight lead. count scales with phase, later shells scatter wide
            const dir = dx > 0 ? 1 : -1;
            const shells = phase === 3 ? 3 : phase === 2 ? 2 : 1;
            const sx = eCX + dir * 130 - 20, sy = e.y + 70;
            const px = player.x + player.w / 2, py = player.y + player.h * 0.6;
            for (let i = 0; i < shells; i++) {
              const scatter = i === 0 ? 0 : (i % 2 === 1 ? 1 : -1) * (60 + i * 70);
              const tx = px + player.vx * 0.45 + scatter;
              const T = Math.max(0.7, Math.min(1.5, Math.abs(tx - sx) / 480));
              enemyBullets.push({
                x: sx, y: sy, w: 40, h: 28,
                vx: (tx - sx) / T, vy: (py - sy - 0.5 * 900 * T * T) / T, grav: 900,
                damage: e.bulletDamage, glow: Math.random() * 4, shell: true
              });
            }
            e.fireVis = 0.4;
            audio.blip(120, 0.3, 'sawtooth', 0.14, -100);
            shake(6, 0.2);
            spawnParticles(eCX + dir * 140, e.y + 80, '#ffb35a', 10, 200);
            e.state = 'drive';
            e.fireTimer = (phase === 3 ? 1.6 : 2.4) + Math.random() * 0.6;
          }
        } else if (e.state === 'ramwindup') {
          e.vx = 0;
          e.dir = dx > 0 ? 1 : -1;
          if (e.stateT <= 0) {
            if (e.mech === 'foxcommander') {
              // missile barrage instead of a charge: arcing shells force the
              // player to keep moving or eat the rain
              const bdir = dx > 0 ? 1 : -1;
              const px = player.x + player.w / 2, py = player.y + player.h * 0.5;
              for (let i = 0; i < 5; i++) {
                // missiles rain in a spread around the player's position — the
                // answer is to move, not to stand inside the pattern
                const sx = eCX - 20, sy = e.y - 30;
                const tx = px + (i - 2) * 130 + player.vx * 0.4;
                const T = 0.9 + (i % 2) * 0.25;
                enemyBullets.push({
                  x: sx, y: sy, w: 34, h: 24,
                  vx: (tx - sx) / T, vy: (py - sy - 0.5 * 900 * T * T) / T, grav: 900,
                  damage: e.bulletDamage, glow: Math.random() * 4, shell: true
                });
              }
              e.fireVis = 0.5;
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
        } else if (e.state === 'ram') {
          // fast dash across the arena — jump it or eat 20 damage
          e.vx = e.dir * 700;
          if (e.x < e.patrol[0] || e.x + e.w > e.patrol[1] || e.stateT <= 0) {
            e.state = 'drive';
            e.ramCooldown = 5 + Math.random() * 2;
            e.vx = 0;
          }
        }
      } else {
        e.vx = 0;
      }
    } else if (e.type === 'crow' || e.type === 'crowx') {
      e.bobT += dt;
      if (e.state === 'patrol') {
        if (endless.active && !player.dead) e.dir = dx > 0 ? 1 : -1;
        e.vx = e.dir * e.speed;
        if (!endless.active) {
          if (e.x < e.patrol[0]) e.dir = 1;
          if (e.x + e.w > e.patrol[1]) e.dir = -1;
        }
        e.y = e.homeY + Math.sin(e.bobT * 2.2) * 10;
        // spot the player: telegraph first, then dive — and never start a dive
        // on a player who is airborne (mid-pit jumps are punishing enough)
        const crowSpots = endless.active
          ? (!player.dead && Math.abs(dx) < 1500 && player.y > e.y + 60)
          : (!player.dead && Math.abs(dx) < 680 && player.y > e.y + 120 && player.grounded);
        if (crowSpots) {
          e.state = 'squawk';
          e.stateT = e.kamikaze ? 0.35 : 0.6;
          audio.blip(950, 0.12, 'square', 0.07, 250);
        }
      } else if (e.state === 'squawk') {
        // hover in place, flashing a warning glint, then commit to the dive
        e.stateT -= dt;
        e.vx = 0;
        if (e.stateT <= 0) {
          e.state = 'dive';
          const dist = Math.max(60, Math.abs(dx));
          const diveSpeed = e.kamikaze ? 620 : 460;
          e.diveVX = (dx / dist) * diveSpeed;
          e.diveVY = e.kamikaze ? 720 : 600;
          audio.blip(700, 0.15, 'square', 0.05, 300);
        }
      } else if (e.state === 'dive') {
        e.vx = e.diveVX;
        e.y += e.diveVY * dt;
        // bottom out into a low horizontal strafing run at player height — this
        // is the fair attack window: flat shots connect, diving shots track
        const strafeY = player.y + player.h - e.h - 40;
        if (e.y >= strafeY || e.y > 1120) {
          e.y = Math.min(e.y, 1120);
          e.state = 'strafe';
          e.stateT = e.kamikaze ? 2.2 : 1.3;
          e.vx = Math.sign(e.diveVX || dx || 1) * (e.kamikaze ? 420 : 340);
        }
      } else if (e.state === 'strafe') {
        // level flight across the player — long enough to be shot down,
        // dangerous enough that ignoring it costs you
        e.stateT -= dt;
        e.y += Math.sin(e.bobT * 6) * 40 * dt; // slight weave, stays in the band
        if (e.stateT <= 0) e.state = 'return';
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
      // never let walkers leave the world — charging off the level edge used to
      // drop enemies out of the ground and stall endless waves
      if (e.type !== 'crow' && e.type !== 'crowx' && level) {
        if (e.x < 0) { e.x = 0; if (e.vx < 0) e.vx = 0; if (e.dir < 0) e.dir = 1; }
        if (e.x + e.w > level.width) { e.x = level.width - e.w; if (e.vx > 0) e.vx = 0; if (e.dir > 0) e.dir = -1; }
      }
      if (!player.dead && overlaps(player, e)) {
        const playerFeet = player.y + player.h;
        const stomping = player.vy > 240 && playerFeet - e.y < e.h * 0.55;
        if (e.kamikaze && !stomping) {
          // dynamite strapped crow detonates on contact — heavy damage, dies in the blast
          damagePlayer(e.damage, e.x + e.w / 2);
          shake(10, 0.3);
          spawnParticles(e.x + e.w / 2, e.y + e.h / 2, '#ff9a3d', 18, 260);
          spawnParticles(e.x + e.w / 2, e.y + e.h / 2, '#ff4a2a', 10, 180);
          audio.blip(150, 0.3, 'sawtooth', 0.14, -120);
          hitEnemy(e, { damage: 999, x: e.x, y: e.y });
        } else if (stomping) {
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
    } else if (e.type === 'rat' || e.type === 'ratx') {
      // burst-charge cycle: wind-up telegraph -> fast burst (outruns the player)
      // -> tired recovery window. Dangerous in bursts, escapable overall.
      const playerNear = Math.abs(dx) < 600 && (enemyOnSameBand(e) || endless.active) && !player.dead;
      if (!playerNear) {
        e.rstate = 'patrol';
        // in endless defense the syndicate converges on the coop: walk toward
        // the player across the whole map instead of pacing the spawn zone
        if (endless.active && !player.dead) e.dir = dx > 0 ? 1 : -1;
        e.vx = e.dir * e.speed;
        if (!endless.active) {
          if (e.x < e.patrol[0]) { e.dir = 1; }
          if (e.x + e.w > e.patrol[1]) { e.dir = -1; }
        }
      } else if (e.rstate === 'patrol') {
        e.rstate = 'windup';
        e.rtimer = 0.45;
        e.vx = 0;
      } else if (e.rstate === 'windup') {
        e.rtimer -= dt;
        e.vx = 0;
        if (Math.abs(dx) > 70) e.dir = dx > 0 ? 1 : -1;
        if (e.rtimer <= 0) { e.rstate = 'charge'; e.rtimer = 1.1; }
      } else if (e.rstate === 'charge') {
        e.rtimer -= dt;
        if (Math.abs(dx) > 70) e.dir = dx > 0 ? 1 : -1;
        e.vx = e.dir * e.chargeSpeed;
        // hop over hay bales / low walls blocking the charge
        e.blockedT = Math.abs(e.vx) > 50 && Math.abs(e.x - (e.lastX || e.x)) < 0.5 ? (e.blockedT || 0) + dt : 0;
        if (e.blockedT > 0.25 && e.grounded) {
          e.vy = -1150;
          e.blockedT = 0;
        }
        if (e.rtimer <= 0) { e.rstate = 'tired'; e.rtimer = 1.2; }
      } else {
        // tired: slow stagger — this is the player's escape/punish window
        e.rtimer -= dt;
        if (Math.abs(dx) > 70) e.dir = dx > 0 ? 1 : -1;
        e.vx = e.dir * e.speed * 0.5;
        if (e.rtimer <= 0) { e.rstate = 'windup'; e.rtimer = 0.45; }
      }
    } else if (e.type === 'fox' || e.type === 'foxx') {
      // fox soldier: slow patrol, stops to shoot
      const inRange = Math.abs(dx) < 900 && enemyOnSameBand(e) && !player.dead;
      if (inRange) {
        e.vx = 0;
        if (Math.abs(dx) > 70) e.dir = dx > 0 ? 1 : -1;
        e.fireCooldown -= dt;
        if (e.fireCooldown <= 0 && e.telegraph <= 0) {
          e.telegraph = 0.45;
          e.fireCooldown = 2.1 + Math.random() * 0.5;
        }
      } else {
        if (endless.active && !player.dead) e.dir = dx > 0 ? 1 : -1;
        e.vx = e.dir * e.speed;
        if (!endless.active) {
          if (e.x < e.patrol[0]) e.dir = 1;
          if (e.x + e.w > e.patrol[1]) e.dir = -1;
        }
      }
      if (e.telegraph > 0) {
        e.telegraph -= dt;
        if (e.telegraph <= 0) {
          // fire slow readable orb horizontally toward the player's side
          const dir = dx > 0 ? 1 : -1;
          enemyBullets.push({
            x: eCX + dir * 40 - 16, y: e.y + 36, w: 32, h: 32,
            vx: dir * 520, vy: 0, damage: e.bulletDamage, glow: 0
          });
          audio.blip(240, 0.12, 'square', 0.05, -80);
        }
      }
    }

    // endless defense: the syndicate jumps at players camping on platforms —
    // nowhere is safe once the wave has your scent
    if (endless.active && !player.dead && e.grounded && !e.dead
        && (e.type === 'rat' || e.type === 'ratx' || e.type === 'fox' || e.type === 'foxx')
        && player.y + player.h < e.y - 70 && Math.abs(dx) < 240) {
      e.vy = -1180;
    }
    // walkers hop clutter whenever they are actually blocked — charge logic has
    // its own copy, this covers homing/patrol movement for rats and foxes
    if ((e.type === 'rat' || e.type === 'ratx' || e.type === 'fox' || e.type === 'foxx') && e.rstate !== 'charge') {
      e.blockedT = Math.abs(e.vx) > 50 && Math.abs(e.x - (e.lastX || e.x)) < 0.5 ? (e.blockedT || 0) + dt : 0;
      if (e.blockedT > 0.3 && e.grounded) {
        e.vy = -1150;
        e.blockedT = 0;
      }
    }
    e.vy += GRAVITY * dt;
    e.vy = Math.min(e.vy, 1100);
    e.lastX = e.x;
    moveWithCollisions(e, dt);
    if (e.y > 1600) { e.dead = true; kills++; }

    // contact: stomp if the player is falling onto the enemy's top half,
    // otherwise the player takes the hit
    if (!player.dead && overlaps(player, e)) {
      const playerFeet = player.y + player.h;
      const stomping = e.type !== 'boss' && player.vy > 240 && playerFeet - e.y < e.h * 0.55;
      if (stomping && e.armored) {
        // clang! armor shrugs off stomps — bounce away without damage
        player.vy = -880;
        player.jumps = 1;
        audio.blip(1200, 0.08, 'square', 0.08, 0);
        spawnParticles(eCX, e.y, '#c8c8d4', 6, 130);
      } else if (stomping) {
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
      e.telegraph = 0;
      kills++;
      if (level && !endless.active && kills === level.killTarget) {
        // the exact moment the coop unlocks should feel like progress
        const toast = document.getElementById('coopToast');
        if (toast) {
          toast.classList.remove('show');
          void toast.offsetWidth; // restart the animation
          toast.classList.add('show');
        }
        audio.pickup();
      }
      // combo chain: kills within 4s of each other build a multiplier
      combo = comboT > 0 ? combo + 1 : 1;
      comboT = 4;
      hitStop = 0.05; // freeze-frame sells the impact
      shake(7, 0.22);
      audio.enemyDie();
      if (navigator.vibrate) navigator.vibrate(12);
      if (combo >= 3) {
        // hot streaks literally rain corn
        pickups.push({ type: 'corn', x: e.x + e.w / 2 + 30, y: e.y - 10, taken: false, bob: 0 });
      }
      spawnParticles(e.x + e.w / 2, e.y + e.h / 2, e.type === 'rat' ? '#9a8a7a' : '#ff8c3a', 16, 220);
      if (e.type === 'boss') {
        // the tank goes up in a proper explosion and bursts into corn
        hitStop = 0.12;
        shake(18, 0.7);
        spawnParticles(e.x + e.w / 2, e.y + e.h / 2, '#ffbf00', 24, 320);
        spawnParticles(e.x + e.w / 2, e.y + e.h / 2, '#ff6b00', 18, 240);
        spawnParticles(e.x + e.w / 2, e.y + 40, '#888888', 14, 160);
        for (let i = 0; i < 6; i++) {
          pickups.push({ type: 'corn', x: e.x + 40 + i * 44, y: e.y - 20, taken: false, bob: 0 });
        }
      } else if (Math.random() < 0.45) {
        pickups.push({ type: 'corn', x: e.x + e.w / 2 - 10, y: e.y, taken: false, bob: 0 });
      }
      updateHud();
    }
  }

  // ---------- projectiles & pickups ----------
  function updateProjectiles(dt) {
    for (const b of bullets) {
      // boomerangs flip once mid-flight and fly home, able to hit everything
      // a second time on the return leg
      if (b.boomerang) {
        b.ageT = (b.ageT || 0) + dt;
        if (!b.flipped && b.ageT > 0.5) {
          b.flipped = true;
          b.vx = -b.vx * 0.92;
          if (b.hitSet) b.hitSet.clear();
        }
      }
      b.x += b.vx * dt;
      if (b.vy) b.y += b.vy * dt;
      b.spin += dt * 12;
      // spawn-immunity: bullets materialize at the muzzle, which can overlap
      // the thin platform the player is standing on — without a grace window
      // shots fired from platforms die in their own floor
      if (b.noCollideT > 0) b.noCollideT -= dt;
      let hitSomething = false;
      if (!(b.noCollideT > 0)) {
        for (const p of level.platforms) {
          if (overlaps(b, p)) { hitSomething = true; break; }
        }
      }
      // golden eggs explode on any impact; blast handled below
      if (!hitSomething) {
        for (const e of enemies) {
          if (e.dead || !overlaps(b, e)) continue;
          // riot shield: shots hitting the fox's front clang off uselessly
          if (e.shielded && Math.sign(b.vx) === -e.dir) {
            spawnParticles(b.x, b.y, '#a8c8e8', 7, 150);
            audio.blip(1300, 0.06, 'square', 0.06, 0);
            hitSomething = true;
            break;
          }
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
          shake(13, 0.35);
          particles.push({ x: b.x + 8, y: b.y + 6, vx: 0, vy: 0, life: 0.45, age: 0, img: 'prop3', size: 190, color: '#ffbf00' });
          spawnParticles(b.x + 8, b.y + 6, '#ffbf00', 16, 260);
          spawnParticles(b.x + 8, b.y + 6, '#ff6b00', 10, 180);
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
      if (b.grav) {
        b.vy += b.grav * dt;
        b.y += b.vy * dt;
      }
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
        if (endless.active) p.takenAt = elapsed;
        audio.pickup();
        if (p.type === 'heart') {
          player.hp = Math.min(100, player.hp + 30);
          spawnParticles(p.x + 11, p.y + 11, '#ff2a4b', 10, 120);
        } else {
          runCorn += 1;
          save.corn += 1; // banked instantly — death never steals what you picked up
          if (p.placed && p.idx !== undefined) {
            if (!save.cornCollected) save.cornCollected = {};
            if (!save.cornCollected[levelIndex]) save.cornCollected[levelIndex] = [];
            if (!save.cornCollected[levelIndex].includes(p.idx)) save.cornCollected[levelIndex].push(p.idx);
          }
          persistSave();
          spawnParticles(p.x + 11, p.y + 11, '#ffd91a', 8, 110);
        }
        updateHud();
      }
    }
  }

  function updateParticles(dt) {
    for (const p of particles) {
      p.age += dt;
      if (p.grav) p.vy += p.grav * dt;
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
    // bias upward: ground-level play used to pin camY at max, leaving the
    // bottom ~28% of the screen as empty dirt. 640 shows enough pit depth
    // to read falls while keeping the playfield dominant.
    const airLead = (!player.grounded && player.vy < -80) ? 96 : 0;
    const targetY = Math.max(0, Math.min(640, player.y - airLead - LOGICAL_H * 0.52));
    camY += (targetY - camY) * Math.min(1, dt * 5);
  }

  // ---------- rendering ----------
  function drawBackground() {
    if (endless.active && endless.biomes && endless.biomes.length) {
      // endless biomes: each band of the infinite walk gets its own backdrop.
      // parallax-mapped clipping keeps the world continuous — crossing a band
      // boundary reads as walking into a new region
      for (let i = 0; i < endless.biomes.length; i++) {
        const seg = endless.biomes[i];
        const x1 = i + 1 < endless.biomes.length ? endless.biomes[i + 1].x0 : Infinity;
        const sx0 = (seg.x0 - camX) * 0.25;
        const sx1 = x1 === Infinity ? viewW + 200 : (x1 - camX) * 0.25;
        if (sx1 < -50 || sx0 > viewW + 50) continue;
        const strip = BGSTRIPS[seg.bg];
        if (!strip) continue;
        const scaleBg = LOGICAL_H / strip.height;
        const bw = strip.width * scaleBg;
        // crossfade at band seams: each strip overdraws FADE px into the next
        // band, and the strip on top ramps its alpha in across that zone — the
        // boundary reads as a landscape dissolving into the next region
        const FADE = 46;
        const left = Math.max(-10, sx0);
        const right = Math.min(viewW + 20, sx1 + FADE) + 2;
        const width = right - left;
        if (width <= 0) continue;
        const off = -((camX * 0.25) % bw);
        const seamVisible = i > 0 && sx0 > -10;
        const slices = seamVisible ? 22 : 1;
        for (let s = 0; s < slices; s++) {
          const slx = left + (width * s) / slices;
          const slw = width / slices + 1.5;
          let alpha = 1;
          if (seamVisible) {
            const mid = slx - sx0 + slw / 2;
            if (mid < FADE) alpha = Math.max(0.04, mid / FADE);
          }
          ctx.save();
          ctx.globalAlpha = alpha;
          ctx.beginPath();
          ctx.rect(slx, 0, slw, LOGICAL_H);
          ctx.clip();
          for (let x = off - bw; x < viewW + bw; x += bw) {
            ctx.drawImage(strip, x, -camY * 0.25, bw, LOGICAL_H + camY * 0.25 + 200);
          }
          ctx.restore();
        }
      }
      return;
    }
    const strip = BGSTRIPS[levelIndex];
    if (strip) {
      // the strip is two mirrored tiles pre-crossfaded at load — tile it as a
      // plain repeating image, seams already blended away
      const scaleBg = LOGICAL_H / strip.height;
      const bw = strip.width * scaleBg;
      const off = -((camX * 0.25) % bw);
      for (let x = off - bw; x < viewW + bw; x += bw) {
        ctx.drawImage(strip, x, -camY * 0.25, bw, LOGICAL_H + camY * 0.25 + 200);
      }
      return;
    }
    const grad = ctx.createLinearGradient(0, 0, 0, LOGICAL_H);
    grad.addColorStop(0, level.sky[0]);
    grad.addColorStop(1, level.sky[1]);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, viewW + 2, LOGICAL_H);
  }

  // scattered env props along the ground, deterministic per position
  function drawDecorations() {
    const groundY = 1240; // top face of the ground band (post-scale)
    const kinds = levelIndex === 1
      ? ['env3', 'env4', 'env5', 'env4', 'env3', 'env5']
      : ['env7', 'env8', 'env7', 'env8', 'env7', 'env8'];
    const spacing = 640;
    for (let wx = Math.floor((camX - 100) / spacing) * spacing; wx < camX + viewW + 200; wx += spacing) {
      let kk = kinds;
      if (endless.active && endless.biomes) {
        // decoration flavor follows the biome band underfoot
        let bg = 0;
        for (const seg of endless.biomes) { if (wx >= seg.x0) bg = seg.bg; else break; }
        kk = bg % 2 === 1
          ? ['env3', 'env4', 'env5', 'env4', 'env3', 'env5']
          : ['env7', 'env8', 'env7', 'env8', 'env7', 'env8'];
      }
      if (wx < 60) continue; // keep spawn area clean
      const idx = Math.abs(Math.floor(wx / spacing)) % kk.length;
      const img = SPRITES[kk[idx]];
      if (!img) continue;
      const jitter = ((wx * 7919) % 160) - 80;
      // skip decorations that fall inside a ground gap (levels with segmented ground)
      const onGround = level.platforms.some((p) => p.h >= 120 && wx + jitter > p.x + 40 && wx + jitter < p.x + p.w - 40);
      if (!onGround) continue;
      const h = kk[idx].startsWith('env3') || kk[idx] === 'env5' ? 190 : kk[idx] === 'env4' ? 170 : 110;
      drawSprite(img, wx + jitter - camX, groundY - camY + 6, h, (wx % 2 === 0));
    }
  }

  function drawPlatforms() {
    const grassImg = SPRITES['grass-strip'];
    const platImg = SPRITES.env2;
    const hayImg = SPRITES.env9;
    // dark pit base: anything not covered by a ground segment reads as a hole
    const groundScreenY = 1240 - camY;
    if (groundScreenY < LOGICAL_H + 100) {
      const pitGrad = ctx.createLinearGradient(0, groundScreenY, 0, groundScreenY + 260);
      pitGrad.addColorStop(0, '#1c1108');
      pitGrad.addColorStop(0.25, '#31200f');
      pitGrad.addColorStop(1, '#4a3120');
      ctx.fillStyle = pitGrad;
      ctx.fillRect(0, groundScreenY, viewW + 2, LOGICAL_H - groundScreenY + 200);
    }
    for (const p of level.platforms) {
      const sx = p.x - camX;
      if (sx + p.w < -80 || sx > viewW + 80) continue;
      const py = p.y - camY;
      if (p.decor === 'hay') {
        // solid hay bale — drawn slightly oversized so it reads as cover
        if (hayImg) {
          const hw = p.h * 1.15 * (hayImg.width / hayImg.height);
          ctx.drawImage(hayImg, sx + p.w / 2 - hw / 2, py - p.h * 0.15, hw, p.h * 1.15);
        } else {
          ctx.fillStyle = '#d8a832';
          ctx.fillRect(sx, py, p.w, p.h);
        }
        continue;
      }
      const isGround = p.h >= 120;
      if (isGround) {
        // continuous dirt body
        ctx.fillStyle = level.groundStyle === 'concrete' ? '#33333e' : '#5a3d22';
        ctx.fillRect(sx, py, p.w, p.h + 400);
        // subtle texture flecks, deterministic per position
        ctx.fillStyle = 'rgba(0,0,0,0.18)';
        for (let wx = Math.floor(p.x / 110) * 110; wx < p.x + p.w; wx += 110) {
          const dx = wx - camX + ((wx * 7) % 43);
          const dy = py + 90 + ((wx * 13) % 120);
          if (dx > sx - 10 && dx < sx + p.w) ctx.fillRect(dx, dy, 10, 6);
        }
        if (level.groundStyle === 'concrete') {
          // industrial floor: concrete cap + hazard stripe along the lip
          ctx.fillStyle = '#484855';
          ctx.fillRect(sx, py - 8, p.w, 34);
          ctx.fillStyle = '#5c5c6e';
          ctx.fillRect(sx, py - 8, p.w, 8);
          ctx.fillStyle = 'rgba(255, 197, 66, 0.85)';
          for (let hx = sx; hx < sx + p.w; hx += 88) {
            ctx.save();
            ctx.beginPath();
            ctx.moveTo(hx, py - 8);
            ctx.lineTo(hx + 26, py - 8);
            ctx.lineTo(hx + 12, py + 8);
            ctx.lineTo(hx - 14, py + 8);
            ctx.closePath();
            ctx.fill();
            ctx.restore();
          }
        } else if (grassImg) {
          // continuous grass strip overlapping tiles so no seams appear
          const tileH = 118;
          const tileW = tileH * (grassImg.width / grassImg.height);
          const step = tileW * 0.86;
          const startX = sx - ((p.x % step) + step) % step;
          for (let x = startX; x < sx + p.w; x += step) {
            ctx.drawImage(grassImg, x, py - tileH * 0.62, tileW, tileH);
          }
        } else {
          ctx.fillStyle = level.grassColor;
          ctx.fillRect(sx, py, p.w, 28);
        }
      } else {
        if (platImg) {
          // integer number of full plank segments — never sliced mid-plank
          const segW = p.h * (platImg.width / platImg.height) * 2.2;
          const n = Math.max(1, Math.round(p.w / segW));
          const fitW = p.w / n;
          const drawH = p.h * 2.4;
          for (let i = 0; i < n; i++) {
            ctx.drawImage(platImg, sx + i * fitW, py - drawH * 0.28, fitW + 0.5, drawH);
          }
        } else {
          ctx.fillStyle = '#a8763e';
          ctx.fillRect(sx, py, p.w, p.h);
        }
      }
    }
  }

  function drawChicken() {
    if (player.invincible > 0 && player.invincible < 0.8 && Math.floor(player.invincible * 12) % 2 === 0) return; // blink (post-hurt)
    // squash & stretch impulses decay fast — they only read for a few frames
    player.stretch = Math.max(0, (player.stretch || 0) - 0.055);
    player.squash = Math.max(0, (player.squash || 0) - 0.075);
    const cx = player.x - camX + player.w / 2;
    const bottomY = player.y - camY + player.h;
    const H = player.h * 1.18 * (1 + (player.stretch || 0) * 0.16 - (player.squash || 0) * 0.18);
    const ck = (n, fallback) => SPRITES[n] ? n : fallback;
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
    else frame = ck('ck-idle', 'chicken-r0c0');
    drawSprite(SPRITES[frame], cx, bottomY, H, player.facing < 0);
    // the weapon rides at wing height — sprite slots in when art lands
    if (!player.dead) {
      const wpn = SPRITES['wpn-' + save.equipped];
      if (wpn) {
        // the gun points where the auto-aim is solving — rotated around the
        // grip so angled shots read as intent, not magic
        const wx = cx + player.facing * H * 0.27;
        const wy = bottomY - H * 0.36;
        const wsize = H * 0.58;
        const ang = (player.aimAngle || 0) * player.facing;
        ctx.save();
        ctx.translate(wx, wy);
        ctx.rotate(ang * 0.75); // damped: full rotation reads as flailing
        if (player.facing < 0) ctx.scale(-1, 1);
        const ar = wpn.width / wpn.height;
        ctx.drawImage(wpn, -wsize * ar / 2, -wsize / 2, wsize * ar, wsize);
        ctx.restore();
      }
    }
    // heat lamp beam: flickering orange line while the trigger is held
    if (player.beamOn && !player.dead) {
      const bx = cx + player.facing * H * 0.3;
      const by = bottomY - H * 0.45;
      const len = 560;
      ctx.save();
      if (SPRITES['proj-beam']) {
        // the real beam art, stretched along the firing line, flickering
        ctx.globalAlpha = 0.75 + Math.sin(elapsed * 50) * 0.2;
        const bw2 = len, bh2 = 46 + Math.sin(elapsed * 60) * 8;
        ctx.translate(bx, by);
        if (player.facing < 0) ctx.scale(-1, 1);
        ctx.drawImage(SPRITES['proj-beam'], 0, -bh2 / 2, bw2, bh2);
      } else {
        const flicker = 5 + Math.sin(elapsed * 60) * 2;
        ctx.globalAlpha = 0.85;
        const grad = ctx.createLinearGradient(bx, by, bx + player.facing * len, by);
        grad.addColorStop(0, '#ffd91a');
        grad.addColorStop(0.5, '#ff7a2a');
        grad.addColorStop(1, 'rgba(255, 90, 20, 0)');
        ctx.strokeStyle = grad;
        ctx.lineWidth = flicker;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(bx, by);
        ctx.lineTo(bx + player.facing * len, by);
        ctx.stroke();
        ctx.lineWidth = flicker * 2.2;
        ctx.globalAlpha = 0.22;
        ctx.stroke();
      }
      ctx.restore();
    }
    // muzzle flash centered on the gun tip right after firing
    if (player.muzzle > 0 && SPRITES.prop4 && !player.dead && !(WEAPONS[save.equipped] && WEAPONS[save.equipped].beam)) {
      const fx = cx + player.facing * H * 0.44;
      const fy = bottomY - H * 0.52;
      drawSpriteCentered(SPRITES.prop4, fx, fy, 58, player.facing < 0, Math.min(1, player.muzzle / 0.04));
    }
  }

  function drawRat(e) {
    // wind-up telegraph: shake in place before the burst charge
    const shakeX = (!e.dead && e.rstate === 'windup') ? (Math.random() - 0.5) * 7 : 0;
    const cx = e.x - camX + e.w / 2 + shakeX;
    const bottomY = e.y - camY + e.h;
    const H = e.h * 1.55;
    const P = e.type === 'ratx' ? 'ratx' : 'rat';
    let frame;
    const nearPlayer = Math.abs((player.x + player.w / 2) - (e.x + e.w / 2)) < 130;
    if (e.dead) frame = P + '-r1c2';
    else if (nearPlayer && Math.abs(e.vx) > e.speed + 20) frame = P + '-r0c2'; // lunge only at arm's reach
    else if (Math.abs(e.vx) > 5) {
      // scurry — alternation rate scales with actual speed so legs match ground speed
      const rate = Math.abs(e.vx) > e.speed + 20 ? 1.4 : 0.7;
      frame = Math.floor(e.walkCycle * rate) % 2 === 0 ? P + '-r1c0' : P + '-r1c1';
    } else frame = P + '-r0c0';
    ctx.save();
    if (e.flash > 0 && !e.dead) ctx.filter = 'brightness(2.2) saturate(0.4)';
    const faceDir = e.dead ? 1 : (Math.abs(e.vx) > 5 ? Math.sign(e.vx) : e.dir);
    drawSprite(SPRITES[frame], cx, bottomY, H, faceDir < 0);
    ctx.restore();
  }

  function drawBoss(e) {
    // tank frame map: boss2 drive / boss1 telegraph / boss0 firing / boss3 heavily
    // damaged / boss4 wrecked. harvester: drive/idle/fire/saw/hurt/wreck.
    // slight jitter while driving reads as tread rumble
    const BOSS_FRAMES = {
      tank: { base: 'boss2', dead: 'boss4', hurt: 'boss3', ram: 'boss1', telegraph: 'boss1' },
      harvester: { base: 'harv-drive', dead: 'harv-wreck', hurt: 'harv-hurt', ram: 'harv-saw', telegraph: 'harv-fire' },
      foxcommander: { base: 'fxc-walk', dead: 'fxc-wreck', hurt: 'fxc-hurt', ram: 'fxc-barrage', telegraph: 'fxc-fire' }
    };
    const fm = BOSS_FRAMES[e.mech] || BOSS_FRAMES.tank;
    let frame = fm.base;
    if (e.dead) frame = fm.dead;
    else if (e.flash > 0.08) frame = fm.hurt; // hit flinch
    else if (e.state === 'ramwindup' || e.state === 'ram') frame = fm.ram;
    else if (e.state === 'telegraph' || e.fireVis > 0) frame = fm.telegraph;
    else if (e.hp / e.maxHp <= 0.33) frame = fm.hurt; // battle-damaged base
    else if (e.mech === 'foxcommander' && !e.awake) frame = 'fxc-idle';
    else if (Math.abs(e.vx) > 30) {
      // driving alternates idle/drive frames — the machine visibly works
      const idle = { tank: null, harvester: 'harv-idle', foxcommander: 'fxc-idle' }[e.mech];
      if (idle && Math.floor((e.animT || 0) * 5) % 2 === 0) frame = idle;
    }
    // driving bobs the whole chassis; the ram shakes it hard
    const moving = !e.dead && Math.abs(e.vx) > 30;
    const rumble = moving ? (Math.random() - 0.5) * (e.state === 'ram' ? 8 : 3) : 0;
    const bob = moving ? Math.abs(Math.sin((e.animT || 0) * 8)) * -7 : 0;
    const cx = e.x - camX + e.w / 2 + rumble;
    const bottomY = e.y - camY + e.h + bob;
    ctx.save();
    if (e.flash > 0 && !e.dead) ctx.filter = 'brightness(1.5) saturate(0.85) sepia(0.3) hue-rotate(-30deg)';
    drawSprite(SPRITES[frame], cx, bottomY, e.h * 1.35, e.dir < 0);
    ctx.restore();
  }

  function drawBossBar() {
    const boss = enemies.find((e) => e.type === 'boss');
    if (!boss || !boss.awake || boss.dead || mode !== 'playing') return;
    const w = Math.min(400, viewW - 200);
    const x = (viewW - w) / 2;
    const y = 178;
    ctx.save();
    ctx.fillStyle = 'rgba(10, 12, 24, 0.72)';
    ctx.beginPath();
    ctx.roundRect(x - 10, y - 24, w + 20, 52, 12);
    ctx.fill();
    ctx.font = '700 20px system-ui';
    ctx.textAlign = 'center';
    ctx.fillStyle = '#ffd9a8';
    ctx.fillText({ tank: 'THE GENERAL', harvester: 'THE ENFORCER', foxcommander: 'THE FOX COMMANDER' }[boss.mech] || 'THE GENERAL', x + w / 2, y - 4);
    ctx.fillStyle = '#3a1520';
    ctx.fillRect(x, y + 6, w, 16);
    ctx.fillStyle = '#e3393f';
    ctx.fillRect(x, y + 6, w * Math.max(0, boss.hp / boss.maxHp), 16);
    ctx.restore();
  }

  function drawFox(e) {
    const cx = e.x - camX + e.w / 2;
    const bottomY = e.y - camY + e.h;
    const H = e.h * 1.12;
    const P = e.type === 'foxx' ? 'foxx' : 'fox';
    let frame;
    if (e.dead) frame = P + '-r1c2';
    else if (e.flash > 0) frame = P + '-r1c1'; // flinch
    else if (e.telegraph > 0 || e.fireCooldown < 0.5) frame = P + '-r1c0'; // aiming/shooting
    else if (Math.abs(e.vx) > 5) frame = Math.floor(e.walkCycle * 0.9) % 2 === 0 ? P + '-r0c0' : P + '-r0c2';
    else frame = P + '-r0c1';
    ctx.save();
    if (e.flash > 0 && !e.dead) ctx.filter = 'brightness(1.7)';
    const faceDir = e.dead ? 1 : e.dir;
    drawSprite(SPRITES[frame], cx, bottomY, H, faceDir < 0);
    // telegraph glint at the rifle muzzle while winding up a shot
    if (!e.dead && e.telegraph > 0 && SPRITES.prop4) {
      const fx = cx + e.dir * H * 0.42;
      const fy = bottomY - H * 0.46;
      drawSpriteCentered(SPRITES.prop4, fx, fy, 26 + (0.45 - e.telegraph) * 60, e.dir < 0, 0.8);
    }
    ctx.restore();
  }

  function drawCrow(e) {
    // squawk telegraph: red warning glint overhead before the dive
    if (!e.dead && e.state === 'squawk') {
      const gx = e.x - camX + e.w / 2;
      const gy = e.y - camY - 26;
      ctx.save();
      ctx.font = '700 34px system-ui';
      ctx.textAlign = 'center';
      ctx.fillStyle = '#ff4444';
      ctx.fillText('!', gx, gy);
      ctx.restore();
    }
    const cx = e.x - camX + e.w / 2;
    const bottomY = e.y - camY + e.h;
    const H = e.h * 1.5;
    const faceDir = e.state === 'dive' ? Math.sign(e.diveVX) || 1 : e.dir;
    const P = e.type === 'crowx' ? 'crowx' : 'crow';
    let frame;
    if (e.dead) frame = P + '-r1c2';
    else if (e.state === 'dive' || e.state === 'strafe') frame = P + '-r1c1';
    else frame = Math.floor(e.bobT * 5) % 2 === 0 ? P + '-r0c0' : P + '-r0c1';
    ctx.save();
    if (e.flash > 0 && !e.dead) ctx.filter = 'brightness(2.2) saturate(0.4)';
    drawSprite(SPRITES[frame], cx, bottomY, H, faceDir < 0);
    ctx.restore();
  }

  function drawProjectiles() {
    for (const b of bullets) {
      const sx = b.x - camX + 16;
      const sy = b.y - camY + 12;
      const size = 40 * (b.size || 1);
      const pimg = SPRITES['proj-' + b.weapon] || SPRITES.prop6;
      if (pimg) {
        ctx.save();
        ctx.translate(sx, sy);
        if (b.vx < 0) ctx.scale(-1, 1);
        if (b.tint === '#ffbf00') {
          ctx.shadowColor = '#ffbf00';
          ctx.shadowBlur = 18;
        }
        // boomerangs spin as they fly — it is a thrown drumstick after all
        if (b.boomerang) ctx.rotate((b.ageT || 0) * 14);
        const w = size * (pimg.width / pimg.height);
        ctx.drawImage(pimg, -w / 2, -size / 2, w, size);
        ctx.restore();
      } else {
        ctx.fillStyle = b.tint || '#fff8ea';
        ctx.beginPath();
        ctx.ellipse(sx, sy, 15 * (b.size || 1), 10.5 * (b.size || 1), 0, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    for (const b of enemyBullets) {
      const sx = b.x - camX + 16;
      const sy = b.y - camY + 16;
      const pulse = 44 * (1 + Math.sin(b.glow) * 0.12);
      if (SPRITES.prop5) {
        ctx.save();
        ctx.translate(sx, sy);
        if (b.vx < 0) ctx.scale(-1, 1);
        ctx.shadowColor = '#ff4030';
        ctx.shadowBlur = 14;
        const img = SPRITES.prop5;
        const w = pulse * (img.width / img.height);
        ctx.drawImage(img, -w / 2, -pulse / 2, w, pulse);
        ctx.restore();
      } else {
        ctx.fillStyle = '#ff4030';
        ctx.beginPath();
        ctx.arc(sx, sy, 12, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  function drawPickups() {
    for (const p of pickups) {
      if (p.taken) continue;
      const bobY = Math.sin(p.bob) * 5;
      const sx = p.x - camX + 22;
      const sy = p.y - camY + 44 + bobY;
      if (sx < -40 || sx > viewW + 40) continue;
      const img = p.type === 'heart' ? SPRITES.prop2 : SPRITES.prop0;
      if (img) {
        ctx.save();
        ctx.shadowColor = p.type === 'heart' ? '#ff2a4b' : '#ffd91a';
        ctx.shadowBlur = 10;
        drawSprite(img, sx, sy, 52, false);
        ctx.restore();
      } else {
        ctx.fillStyle = p.type === 'heart' ? '#ff2a4b' : '#ffd91a';
        ctx.beginPath();
        ctx.arc(sx, sy - 22, 16, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  function drawParticles() {
    for (const p of particles) {
      const alpha = 1 - p.age / p.life;
      ctx.globalAlpha = alpha;
      if (p.img && SPRITES[p.img]) {
        const img = SPRITES[p.img];
        const grow = p.size * (0.6 + (p.age / p.life) * 0.9);
        const w = grow * (img.width / img.height);
        ctx.drawImage(img, p.x - camX - w / 2, p.y - camY - grow / 2, w, grow);
      } else {
        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(p.x - camX, p.y - camY, p.size * 0.4 * (1 - p.age / p.life * 0.5), 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
  }

  function drawEndFlag() {
    if (endless.active) return; // defense never ends — there is no coop to reach
    const sx = level.endX - camX;
    if (sx < -120 || sx > viewW + 120) return;
    // coop exit: the henhouse art, sitting on the ground
    const gy = 1240 - camY;
    if (SPRITES.coop) {
      drawSprite(SPRITES.coop, sx + 40, gy, 330, false);
    } else {
      ctx.fillStyle = '#c2173a';
      ctx.fillRect(sx - 40, gy - 200, 160, 200);
    }
  }

  function render() {
    ctx.save();
    ctx.clearRect(0, 0, viewW + 2, LOGICAL_H);
    if (!assetsReady) {
      ctx.fillStyle = '#141422';
      ctx.fillRect(0, 0, viewW + 2, LOGICAL_H);
      ctx.fillStyle = '#ffe9a8';
      ctx.font = '800 34px system-ui';
      ctx.textAlign = 'center';
      ctx.fillText('Loading...', viewW / 2, LOGICAL_H / 2);
      ctx.restore();
      return;
    }
    if (shakeT > 0) {
      const s = shakeMag * (shakeT / shakeDur);
      ctx.translate((Math.random() * 2 - 1) * s, (Math.random() * 2 - 1) * s);
    }
    drawBackground();
    if (level) {
      drawEndFlag();
      drawDecorations();
      drawPlatforms();
      drawPickups();
      for (const e of enemies) {
        if (e.type === 'rat' || e.type === 'ratx') drawRat(e);
        else if (e.type === 'crow' || e.type === 'crowx') drawCrow(e);
        else if (e.type === 'boss') drawBoss(e);
        else drawFox(e);
      }
      drawBossBar();
      drawProjectiles();
      if (player) drawChicken();
      drawParticles();
      drawControlHints();
      drawCoopLockedHint();
      drawComboMeter();
      drawEndlessHud();
    }
    ctx.restore();
  }

  // fading control prompts for the first seconds of a level — the game
  // should never make players guess how to shoot
  function drawControlHints() {
    if (mode !== 'playing' || elapsed > 4.6) return;
    const alpha = elapsed > 3.6 ? (4.6 - elapsed) : 1;
    ctx.save();
    ctx.globalAlpha = alpha;
    const lines = IS_TOUCH
      ? ['<  >  move', 'UP — jump, again mid-air for double jump', 'FIRE — shoot']
      : ['Move:  \u2190 \u2192  or  A D', 'Jump:  Space  (again mid-air = double jump)', 'Shoot:  X  or  K'];
    ctx.font = '600 19px system-ui';
    ctx.textAlign = 'center';
    const w = 520;
    const x = viewW / 2;
    const y = 190;
    ctx.fillStyle = 'rgba(15, 18, 35, 0.72)';
    ctx.beginPath();
    ctx.roundRect(x - w / 2, y - 34, w, 122, 14);
    ctx.fill();
    ctx.fillStyle = '#ffe9a8';
    lines.forEach((line, i) => ctx.fillText(line, x, y + i * 38));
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
    // hp bar mirrors the number; flashes under 30 so damage reads mid-fight
    const hpFrac = Math.max(0, Math.min(1, (player ? player.hp : 100) / 100));
    const fill = document.getElementById('hpBarFill');
    if (fill) {
      fill.style.width = (hpFrac * 100) + '%';
      fill.classList.toggle('low', hpFrac > 0 && hpFrac < 0.3);
    }
    // kill counter flashes green once the coop target is met
    const killStat = document.getElementById('killStat');
    if (killStat && level) killStat.classList.toggle('target-met', kills >= level.killTarget);
    ui.killTarget.textContent = endless.active ? '∞' : (level ? level.killTarget : 0);
    ui.healthValue.textContent = Math.max(0, Math.round(player ? player.hp : 100));
    ui.cornCount.textContent = save.corn;
    ui.weaponIcon.textContent = (WEAPONS[save.equipped] || WEAPONS.egg).name;
  }

  function setOverlay(el, visible) {
    el.classList.toggle('visible', visible);
    if (el === ui.titleOverlay && visible) refreshPlayLabel();
  }

  // returning players see where the button takes them; new players just play
  function refreshPlayLabel() {
    const pb = document.getElementById('playButton');
    if (!pb || pb.disabled) return;
    const hasProgress = (save.unlockedLevel || 1) > 1 || Object.values(save.stars || {}).some((s) => s > 0);
    pb.textContent = hasProgress ? 'Continue: ' + LEVELS[nextCampaignLevel()].name : 'Play';
  }
  function clearOverlays() {
    if (window.__tipTimers) { window.__tipTimers.forEach(clearTimeout); window.__tipTimers = null; }
    const ct = document.getElementById('coopToast');
    if (ct) { ct.classList.remove('show'); ct.classList.remove('tip'); }
    for (const el of [ui.titleOverlay, ui.levelSelectOverlay, ui.pauseOverlay, ui.completeOverlay, ui.deadOverlay, armoryOverlay, document.getElementById('settingsOverlay'), document.getElementById('howtoOverlay')]) {
      setOverlay(el, false);
    }
  }

  // ---------- flow ----------
  function startLevel(index) {
    audio.music.start(audio);
    loadLevel(index);
    mode = 'playing';
    clearOverlays();
    ui.hud.hidden = false;
    ui.touchControls.hidden = !IS_TOUCH;
    updateHud();
    if (window.__eggCloud) window.__eggCloud.track('level_start', index, {});
    // armory signpost: enemy hp outgrows the base egg from Silo onward — say so once
    if (index >= 2 && (save.weapons || []).length <= 1 && !save.armoryHintSeen) {
      save.armoryHintSeen = true;
      persistSave();
      const toast = document.getElementById('coopToast');
      if (toast) {
        const orig = toast.textContent;
        toast.textContent = 'TIP: bigger guns in the ARMORY — pause menu';
        toast.classList.add('tip');
        window.__tipTimers = [
          setTimeout(() => { toast.classList.add('show'); }, 1200),
          setTimeout(() => { toast.classList.remove('show'); toast.classList.remove('tip'); toast.textContent = orig; }, 4200)
        ];
      }
    }
  }

  function showLevelSelect() {
    mode = 'levelselect';
    clearOverlays();
    ui.levelGrid.innerHTML = '';
    const totalStars = Object.values(save.stars || {}).reduce((a, b) => a + b, 0);
    const maxStars = LEVELS.length * 3;
    const starTotalEl = document.getElementById('starTotal');
    if (starTotalEl) starTotalEl.textContent = '★ ' + totalStars + '/' + maxStars;
    // world color coding — tiles scan by palette, not just number
    const TILE_COLORS = [
      ['#3f8a3a', '#1e4a1c'],  // barnyard green
      ['#b8912a', '#6e5410'],  // cornfields harvest gold
      ['#4a5e78', '#232e40'],  // silo blue-grey
      ['#8a2430', '#460f18'],  // fox den dark red
      ['#2a7a72', '#0f3e3a'],  // highland teal
      ['#4e5468', '#242838'],  // rooftop slate
      ['#b85a1e', '#5e2a0a'],  // scrapyard orange
      ['#c98a20', '#6e4a0c']   // henhouse bright gold
    ];
    LEVELS.forEach((lvl, i) => {
      const tile = document.createElement('button');
      const locked = i + 1 > save.unlockedLevel || lvl.locked;
      tile.className = 'level-tile' + (locked ? ' locked' : '');
      const colors = TILE_COLORS[i] || TILE_COLORS[0];
      tile.style.background = locked ? `linear-gradient(rgba(8,10,20,0.55), rgba(8,10,20,0.82)), url('assets/tiles/tile-${i}.jpg') center/cover` : `linear-gradient(rgba(8,10,20,0.14), rgba(8,10,20,0.6)), url('assets/tiles/tile-${i}.jpg') center/cover, linear-gradient(160deg, ${colors[0]}, ${colors[1]})`;
      const stars = save.stars[i] || 0;
      const prevName = i > 0 ? LEVELS[i - 1].name : '';
      const shortName = lvl.name.replace(/^The /, '');
      const shortPrev = prevName.replace(/^The /, '');
      tile.innerHTML = locked
        ? `<span class="tile-lock">&#128274;</span><span class="level-name">${shortName}</span><span class="unlock-hint">Clear ${shortPrev}</span>`
        : `<span class="tile-num">${i + 1}</span><span class="stars">${'★'.repeat(stars)}${'☆'.repeat(3 - stars)}</span><span class="level-name">${shortName}</span>`;
      if (!locked) {
        tile.addEventListener('click', () => { audio.ensure(); startLevel(i); });
      }
      ui.levelGrid.appendChild(tile);
    });
    // endless mode tile — always open, shows your best wave
    const etile = document.createElement('button');
    etile.className = 'level-tile endless-tile';
    etile.style.background = `linear-gradient(rgba(8,10,20,0.14), rgba(8,10,20,0.6)), url('assets/tiles/tile-coop.jpg') center/cover`;
    const best = save.endlessBest || 0;
    etile.innerHTML = `<span>∞</span><span class="stars">${best ? 'best: wave ' + best : 'survive!'}</span><span class="level-name">Coop Defense</span>`;
    etile.addEventListener('click', () => { audio.ensure(); startEndless(); });
    ui.levelGrid.appendChild(etile);
    // daily seeded run: identical waves for every player on the same date
    const dtile = document.createElement('button');
    dtile.className = 'level-tile daily-tile';
    dtile.style.background = `linear-gradient(rgba(8,10,20,0.14), rgba(8,10,20,0.6)), url('assets/tiles/tile-daily.jpg') center/cover`;
    const today = todaySeed();
    const dailyBest = (save.dailyBest && save.dailyBest.date === today) ? save.dailyBest.wave : 0;
    const streakN = (save.dailyStreak && save.dailyStreak.count) || 0;
    const tileLine = dailyBest ? 'today: wave ' + dailyBest : 'fresh seed!';
    dtile.innerHTML = `<span>📅</span><span class="stars">${tileLine}${streakN > 1 ? ' · 🔥' + streakN : ''}</span><span class="level-name">Daily Defense</span>`;
    dtile.addEventListener('click', () => { audio.ensure(); startEndless(today); });
    ui.levelGrid.appendChild(dtile);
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
    persistSave();
    const isFinal = levelIndex === LEVELS.length - 1;
    ui.completeTitle.textContent = isFinal ? 'THE FLOCK IS FREE' : `${level.name} Complete`;
    const victoryImg = document.getElementById('victoryImg');
    if (victoryImg) victoryImg.style.display = isFinal ? '' : 'none';
    ui.starRow.textContent = '★'.repeat(stars) + '☆'.repeat(3 - stars);
    ui.completeStats.textContent = `Kills ${kills}/${level.killTarget} · Corn +${runCorn} · Health ${Math.round(player.hp)}`;
    if (window.__eggCloud) window.__eggCloud.track('level_complete', levelIndex, { stars, kills, hp: Math.round(player.hp), corn: runCorn });
    const nextIsOpen = levelIndex + 1 < LEVELS.length && !LEVELS[levelIndex + 1].locked;
    document.getElementById('nextLevelButton').style.display = nextIsOpen ? '' : 'none';
    setOverlay(ui.completeOverlay, true);
  }

  function showDeath() {
    mode = 'dead';
      if (endless.active) {
      const newBest = endless.wave > (save.endlessBest || 0);
      save.endlessBest = Math.max(save.endlessBest || 0, endless.wave);
      if (endless.daily) {
        if (!save.dailyBest) save.dailyBest = {};
        if (save.dailyBest.date !== endless.daily || endless.wave > save.dailyBest.wave) {
          save.dailyBest = { date: endless.daily, wave: endless.wave };
        }
        // daily streak: consecutive UTC days with at least one daily run
        const today = todaySeed();
        if (!save.dailyStreak) save.dailyStreak = { count: 0, lastDate: null };
        const st = save.dailyStreak;
        if (st.lastDate !== today) {
          st.count = (st.lastDate === seedDaysBack(1)) ? st.count + 1 : 1;
          st.lastDate = today;
        }
        // beat-yesterday bounty: bettering yesterday's best wave pays corn once per day
        if (!save.dailyHistory) save.dailyHistory = {};
        const yBest = save.dailyHistory[seedDaysBack(1)] || 0;
        let bounty = 0;
        if (yBest > 0 && endless.wave > yBest && save.dailyBountyDate !== today) {
          bounty = 15;
          save.corn += bounty;
          save.dailyBountyDate = today;
        }
        save.dailyHistory[today] = Math.max(save.dailyHistory[today] || 0, endless.wave);
        // keep the history map small — a fortnight is plenty
        const keys = Object.keys(save.dailyHistory).sort();
        while (keys.length > 14) { delete save.dailyHistory[keys.shift()]; }
        window.__dailyBounty = bounty;
      }
      persistSave();
      ui.deadStats.textContent = `Survived to wave ${endless.wave}${newBest ? ' — NEW BEST!' : ' (best: ' + save.endlessBest + ')'} · Kills ${kills} · Corn +${runCorn}${endless.daily ? ' · DAILY ' + endless.daily : ''}${window.__dailyBounty ? ' · BEAT YESTERDAY +15 corn!' : ''}`;
      window.__dailyBounty = 0;
      if (window.__eggCloud) {
        window.__eggCloud.track('endless_death', levelIndex, { wave: endless.wave, kills, daily: endless.daily });
        endlessSubmitFlow(endless.wave, kills, Math.round(performance.now() - (endless.runStart || performance.now())));
      }
    } else {
      ui.deadStats.textContent = `Kills ${kills}/${level.killTarget} · Corn +${runCorn} (safe in the bank)`;
      if (window.__eggCloud) window.__eggCloud.track('death', levelIndex, { x: Math.round(player.x), kills, hp_lost: 100 - Math.round(player.hp) });
      // two deaths on the same level: the armory is the answer — say so with a button
      if (!save.deathsPerLevel) save.deathsPerLevel = {};
      save.deathsPerLevel[levelIndex] = (save.deathsPerLevel[levelIndex] || 0) + 1;
      persistSave();
      const armoryNudge = document.getElementById('deadArmoryButton');
      if (armoryNudge) {
        const show = save.deathsPerLevel[levelIndex] >= 2;
        armoryNudge.style.display = show ? '' : 'none';
        if (show) armoryNudge.textContent = save.corn >= 50 ? 'Spend corn, come back stronger' : 'Armory — even cheap guns help';
      }
    }
    const shareBtn = document.getElementById('shareButton');
    if (shareBtn) shareBtn.style.display = endless.active ? '' : 'none';
    setOverlay(ui.deadOverlay, true);
  }

  const shareButtonEl = document.getElementById('shareButton');
  if (shareButtonEl) {
    shareButtonEl.addEventListener('click', async () => {
      const text = endless.daily
        ? `I survived to wave ${endless.wave} in Eggsecutioner's Daily Defense (${endless.daily}) — same seed for everyone today. Think you can hold the coop longer?`
        : `I survived to wave ${endless.wave} in Eggsecutioner's Coop Defense — think you can hold the coop longer?`;
      const url = location.origin + location.pathname;
      if (navigator.share) {
        try { await navigator.share({ title: 'Eggsecutioner', text, url }); } catch (e) { /* dismissed */ }
      } else {
        try {
          await navigator.clipboard.writeText(text + ' ' + url);
          shareButtonEl.textContent = '✓ Copied!';
          setTimeout(() => { shareButtonEl.innerHTML = '&#128279; Share score'; }, 1600);
        } catch (e) { /* clipboard blocked */ }
      }
    });
  }

  // ---------- endless leaderboard ----------
  function renderLeaderboard(rows, highlightWave) {
    const box = document.getElementById('leaderboardBox');
    if (!box) return;
    if (!rows || !rows.length) { box.style.display = 'none'; return; }
    box.style.display = '';
    box.innerHTML = '<div style="font:700 12px system-ui;letter-spacing:1px;color:#ffd91a;margin-bottom:2px;">COOP DEFENSE LEADERBOARD</div>' +
      rows.map((r, i) => {
        const hot = highlightWave && r.wave === highlightWave ? ' style="color:#fff;"' : '';
        return `<div${hot}>${i + 1}. ${r.name.replace(/[<>&]/g, '')} — wave ${r.wave} (${r.kills} kills)</div>`;
      }).join('');
  }

  function endlessSubmitFlow(wave, kills, durationMs) {
    const cloud = window.__eggCloud;
    const nameRow = document.getElementById('lbNameRow');
    if (!cloud || !cloud.configured) return;
    const seed = endless.daily || null;
    // leaderboard always renders, submit happens if we have a name
    cloud.fetchLeaderboard(8, seed).then((rows) => renderLeaderboard(rows, wave));
    const name = cloud.playerName();
    if (name) {
      cloud.submitScore({ wave, kills, durationMs, seed }).then((res) => {
        if (res.ok) cloud.fetchLeaderboard(8, seed).then((rows) => renderLeaderboard(rows, wave));
      });
    } else if (nameRow && wave >= 2) {
      // worth leaderboard-ing: offer the name prompt once per death
      nameRow.style.display = '';
    }
  }

  // leaderboard trophy on level select
  const trophyBtn = document.getElementById('lbTrophyButton');
  if (trophyBtn) {
    trophyBtn.addEventListener('click', () => {
      const panel = document.getElementById('lbPanel');
      const rowsEl = document.getElementById('lbPanelRows');
      if (!panel) return;
      const showing = panel.style.display !== 'none';
      panel.style.display = showing ? 'none' : '';
      if (!showing && window.__eggCloud && window.__eggCloud.configured) {
        rowsEl.innerHTML = '<div style="opacity:0.6;">loading…</div>';
        const fmt = (rows) => rows.map((r, i) =>
          `<div>${i + 1}. ${r.name.replace(/[<>&]/g, '')} — wave ${r.wave} (${r.kills} kills)</div>`
        ).join('');
        Promise.all([
          window.__eggCloud.fetchLeaderboard(6, null),
          window.__eggCloud.fetchLeaderboard(6, todaySeed())
        ]).then(([openRows, dailyRows]) => {
          let htmlOut = '<div style="font:800 11px system-ui;color:#b284ff;letter-spacing:1px;">OPEN PLAY</div>';
          htmlOut += openRows.length ? fmt(openRows) : '<div style="opacity:0.6;">no scores yet — be the first!</div>';
          htmlOut += '<div style="font:800 11px system-ui;color:#5eead4;letter-spacing:1px;margin-top:8px;">TODAY&#39;S DAILY</div>';
          htmlOut += dailyRows.length ? fmt(dailyRows) : '<div style="opacity:0.6;">no daily scores yet — fresh seed!</div>';
          rowsEl.innerHTML = htmlOut;
        });
      } else if (!showing) {
        rowsEl.innerHTML = '<div style="opacity:0.6;">leaderboard unavailable offline</div>';
      }
    });
    const closeBtn = document.getElementById('lbPanelClose');
    if (closeBtn) closeBtn.addEventListener('click', () => { document.getElementById('lbPanel').style.display = 'none'; });
  }

  const lbNameButton = document.getElementById('lbNameButton');
  if (lbNameButton) {
    lbNameButton.addEventListener('click', () => {
      const input = document.getElementById('lbNameInput');
      const name = (input.value || '').trim().replace(/[^A-Za-z0-9 ]/g, '').slice(0, 20);
      if (!name || !window.__eggCloud) return;
      window.__eggCloud.setPlayerName(name);
      document.getElementById('lbNameRow').style.display = 'none';
      const durationMs = Math.round(performance.now() - (endless.runStart || performance.now()));
      window.__eggCloud.submitScore({ wave: endless.wave, kills, durationMs, seed: endless.daily || null }).then(() => {
        window.__eggCloud.fetchLeaderboard(8, endless.daily || null).then((rows) => renderLeaderboard(rows, endless.wave));
      });
    });
  }

  function checkLevelEnd() {
    if (player.dead || mode !== 'playing' || endless.active) return;
    if (player.x + player.w >= level.endX && kills >= level.killTarget) {
      showComplete();
    }
  }

  // ---------- endless Coop Defense ----------
  function startEndless(dailySeed) {
    loadLevel(0); // the barnyard is home — defend it
    endless.active = true;
    endless.daily = dailySeed || null;
    endless.rng = dailySeed ? mulberry32(seedToInt(dailySeed)) : Math.random;
    // terrain generation uses its own rng stream so daily wave shuffles stay
    // deterministic regardless of how fast individual players explore
    endless.terrainRng = dailySeed ? mulberry32(seedToInt(dailySeed + ':terrain')) : Math.random;
    endless.genX = level.width;
    // biome bands: the backdrop shifts as you push deeper — barnyard first,
    // then any of the eight worlds in seeded order
    endless.biomes = [{ x0: 0, bg: 0 }];
    endless.nextBiomeX = 2400 + endless.terrainRng() * 1200;
    endless.runStart = performance.now();
    endless.wave = 0;
    endless.breakT = 1.5;
    endless.pending = false;
    enemies = [];
    mode = 'playing';
    clearOverlays();
    ui.hud.hidden = false;
    ui.touchControls.hidden = !IS_TOUCH;
    updateHud();
    audio.music.start(audio);
    if (window.__eggCloud) window.__eggCloud.track('endless_start', 0, {});
  }

  function waveComposition(w) {
    // escalating waves: rats first, foxes join at 3, crows at 4,
    // variants start mixing in at 6
    const comp = [];
    const count = Math.min(2 + w, 9);
    for (let i = 0; i < count; i++) {
      if (w >= 6 && i % 4 === 3) comp.push(['ratx', 'foxx', 'crowx'][i % 3]);
      else if (w >= 4 && i % 3 === 2) comp.push('crow');
      else if (w >= 3 && i % 3 === 1) comp.push('fox');
      else comp.push('rat');
    }
    return comp;
  }

  function spawnWave() {
    endless.wave++;
    const bossRound = endless.wave % 5 === 0;
    let comp = waveComposition(endless.wave);
    if (bossRound) comp = comp.slice(0, Math.ceil(comp.length / 2)); // escort, not an army
    if (endless.daily) {
      // daily shuffle: same wave number plays differently each day, but every
      // player on the same date faces the identical layout
      for (let i = comp.length - 1; i > 0; i--) {
        const j = Math.floor(endless.rng() * (i + 1));
        [comp[i], comp[j]] = [comp[j], comp[i]];
      }
    }
    const W = level.width;
    for (let i = 0; i < comp.length; i++) {
      const type = comp[i];
      // pincer assault around the player: close enough that waves are pressure,
      // not 45-second hikes — alternating sides keeps the defense two-sided
      const fromLeft = i % 2 === 0;
      const px = player ? player.x : W / 2;
      const x = Math.max(60, Math.min(W - 100, fromLeft ? px - 900 - endless.rng() * 400 : px + 900 + endless.rng() * 400));
      const isAir = type === 'crow' || type === 'crowx';
      const e = makeEnemy({
        type, x, y: isAir ? 500 : 900,
        patrol: [Math.max(40, x - 260), Math.min(W - 40, x + 260)]
      });
      // waves harden as they go — HP compounding flattens after wave 10 so
      // late waves are fast pressure instead of bullet sponges
      if (type !== 'boss') {
        const hpMul = endless.wave <= 10 ? 1 + (endless.wave - 1) * 0.12 : 2.08 + (endless.wave - 10) * 0.05;
        e.hp = Math.ceil(e.hp * hpMul);
        if (endless.wave > 8) e.speed = Math.min(e.speed * (1 + (endless.wave - 8) * 0.06), e.speed * 1.6);
        if (endless.wave > 10) e.damage = Math.round(e.damage * Math.min(1.5, 1 + (endless.wave - 10) * 0.05));
      }
      enemies.push(e);
    }
    if (bossRound) {
      // every fifth wave the syndicate sends a mech — tank, harvester, then
      // the commander, rotating, hardening with each appearance
      const mech = ['tank', 'harvester', 'foxcommander'][(Math.floor(endless.wave / 5) - 1) % 3];
      const bx = Math.min(level.width - 400, player.x + 700);
      const boss = makeEnemy({
        type: 'boss', x: bx, y: 900, mech,
        patrol: [Math.max(80, player.x - 900), Math.min(level.width - 80, player.x + 1500)]
      });
      const hpMul = 1 + endless.wave * 0.06;
      boss.hp = Math.ceil(boss.hp * hpMul);
      boss.maxHp = boss.hp;
      enemies.push(boss);
      audio.blip(110, 0.6, 'sawtooth', 0.14, -60);
      shake(9, 0.5);
    }
    updateHud();
    audio.blip(300, 0.3, 'square', 0.1, 200);
  }

  function extendEndlessTerrain() {
    // the walk never ends: ground extends ahead of the player forever, with
    // scattered platforms, corn and hearts — survival resources keep flowing
    const ground = level.platforms[0];
    const rnd = endless.terrainRng;
    while (endless.genX < player.x + 2600) {
      const x0 = endless.genX;
      const seg = 380 + rnd() * 240;
      // floating platform sometimes — verticality without death pits
      if (rnd() < 0.45) {
        const pw = 260 + rnd() * 240;
        const py = 880 + rnd() * 180;
        level.platforms.push({ x: x0 + 40 + rnd() * 120, y: py, w: pw, h: 48 });
        if (rnd() < 0.7) {
          pickups.push({ type: 'corn', x: x0 + 100 + rnd() * 160, y: py - 70, taken: false, bob: rnd() * 6 });
        }
      }
      // ground corn — the steady trickle that keeps a long run alive
      if (rnd() < 0.75) {
        pickups.push({ type: 'corn', x: x0 + seg * (0.3 + rnd() * 0.5), y: 1160, taken: false, bob: rnd() * 6 });
      }
      // hearts are scarce but they never stop coming
      if (rnd() < 0.14) {
        pickups.push({ type: 'heart', x: x0 + seg * (0.2 + rnd() * 0.6), y: 1150, taken: false, bob: rnd() * 6 });
      }
      endless.genX += seg;
      if (endless.genX >= endless.nextBiomeX) {
        const curBg = endless.biomes[endless.biomes.length - 1].bg;
        let nb = curBg;
        while (nb === curBg) nb = Math.floor(rnd() * 8);
        endless.biomes.push({ x0: endless.genX, bg: nb });
        endless.nextBiomeX = endless.genX + 2400 + rnd() * 1200;
      }
    }
    ground.w = endless.genX + 800;
    level.width = endless.genX + 800;
    // prune the far past: dead corpses and hoovered pickups behind the player
    // would otherwise accumulate forever in a long run
    enemies = enemies.filter((e) => !(e.dead && e.x < player.x - 2600));
    // resource regeneration: hearts and corn you hoovered hours ago grow back
    // — without this, backtracking in a long defense is a death sentence
    for (const p of pickups) {
      if (p.taken && p.takenAt !== undefined && elapsed - p.takenAt > 18 + (Math.floor(p.x) % 9)) {
        p.taken = false;
        p.takenAt = undefined;
        p.bob = 0;
      }
    }
  }

  function updateEndless(dt) {
    if (!endless.active || mode !== 'playing' || player.dead) return;
    extendEndlessTerrain();
    const alive = enemies.some((e) => !e.dead);
    if (!alive) {
      endless.breakT -= dt;
      if (!endless.pending && endless.wave > 0) {
        // wave cleared: corn shower (capped at wave 12 — a reward, not a farm)
        // + heart every third wave
        endless.pending = true;
        if (endless.wave <= 12) {
          for (let i = 0; i < 3; i++) {
            pickups.push({ type: 'corn', x: player.x - 60 + i * 60, y: player.y - 30, taken: false, bob: 0 });
          }
        }
        if (endless.wave % 3 === 0) {
          pickups.push({ type: 'heart', x: player.x + 120, y: player.y - 30, taken: false, bob: 0 });
        }
      }
      if (endless.breakT <= 0) {
        endless.pending = false;
        endless.breakT = 4;
        spawnWave();
      }
    }
  }

  function drawEndlessHud() {
    if (!endless.active || mode !== 'playing') return;
    ctx.save();
    ctx.font = '800 26px system-ui';
    ctx.textAlign = 'right';
    const label = endless.wave === 0 ? 'GET READY…' : 'WAVE ' + endless.wave;
    ctx.strokeStyle = 'rgba(15, 18, 35, 0.85)';
    ctx.lineWidth = 6;
    ctx.fillStyle = '#ffed4a';
    ctx.strokeText(label, viewW - 40, 152);
    ctx.fillText(label, viewW - 40, 152);
    const alive = enemies.filter((e) => !e.dead).length;
    if (endless.wave > 0) {
      ctx.font = '600 17px system-ui';
      ctx.fillStyle = '#ffe9a8';
      ctx.fillText(alive > 0 ? alive + ' attackers left' : 'wave clear — breathe', viewW - 40, 178);
    }
    // breather countdown: the few seconds between waves are the player's
    // chance to reposition, grab corn, and reload nerves — make them explicit
    if (endless.wave > 0 && alive === 0 && endless.breakT > 0 && !player.dead) {
      const nextWave = endless.wave + 1;
      const bossNext = nextWave % 5 === 0;
      const secs = Math.ceil(endless.breakT);
      const pulse = 1 + Math.sin(elapsed * 6) * 0.04;
      ctx.save();
      ctx.translate(viewW / 2, LOGICAL_H * 0.34);
      ctx.scale(pulse, pulse);
      ctx.textAlign = 'center';
      ctx.font = '800 25px system-ui';
      ctx.fillStyle = 'rgba(15, 18, 35, 0.78)';
      const bw = 420, bh = 96;
      ctx.beginPath();
      ctx.roundRect(-bw / 2, -bh / 2, bw, bh, 16);
      ctx.fill();
      ctx.fillStyle = '#8aff9a';
      ctx.font = '800 24px system-ui';
      ctx.fillText('WAVE ' + endless.wave + ' CLEARED!', 0, -16);
      ctx.fillStyle = bossNext ? '#ff6b4a' : '#ffed4a';
      ctx.font = '800 27px system-ui';
      ctx.fillText((bossNext ? '⚠ MECH INCOMING ⚠ ' : 'WAVE ' + nextWave + ' INCOMING') , 0, 14);
      ctx.fillStyle = '#ffe9a8';
      ctx.font = '700 22px system-ui';
      ctx.fillText(secs + '…', 0, 40);
      ctx.restore();
    }
    ctx.restore();
  }

  // floating warning when the player reaches the coop without finishing the mission
  function drawComboMeter() {
    if (mode !== 'playing' || combo < 2) return;
    ctx.save();
    ctx.font = '800 34px system-ui';
    ctx.textAlign = 'center';
    ctx.fillStyle = combo >= 4 ? '#ffbf00' : '#ffe9a8';
    ctx.strokeStyle = 'rgba(15, 18, 35, 0.85)';
    ctx.lineWidth = 6;
    const label = 'COMBO x' + combo;
    ctx.strokeText(label, viewW / 2, 168);
    ctx.fillText(label, viewW / 2, 168);
    // draining timer bar under the label
    ctx.fillStyle = 'rgba(15, 18, 35, 0.6)';
    ctx.fillRect(viewW / 2 - 70, 178, 140, 8);
    ctx.fillStyle = '#ffbf00';
    ctx.fillRect(viewW / 2 - 70, 178, 140 * (comboT / 4), 8);
    ctx.restore();
  }

  function drawCoopLockedHint() {
    if (!level || endless.active || kills >= level.killTarget) return;
    if (player.x + player.w < level.endX - 500) return;
    const sx = Math.min(level.endX - camX + 40, viewW - 270);
    const gy = 1240 - camY - 300 + Math.sin(elapsed * 3) * 8;
    ctx.save();
    ctx.font = '800 30px system-ui';
    ctx.textAlign = 'center';
    ctx.fillStyle = 'rgba(15, 18, 35, 0.8)';
    ctx.beginPath();
    ctx.roundRect(sx - 260, gy - 40, 520, 58, 14);
    ctx.fill();
    ctx.fillStyle = '#ffed4a';
    ctx.fillText(`Eliminate all enemies! ${kills}/${level.killTarget}`, sx, gy);
    // backtrack indicator: most missed enemies are behind a run-right player —
    // without this, hitting the locked coop means confused wandering
    const behind = enemies.filter((e) => !e.dead && e.x + e.w < player.x - 60).length;
    if (behind > 0) {
      const pulse = 0.7 + Math.sin(elapsed * 5) * 0.3;
      ctx.font = '800 26px system-ui';
      ctx.fillStyle = 'rgba(15, 18, 35, 0.8)';
      ctx.beginPath();
      ctx.roundRect(sx - 150, gy + 12, 300, 48, 12);
      ctx.fill();
      ctx.fillStyle = `rgba(255, 217, 26, ${pulse})`;
      ctx.fillText(`◀ ${behind} behind you`, sx, gy + 44);
    }
    ctx.restore();
  }

  function togglePause() {
    if (mode === 'playing') {
      mode = 'paused';
      document.body.classList.add('paused');
      const ps = document.getElementById('pauseStats');
      if (endless.active) {
        ps.style.display = '';
        ps.textContent = `Wave ${endless.wave} · Kills ${kills} · Best wave ${save.endlessBest || 0}`;
      } else {
        ps.style.display = 'none';
      }
      setOverlay(ui.pauseOverlay, true);
    } else if (mode === 'paused') {
      mode = 'playing';
      document.body.classList.remove('paused');
      setOverlay(ui.pauseOverlay, false);
    }
  }

  // ---------- armory ----------
  const armoryOverlay = document.getElementById('armoryOverlay');
  const weaponListEl = document.getElementById('weaponList');
  const armoryCornEl = document.getElementById('armoryCorn');

  function renderArmory() {
    armoryCornEl.innerHTML = `<img class="hud-img" src="assets/frames/prop0.png" alt="" style="width:22px;height:22px;vertical-align:-5px;margin-right:3px;" />` + save.corn;
    weaponListEl.innerHTML = '';
    for (const [key, w] of Object.entries(WEAPONS)) {
      const owned = save.weapons.includes(key);
      const equipped = save.equipped === key;
      const row = document.createElement('div');
      row.className = 'weapon-row' + (equipped ? ' equipped' : '');
      const info = document.createElement('div');
      info.style.flex = '1';
      const rawDps = w.beam ? w.dps : w.rate * w.damage * w.spread;
      const dps = rawDps.toFixed(1);
      const dpsFrac = Math.min(1, rawDps / 10.8);
      info.innerHTML = `<div class="w-name">${w.fullName}</div><div class="w-desc">${w.desc}</div>` +
        `<div class="w-stats">` +
        (w.beam
          ? `<span class="w-stat">CONTINUOUS BEAM</span><span class="w-stat">560 RANGE</span>`
          : `<span class="w-stat">DMG ${w.damage}</span><span class="w-stat">RATE ${w.rate}/s</span>`) +
        (!w.beam && w.spread > 1 ? `<span class="w-stat">×${w.spread} SHOT</span>` : '') +
        `<div class="w-dpsbar"><div class="w-dpsfill" style="width:${Math.round(dpsFrac * 100)}%"></div></div><span class="w-stat">DPS ${dps}</span></div>`;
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
          if (window.__eggCloud) window.__eggCloud.track('purchase', levelIndex, { weapon: key, cost: w.cost });
          renderArmory();
        });
      }
      const icon = document.createElement('img');
      icon.className = 'w-icon' + (key !== 'egg' ? ' tint-' + key : '');
      icon.src = 'assets/frames/prop6.png';
      icon.alt = '';
      row.appendChild(icon);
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
  let armoryReturn = 'select'; // where the armory was opened from
  function closeArmory() {
    clearOverlays();
    if (armoryReturn === 'pause') {
      setOverlay(ui.pauseOverlay, true);
    } else if (armoryReturn === 'complete') {
      setOverlay(ui.completeOverlay, true);
    } else if (armoryReturn === 'dead') {
      setOverlay(ui.deadOverlay, true);
    } else {
      showLevelSelect();
    }
  }
  document.getElementById('armoryBackButton').addEventListener('click', closeArmory);
  document.getElementById('armoryCloseX').addEventListener('click', closeArmory);
  document.getElementById('pauseArmoryButton').addEventListener('click', () => {
    armoryReturn = 'pause';
    clearOverlays();
    renderArmory();
    setOverlay(armoryOverlay, true);
  });
  document.getElementById('completeArmoryButton').addEventListener('click', () => {
    armoryReturn = 'complete';
    clearOverlays();
    renderArmory();
    setOverlay(armoryOverlay, true);
  });
  document.getElementById('deadArmoryButton').addEventListener('click', () => {
    armoryReturn = 'dead';
    clearOverlays();
    renderArmory();
    setOverlay(armoryOverlay, true);
  });
  // armory opened from level select returns to level select
  document.getElementById('armoryButton').addEventListener('click', () => { armoryReturn = 'select'; });

  // ---------- intro cutscene ----------
  const cutsceneOverlay = document.getElementById('cutsceneOverlay');
  const introVideo = document.getElementById('introVideo');
  let cutsceneAfter = null;

  function playCutscene(after) {
    cutsceneAfter = after;
    clearOverlays();
    setOverlay(cutsceneOverlay, true);
    introVideo.currentTime = 0;
    const p = introVideo.play();
    if (p && p.catch) p.catch(() => endCutscene()); // if playback is blocked, don't trap the player
  }

  function endCutscene() {
    introVideo.pause();
    setOverlay(cutsceneOverlay, false);
    const next = cutsceneAfter;
    cutsceneAfter = null;
    if (next === 'title') {
      mode = 'title';
      setOverlay(ui.titleOverlay, true);
    } else if (next === 'play') {
      startLevel(nextCampaignLevel());
    } else {
      showLevelSelect();
    }
  }

  introVideo.addEventListener('ended', endCutscene);
  document.getElementById('skipCutscene').addEventListener('click', endCutscene);
  cutsceneOverlay.addEventListener('click', (e) => {
    if (e.target === cutsceneOverlay || e.target === introVideo) endCutscene();
  });
  window.addEventListener('keydown', (e) => {
    if (cutsceneOverlay.classList.contains('visible') && (e.code === 'Space' || e.code === 'Enter' || e.code === 'Escape')) endCutscene();
  });

  // ---------- UI wiring ----------
  // highest unlocked level the player hasn't 1-starred yet — continuity for
  // returning players, zero friction for new ones
  function nextCampaignLevel() {
    for (let i = 0; i < LEVELS.length; i++) {
      if (i + 1 > save.unlockedLevel) return Math.max(0, save.unlockedLevel - 1);
      if (!(save.stars[i] > 0)) return i;
    }
    return Math.max(0, Math.min(LEVELS.length - 1, save.unlockedLevel - 1));
  }

  function playDirect() {
    audio.ensure();
    if (!save.introSeen) {
      save.introSeen = true;
      persistSave();
      playCutscene('play');
    } else {
      startLevel(nextCampaignLevel());
    }
  }

  document.getElementById('playButton').addEventListener('click', playDirect);
  document.getElementById('chooseLevelButton').addEventListener('click', () => { audio.ensure(); showLevelSelect(); });
  document.getElementById('introButton').addEventListener('click', () => { audio.ensure(); playCutscene('title'); });
  document.getElementById('levelBackButton').addEventListener('click', () => {
    mode = 'title';
    clearOverlays();
    setOverlay(ui.titleOverlay, true);
  });
  document.getElementById('pauseButton').addEventListener('click', togglePause);
  document.getElementById('resumeButton').addEventListener('click', togglePause);
  const muteButton = document.getElementById('muteButton');
  function syncMuteLabel() { muteButton.textContent = audio.muted ? 'Sound: Off' : 'Sound: On'; }
  syncMuteLabel();
  // settings overlay
  const settingsOverlay = document.getElementById('settingsOverlay');
  const howtoOverlay = document.getElementById('howtoOverlay');
  let overlayReturn = null; // 'pause' when opened mid-game
  function openSettings(from) {
    overlayReturn = from;
    document.getElementById('setBtnSize').value = save.settings.btnSize;
    document.getElementById('setBtnOpacity').value = save.settings.btnOpacity;
    document.getElementById('setLefty').checked = !!save.settings.lefty;
    document.getElementById('setShake').checked = save.settings.shake !== false;
    clearOverlays();
    setOverlay(settingsOverlay, true);
  }
  function closeSettings() {
    clearOverlays();
    if (overlayReturn === 'pause') setOverlay(ui.pauseOverlay, true);
    else if (overlayReturn === 'select') showLevelSelect();
    else { mode = 'title'; setOverlay(ui.titleOverlay, true); }
  }
  document.getElementById('settingsButton').addEventListener('click', () => openSettings('title'));
  document.getElementById('pauseSettingsButton').addEventListener('click', () => openSettings('pause'));
  document.getElementById('settingsCloseX').addEventListener('click', closeSettings);
  document.getElementById('setBtnSize').addEventListener('input', (e) => { save.settings.btnSize = +e.target.value; applySettings(); persistSave(); });
  document.getElementById('setBtnOpacity').addEventListener('input', (e) => { save.settings.btnOpacity = +e.target.value; applySettings(); persistSave(); });
  document.getElementById('setLefty').addEventListener('change', (e) => { save.settings.lefty = e.target.checked; applySettings(); persistSave(); });
  document.getElementById('setShake').addEventListener('change', (e) => { save.settings.shake = e.target.checked; persistSave(); });

  // how-to-play overlay
  function openHowto(from) {
    overlayReturn = from;
    clearOverlays();
    setOverlay(howtoOverlay, true);
  }
  document.getElementById('howtoButton').addEventListener('click', () => openHowto('title'));
  document.getElementById('pauseHowtoButton').addEventListener('click', () => openHowto('pause'));
  document.getElementById('howtoCloseX').addEventListener('click', closeSettings); // same return logic

  const titleMute = document.getElementById('titleMuteButton');
  function syncTitleMute() { if (titleMute) titleMute.innerHTML = audio.muted ? '&#128263;' : '&#128266;'; }
  if (titleMute) {
    titleMute.addEventListener('click', () => {
      audio.ensure();
      audio.muted = !audio.muted;
      localStorage.setItem('eggsecutioner-muted', audio.muted ? '1' : '0');
      syncMuteLabel();
      syncTitleMute();
    });
    syncTitleMute();
  }
  muteButton.addEventListener('click', () => {
    audio.muted = !audio.muted;
    localStorage.setItem('eggsecutioner-muted', audio.muted ? '1' : '0');
    syncTitleMute();
    syncMuteLabel();
  });
  document.getElementById('restartButton').addEventListener('click', () => startLevel(levelIndex));
  document.getElementById('quitButton').addEventListener('click', () => {
    clearOverlays();
    ui.hud.hidden = true;
    ui.touchControls.hidden = true;
    showLevelSelect();
  });
  document.getElementById('retryButton').addEventListener('click', () => { endless.active ? startEndless() : startLevel(levelIndex); });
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
    if (e.code === 'Escape') {
      const openOverlay = [armoryOverlay, document.getElementById('settingsOverlay'), document.getElementById('howtoOverlay')]
        .find((ov) => ov && ov.classList.contains('visible'));
      if (openOverlay) openOverlay.classList.remove('visible');
      else if (mode === 'playing' || mode === 'paused') togglePause();
    }
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && mode === 'playing') togglePause();
  });
  applySettings();
  if (IS_TOUCH) {
    ui.controlsHint.innerHTML = '<span class="glyph">◀▶</span> move · UP jump ×2 · FIRE shoot · WPN swap';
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
    if (hitStop > 0) {
      hitStop -= dt;
      render();
      return;
    }
    if (shakeT > 0) shakeT -= dt;
    accumulator += dt;
    while (accumulator >= STEP) {
      accumulator -= STEP;
      elapsed += STEP;
      comboT = Math.max(0, comboT - STEP);
      updateEndless(STEP);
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

  const vb = document.getElementById('versionBadge');
  if (vb) vb.textContent = 'v' + GAME_VERSION;

  // read-only debug/testing hook — lets automated tests observe state
  window.__egg = {
    start(i) { startLevel(i); },
    startEndless() { startEndless(); },
    warp(x) { if (player) { player.x = x; player.y = 900; player.vy = 0; } },
    heal() { if (player) player.hp = 100; },
    pressFire() { input.shootEdgeT = 0.25; input.shoot = true; setTimeout(() => { input.shoot = false; }, 60); },
    setFire(on) { input.shoot = !!on; if (on) input.shootEdgeT = 0.25; },
    setMove(dir) { input.left = dir < 0; input.right = dir > 0; },
    hop() { pressJump(); setTimeout(releaseJump, 180); },
    hurt(dmg) { if (player) damagePlayer(dmg || 999); },
    state() {
      return {
        mode, levelIndex, kills, killTarget: level ? level.killTarget : 0,
        endlessWave: endless.wave, endlessActive: endless.active,
        player: player ? { x: player.x, y: player.y, hp: player.hp, grounded: player.grounded, dead: player.dead, vx: player.vx, facing: player.facing, fireCooldown: player.fireCooldown } : null,
        bullets: bullets.map((b) => ({ x: Math.round(b.x), y: Math.round(b.y), vx: b.vx, vy: Math.round(b.vy) })),
        enemies: enemies.map((e) => ({ x: e.x, y: e.y, w: e.w, h: e.h, type: e.type, dead: e.dead, hp: e.hp, rstate: e.rstate, state: e.state })),
        weapon: save.equipped, beamOn: player ? !!player.beamOn : false,
        platforms: level ? level.platforms.map((p) => ({ x: p.x, y: p.y, w: p.w, h: p.h })) : [],
        endX: level ? level.endX : 0
      };
    }
  };

  // title screen backdrop: load level 1 silently for the scenery
  loadLevel(0);
  camX = 0;
  requestAnimationFrame(frame);
})();
