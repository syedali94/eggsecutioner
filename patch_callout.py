import io

# --- CSS: kill the iOS long-press callout + make imgs non-interactive ---
css = io.open('style.css', encoding='utf-8').read()
old_css = """  user-select: none;
  -webkit-user-select: none;
  -webkit-tap-highlight-color: transparent;
}"""
new_css = """  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
  -webkit-tap-highlight-color: transparent;
}

img {
  -webkit-touch-callout: none;
  -webkit-user-select: none;
  user-select: none;
  pointer-events: none;
}"""
assert old_css in css
css = css.replace(old_css, new_css, 1)
io.open('style.css', 'w', encoding='utf-8').write(css)

# --- JS: document-level contextmenu suppression (Android fires it on long-press) ---
js = io.open('game.js', encoding='utf-8').read()
old_js = """  bindTouchButton('touchLeft', () => { input.left = true; }, () => { input.left = false; });"""
new_js = """  // long-pressing any image (the FIRE button's egg sprite especially) must never
  // pop the browser save-image/share sheet — suppress context menus game-wide
  document.addEventListener('contextmenu', (e) => e.preventDefault());
  document.addEventListener('dragstart', (e) => e.preventDefault());
  bindTouchButton('touchLeft', () => { input.left = true; }, () => { input.left = false; });"""
assert old_js in js
js = js.replace(old_js, new_js, 1)
io.open('game.js', 'w', encoding='utf-8').write(js)

# --- draggable=false on the fire button egg for older webkit ---
html = io.open('index.html', encoding='utf-8').read()
old_h = '<img class="cb-egg" src="assets/frames/prop6.png" alt="" />'
new_h = '<img class="cb-egg" src="assets/frames/prop6.png" alt="" draggable="false" />'
assert old_h in html
html = html.replace(old_h, new_h, 1)
io.open('index.html', 'w', encoding='utf-8').write(html)
print('OK callout fix in all three files')
