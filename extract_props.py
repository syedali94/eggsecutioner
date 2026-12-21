from PIL import Image
import numpy as np

def bands(proj, min_gap=12):
    """Find contiguous non-zero ranges in a 1D projection, separated by gaps >= min_gap."""
    idx = np.nonzero(proj)[0]
    if len(idx) == 0:
        return []
    out, start, prev = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - prev > min_gap:
            out.append((start, prev))
            start = i
        prev = i
    out.append((start, prev))
    return out

def extract(src, prefix, outdir='assets/frames', pad=6, thresh=80):
    im = Image.open(src).convert('RGBA')
    a = (np.array(im)[:, :, 3].astype(int) * (np.array(im)[:, :, 3] >= thresh)).astype(np.uint8)
    # also erase the noise from the actual pixels so specks don't render
    arr = np.array(im)
    arr[arr[:, :, 3] < thresh] = (0, 0, 0, 0)
    im = Image.fromarray(arr)
    items = []
    for y0, y1 in bands(a.sum(axis=1)):
        strip = a[y0:y1 + 1, :]
        for x0, x1 in bands(strip.sum(axis=0)):
            # tighten vertically within this column range
            col = a[y0:y1 + 1, x0:x1 + 1]
            ys = np.nonzero(col.sum(axis=1))[0]
            if len(ys) == 0:
                continue
            yy0, yy1 = y0 + ys[0], y0 + ys[-1]
            x0p = max(0, x0 - pad); y0p = max(0, yy0 - pad)
            x1p = min(im.width, x1 + 1 + pad); y1p = min(im.height, yy1 + 1 + pad)
            w, h = x1p - x0p, y1p - y0p
            if w < 30 or h < 30:
                continue
            items.append((y0p, x0p, x1p, y1p, w, h))
    items.sort()
    for n, (y0, x0, x1, y1, w, h) in enumerate(items):
        im.crop((x0, y0, x1, y1)).save(f'{outdir}/{prefix}{n}.png')
        print(f'{prefix}{n}', w, 'x', h, 'at', x0, y0)
    print(f'{prefix}: {len(items)} items')

extract('assets/src-boss.png', 'boss')
extract('assets/src-env.png', 'env')
extract('assets/src-props.png', 'prop')

# logo: single item, tight crop
im = Image.open('assets/logo.png').convert('RGBA')
bbox = im.getbbox()
im.crop(bbox).save('assets/logo-tight.png')
print('logo', bbox)
