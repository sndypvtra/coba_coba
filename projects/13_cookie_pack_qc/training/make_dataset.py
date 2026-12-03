"""Builds the YOLO dataset from the hand-labelled keyframes: originals plus variants with the bed sheet
replaced by other surfaces, rotated by 90/180/270 degrees, and colour-shifted."""
import sys, json, random, shutil, cv2, numpy as np
from pathlib import Path
frames, labels, out = Path(sys.argv[1]), json.load(open(sys.argv[2]))["frames"], Path(sys.argv[3])
CLASSES = ["box_open", "box_closed", "hand"]
rng = random.Random(7); nrng = np.random.default_rng(7)
if out.exists(): shutil.rmtree(out)
for s in ("train", "val"):
    (out / "images" / s).mkdir(parents=True); (out / "labels" / s).mkdir(parents=True)
keys = sorted(labels, key=int)
val = set(keys[3::7])                      # one keyframe in seven held out, with all its variants

def boxes(a):
    b = []
    if "tray" in a: b.append((0, a["tray"]))
    if "closed" in a: b.append((1, a["closed"]))
    for h in a.get("hands", []): b.append((2, h))
    return b

def surface(h, w):
    kind = rng.choice(["solid", "wood", "noise", "gradient", "dark"])
    if kind == "solid":
        c = np.array([rng.randint(60, 235) for _ in range(3)], np.uint8); img = np.full((h, w, 3), c, np.uint8)
    elif kind == "dark":
        c = np.array([rng.randint(15, 70) for _ in range(3)], np.uint8); img = np.full((h, w, 3), c, np.uint8)
    elif kind == "gradient":
        a = np.array([rng.randint(40, 230) for _ in range(3)], np.float32); b = np.array([rng.randint(40, 230) for _ in range(3)], np.float32)
        t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]; img = (a * (1 - t) + b * t).repeat(w, 1).astype(np.uint8)
    elif kind == "wood":
        base = np.array([rng.randint(40, 90), rng.randint(80, 140), rng.randint(130, 200)], np.float32)
        y = np.arange(h, dtype=np.float32)[:, None]; x = np.arange(w, dtype=np.float32)[None, :]
        grain = (np.sin(y / rng.uniform(4, 12) + np.sin(x / rng.uniform(40, 120)) * 3) * 0.5 + 0.5)[..., None]
        img = np.clip(base * (0.75 + 0.35 * grain), 0, 255).astype(np.uint8)
    else:
        c = np.array([rng.randint(80, 220) for _ in range(3)], np.float32)
        img = np.clip(c + nrng.normal(0, 18, (h, w, 3)), 0, 255).astype(np.uint8)
        img = cv2.GaussianBlur(img, (0, 0), 3)
    return img

def sheet_mask(im):
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 1] < 22) & (hsv[..., 2] > 120)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)          # only the big sheet areas, not white print on the box
    keep = np.zeros_like(m)
    for j in range(1, n):
        if st[j, 4] > 4000: keep[lab == j] = 1
    return cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 2)[..., None]

def rot(im, bs, k):
    h, w = im.shape[:2]
    out = []
    for c, (x1, y1, x2, y2) in bs:
        if k == 0: nb = (x1, y1, x2, y2)
        elif k == 1: nb = (h - y2, x1, h - y1, x2)                  # 90 clockwise
        elif k == 2: nb = (w - x2, h - y2, w - x1, h - y1)
        else: nb = (y1, w - x2, y2, w - x1)                          # 270 clockwise
        out.append((c, nb))
    im = np.ascontiguousarray(np.rot90(im, -k)) if k else im
    return im, out

def write(split, name, im, bs):
    h, w = im.shape[:2]
    cv2.imwrite(str(out / "images" / split / f"{name}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
    with open(out / "labels" / split / f"{name}.txt", "w") as f:
        for c, (x1, y1, x2, y2) in bs:
            x1, x2 = max(0, x1), min(w, x2); y1, y2 = max(0, y1), min(h, y2)
            f.write(f"{c} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}\n")

n = 0
for key in keys:
    a = labels[key]; im = cv2.imread(str(frames / f"f_{int(key):04d}.jpg")); bs = boxes(a)
    split = "val" if key in val else "train"
    write(split, f"k{int(key):04d}_orig", im, bs); n += 1
    m = sheet_mask(im)
    for v in range(7):
        img = im.astype(np.float32)
        if v != 6:                                                  # one variant keeps the sheet
            img = img * (1 - m) + surface(*im.shape[:2]).astype(np.float32) * m
        hsv = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[..., 0] = (hsv[..., 0] + rng.uniform(-4, 4)) % 180
        hsv[..., 1] *= rng.uniform(0.8, 1.2); hsv[..., 2] *= rng.uniform(0.7, 1.15)
        img = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)
        k = [0, 1, 2, 3, 0, 1, 0][v]
        img, nb = rot(img, bs, k)
        write(split, f"k{int(key):04d}_v{v}", img, nb); n += 1
(out / "data.yaml").write_text(f"path: {out}\ntrain: images/train\nval: images/val\nnames:\n" + "".join(f"  {i}: {c}\n" for i, c in enumerate(CLASSES)))
print("images", n, "val keyframes", sorted(val, key=int))
