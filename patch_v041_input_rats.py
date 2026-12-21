import io

src = io.open('game.js', encoding='utf-8').read()

# ---- 1. input focus-loss fix: blur/visibilitychange releases all held inputs ----
old = """  window.addEventListener('keyup', (e) => {
    const action = KEYMAP[e.code];
    if (!action) return;
    if (action === 'jump') releaseJump();
    else input[action] = false;
  });"""
new = """  window.addEventListener('keyup', (e) => {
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
  document.addEventListener('visibilitychange', () => { if (document.hidden) clearAllInputs(); });"""
assert src.count(old) == 1, 'keyup anchor'
src = src.replace(old, new)

# ---- 2. rat rebalance: burst charge with wind-up telegraph + recovery window ----
old = """    if (def.type === 'rat') {
      return Object.assign(base, { w: 80, h: 60, hp: Math.ceil(2 * scaling.hpMul), speed: 140, chargeSpeed: 460, damage: Math.round(12 * scaling.dmgMul), recoil: 0 });
    }"""
new = """    if (def.type === 'rat') {
      return Object.assign(base, { w: 80, h: 60, hp: Math.ceil(2 * scaling.hpMul), speed: 140, chargeSpeed: 640, damage: Math.round(12 * scaling.dmgMul), recoil: 0, rstate: 'patrol', rtimer: 0 });
    }"""
assert src.count(old) == 1, 'rat def'
src = src.replace(old, new)

old = """    } else if (e.type === 'rat') {
      const playerNear = Math.abs(dx) < 600 && enemyOnSameBand(e) && !player.dead;
      if (playerNear) {
        e.vx = Math.sign(dx) * e.chargeSpeed;
        // hop over hay bales / low walls blocking the charge
        e.blockedT = Math.abs(e.vx) > 50 && Math.abs(e.x - (e.lastX || e.x)) < 0.5 ? (e.blockedT || 0) + dt : 0;
        if (e.blockedT > 0.25 && e.grounded) {
          e.vy = -1150;
          e.blockedT = 0;
        }
      } else {
        e.vx = e.dir * e.speed;
        if (e.x < e.patrol[0]) { e.dir = 1; }
        if (e.x + e.w > e.patrol[1]) { e.dir = -1; }
      }
    } else {"""
new = """    } else if (e.type === 'rat') {
      // burst-charge cycle: wind-up telegraph -> fast burst (outruns the player)
      // -> tired recovery window. Dangerous in bursts, escapable overall.
      const playerNear = Math.abs(dx) < 600 && enemyOnSameBand(e) && !player.dead;
      if (!playerNear) {
        e.rstate = 'patrol';
        e.vx = e.dir * e.speed;
        if (e.x < e.patrol[0]) { e.dir = 1; }
        if (e.x + e.w > e.patrol[1]) { e.dir = -1; }
      } else if (e.rstate === 'patrol') {
        e.rstate = 'windup';
        e.rtimer = 0.45;
        e.vx = 0;
      } else if (e.rstate === 'windup') {
        e.rtimer -= dt;
        e.vx = 0;
        e.dir = dx > 0 ? 1 : -1;
        if (e.rtimer <= 0) { e.rstate = 'charge'; e.rtimer = 1.1; }
      } else if (e.rstate === 'charge') {
        e.rtimer -= dt;
        e.vx = Math.sign(dx) * e.chargeSpeed;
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
        e.vx = Math.sign(dx) * e.speed * 0.5;
        if (e.rtimer <= 0) { e.rstate = 'windup'; e.rtimer = 0.45; }
      }
    } else {"""
assert src.count(old) == 1, 'rat behavior'
src = src.replace(old, new)

# ---- 3. windup telegraph visual: shake jitter at draw time ----
# find the rat draw call — look for where enemies are drawn with their frames
import re
m = re.search(r"(function drawEnemy[\s\S]{0,2000}?e\.hitFlash)", src)
# simpler: inject shake into the enemy draw x at the top of the enemy drawing block
old = "    for (const e of enemies) {\n      if (e.dead && e.y > level.height + 400) continue;"
if src.count(old) == 1:
    new = """    for (const e of enemies) {
      // wind-up telegraph: rats shake in place before bursting
      if (e.type === 'rat' && e.rstate === 'windup' && !e.dead) {
        e.drawShakeX = (Math.random() - 0.5) * 6;
      } else e.drawShakeX = 0;
      if (e.dead && e.y > level.height + 400) continue;"""
    src = src.replace(old, new)
    print('telegraph hook injected at loop head')
else:
    print('WARN: enemy loop head not found — telegraph visual skipped')

io.open('game.js', 'w', encoding='utf-8').write(src)
print('patched input + rats')
