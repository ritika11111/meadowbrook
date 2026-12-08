# Cut the Figma sheet exports into game-ready sprites:
# beige background -> transparent, beige ground shadows -> soft dark translucent shadows.
import json, os, sys
from collections import deque
sys.path.insert(0, os.path.dirname(__file__))
from png import read_png, write_png
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEETS = os.path.join(ROOT, 'src', 'sheets'); OUT = os.path.join(ROOT, 'src', 'atlas'); os.makedirs(OUT, exist_ok=True)
BG = (232, 225, 204)
SHADOW = (38, 46, 24, 72)

def is_shadowish(p):
    r, g, b, a = p
    m = (r + g + b) / 3
    return max(r, g, b) - min(r, g, b) <= 34 and 176 <= m <= 224 and (r, g, b) != BG

def near_bg(p, d=26):
    return abs(p[0]-BG[0]) + abs(p[1]-BG[1]) + abs(p[2]-BG[2]) <= d

def process(name):
    w, h, px = read_png(os.path.join(SHEETS, name + '.png'))
    px = [list(p) for p in px]
    state = [0] * (w * h)  # 1 = background, 2 = shadow
    q = deque()
    for i, p in enumerate(px):
        if tuple(p[:3]) == BG: state[i] = 1; q.append(i)
    # anti-aliased fringe next to the background -> background
    changed = True
    while changed:
        changed = False
        for i, p in enumerate(px):
            if state[i] == 0 and near_bg(p):
                x, y = i % w, i // w
                for j in ((i-1) if x > 0 else -1, (i+1) if x < w-1 else -1, i-w, i+w):
                    if 0 <= j < w*h and state[j] == 1:
                        state[i] = 1; q.append(i); changed = True; break
    # flood shadows that touch the background
    while q:
        i = q.popleft(); x, y = i % w, i // w
        for j, ok in ((i-1, x > 0), (i+1, x < w-1), (i-w, y > 0), (i+w, y < h-1)):
            if ok and state[j] == 0 and is_shadowish(px[j]):
                state[j] = 2; q.append(j)
    out = []
    for i, p in enumerate(px):
        out.append((0, 0, 0, 0) if state[i] == 1 else SHADOW if state[i] == 2 else (p[0], p[1], p[2], 255))
    return w, h, out

def trim(w, px, box):
    x0, y0, x1, y1 = box
    xs = [x for x in range(x0, x1) for y in range(y0, y1) if px[y*w+x][3] > 0]
    ys = [y for y in range(y0, y1) for x in range(x0, x1) if px[y*w+x][3] > 0]
    return [min(xs), min(ys), max(xs)+1, max(ys)+1] if xs else box

table = json.load(open(os.path.join(ROOT, 'tools', 'sprites.json')))
final = {}
names = sorted(f[:-4] for f in os.listdir(SHEETS) if f.endswith('.png'))
for n in names:
    w, h, px = process(n)
    write_png(os.path.join(OUT, n + '.png'), w, h, px)
    for k, box in table.get(n, {}).items():
        # character frames keep their fixed boxes so animation doesn't jitter
        final[k] = [n] + (box if n == 'a4_people' else trim(w, px, box))
    print('processed', n)
# separately exported Figma layers (windmill sails/body, water wheel, mill, stream): already transparent,
# only their beige ground shadows need softening. Sprite boxes keep the full layer bounds.
PARTS = os.path.join(ROOT, 'src', 'parts')
for f in sorted(os.listdir(PARTS)):
    if not f.endswith('.png'): continue
    w, h, px = read_png(os.path.join(PARTS, f))
    state = [0] * (w * h); q = deque(i for i, p in enumerate(px) if p[3] == 0)
    for i in q: state[i] = 1
    while q:
        i = q.popleft(); x, y = i % w, i // w
        for j, ok in ((i-1, x > 0), (i+1, x < w-1), (i-w, y > 0), (i+w, y < h-1)):
            if ok and state[j] == 0 and px[j][3] == 255 and is_shadowish(px[j]) and f != 'wm_sails.png':
                state[j] = 2; q.append(j)
    out = [SHADOW if state[i] == 2 else tuple(p) for i, p in enumerate(px)]
    n = 'p_' + f[:-4]
    write_png(os.path.join(OUT, n + '.png'), w, h, out)
    final[f[:-4]] = [n, 0, 0, w, h]
    print('part', n)
json.dump(final, open(os.path.join(ROOT, 'src', 'atlas', 'sprites.json'), 'w'))

# contact sheet over grass, for checking
cells = list(final.items()); cw, chh, cols = 340, 470, 8
W = cw * cols; H = chh * ((len(cells) + cols - 1) // cols)
sheet = [(134, 171, 89, 255)] * (W * H)
cache = {}
for idx, (k, (n, x0, y0, x1, y1)) in enumerate(cells):
    if n not in cache: cache[n] = read_png(os.path.join(OUT, n + '.png'))
    w, h, px = cache[n]
    ox, oy = (idx % cols) * cw + 6, (idx // cols) * chh + 6
    for y in range(y0, y1):
        for x in range(x0, x1):
            s = px[y*w+x]
            if s[3] == 0: continue
            X, Y = ox + x - x0, oy + y - y0
            if X >= W or Y >= H: continue
            d = sheet[Y*W+X]; a = s[3] / 255
            sheet[Y*W+X] = (int(s[0]*a + d[0]*(1-a)), int(s[1]*a + d[1]*(1-a)), int(s[2]*a + d[2]*(1-a)), 255)
write_png(os.path.join(ROOT, 'tools', 'contact.png'), W, H, sheet)
print('sprites', len(final))
