"""Slice sprite sheets into individual animation frames.

Grid-slices each sheet, trims each cell to its content bounding box,
and saves frames as assets/frames/<name>-r<row>c<col>.png
"""
from PIL import Image
import os

SPECS = {
    'rat':     ('assets/src-rat.png',     3, 2),
    'crow':    ('assets/src-crow.png',    3, 2),
    'fox':     ('assets/src-fox.png',     4, 2),
    'chicken': ('assets/src-chicken.png', 4, 3),
}

PAD = 6  # px padding kept around trimmed content

os.makedirs('assets/frames', exist_ok=True)

for name, (path, cols, rows) in SPECS.items():
    sheet = Image.open(path).convert('RGBA')
    cw, ch = sheet.width // cols, sheet.height // rows
    inventory = []
    for r in range(rows):
        for c in range(cols):
            cell = sheet.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
            bbox = cell.getbbox()
            if bbox is None:
                inventory.append((r, c, 'EMPTY'))
                continue
            # skip cells that are nearly empty (grid fragments)
            x0, y0, x1, y1 = bbox
            if (x1 - x0) < 30 or (y1 - y0) < 30:
                inventory.append((r, c, 'tiny-skip'))
                continue
            x0 = max(0, x0 - PAD); y0 = max(0, y0 - PAD)
            x1 = min(cw, x1 + PAD); y1 = min(ch, y1 + PAD)
            frame = cell.crop((x0, y0, x1, y1))
            out = f'assets/frames/{name}-r{r}c{c}.png'
            frame.save(out)
            inventory.append((r, c, f'{frame.width}x{frame.height}'))
    print(name, inventory)
print('done')
