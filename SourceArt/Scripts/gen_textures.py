"""
PRESENCE - Procedural PBR texture generator.
Produces BaseColor (sRGB), Normal (DirectX / UE convention) and ORH (R=AO, G=Roughness, B=Height) maps.
All maps are seamlessly tileable.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

OUT = r"D:\Unreal\Presence\SourceArt\Textures"
os.makedirs(OUT, exist_ok=True)
N = 1024


# ----------------------------------------------------------------- helpers
def fft_noise(n, beta, seed, aniso=(1.0, 1.0)):
    r = np.random.default_rng(seed)
    w = r.standard_normal((n, n))
    F = np.fft.fft2(w)
    fy = np.fft.fftfreq(n)[:, None] * aniso[1]
    fx = np.fft.fftfreq(n)[None, :] * aniso[0]
    f = np.sqrt(fx ** 2 + fy ** 2)
    f[0, 0] = 1.0
    F *= 1.0 / (f ** beta)
    F[0, 0] = 0.0
    out = np.real(np.fft.ifft2(F))
    out = (out - out.min()) / (out.max() - out.min() + 1e-9)
    return out


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def blur_wrap(x, s):
    return ndimage.gaussian_filter(x, s, mode="wrap")


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    nx = -dx * strength
    ny = -dy * strength  # DirectX (UE) green convention
    nz = np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / l, ny / l, nz / l], axis=-1) * 0.5 + 0.5


def ao_from_height(h, radius, strength):
    cav = blur_wrap(h, radius) - h
    return np.clip(1.0 - np.clip(cav, 0, None) * strength, 0.0, 1.0)


def save_rgb(name, rgb):
    img = (np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(img, "RGB").save(os.path.join(OUT, name))


def save_set(prefix, base, h, rough, normal_strength, ao_radius=3, ao_strength=6.0, ao_extra=None):
    save_rgb(f"T_{prefix}_BC.png", base)
    save_rgb(f"T_{prefix}_N.png", normal_from_height(h, normal_strength))
    ao = ao_from_height(h, ao_radius, ao_strength)
    if ao_extra is not None:
        ao = ao * ao_extra
    orh = np.stack([ao, np.clip(rough, 0.02, 1.0), np.clip(h, 0, 1)], axis=-1)
    save_rgb(f"T_{prefix}_ORH.png", orh)
    print("saved", prefix)


def colorize(t, c0, c1):
    c0 = np.array(c0)[None, None, :]
    c1 = np.array(c1)[None, None, :]
    return c0 + (c1 - c0) * t[..., None]


def draw_cracks(n, count, seed, width=2, length=(40, 160)):
    r = np.random.default_rng(seed)
    img = Image.new("L", (n * 3, n * 3), 0)
    d = ImageDraw.Draw(img)
    for _ in range(count):
        x, y = r.uniform(0, n), r.uniform(0, n)
        ang = r.uniform(0, 2 * np.pi)
        pts = [(x, y)]
        for _ in range(int(r.uniform(*length) / 6)):
            ang += r.normal(0, 0.45)
            x += np.cos(ang) * 6
            y += np.sin(ang) * 6
            pts.append((x, y))
        for ox in (0, n, 2 * n):
            for oy in (0, n, 2 * n):
                d.line([(px + ox, py + oy) for px, py in pts], fill=255, width=width)
    a = np.asarray(img, dtype=np.float32) / 255.0
    a = a[n:2 * n, n:2 * n] + a[0:n, 0:n] * 0 
    # fold the 3x3 canvas back into one tile so cracks wrap seamlessly
    big = np.asarray(img, dtype=np.float32) / 255.0
    tile = np.zeros((n, n), np.float32)
    for i in range(3):
        for j in range(3):
            tile = np.maximum(tile, big[i * n:(i + 1) * n, j * n:(j + 1) * n])
    return blur_wrap(tile, 0.7)


# ----------------------------------------------------------------- 1. stained plaster wall (dark aged horror apartment)
def plaster_wall():
    grain = fft_noise(N, 0.6, 11)
    mid = fft_noise(N, 1.6, 12)
    low = fft_noise(N, 2.3, 13)
    stain = fft_noise(N, 2.5, 14)
    drip = fft_noise(N, 1.7, 15, aniso=(1.0, 14.0))
    cracks = draw_cracks(N, 10, 16, width=2)

    base = colorize(low, (0.28, 0.25, 0.20), (0.40, 0.36, 0.29))
    base *= (0.94 + 0.12 * (grain - 0.5))[..., None]
    sm = smoothstep(0.54, 0.78, stain)
    ring = np.exp(-((stain - 0.56) / 0.032) ** 2) * (0.5 + 0.5 * grain)
    base = lerp(base, base * np.array([0.62, 0.54, 0.42]), sm[..., None] * 0.62)
    base = lerp(base, base * np.array([0.68, 0.58, 0.46]), (ring * 0.32)[..., None])
    dm = smoothstep(0.58, 0.82, drip) * smoothstep(0.2, 0.7, low)
    base = lerp(base, base * np.array([0.55, 0.48, 0.38]), dm[..., None] * 0.55)
    base *= (1.0 - cracks * 0.55)[..., None]

    h = 0.55 + 0.10 * (grain - 0.5) + 0.08 * (mid - 0.5) - cracks * 0.45 - ring * 0.03
    rough = 0.90 + 0.06 * (grain - 0.5) - sm * 0.05
    save_set("PlasterWall", base, h, rough, normal_strength=6.5)


# ----------------------------------------------------------------- 2. stained ceiling (dark damp water damage)
def ceiling_stained():
    grain = fft_noise(N, 0.6, 21)
    low = fft_noise(N, 2.2, 22)
    stain = fft_noise(N, 2.7, 23)
    stain2 = fft_noise(N, 2.6, 24)
    cracks = draw_cracks(N, 6, 25, width=1)

    base = colorize(low, (0.34, 0.31, 0.26), (0.44, 0.41, 0.35))
    base *= (0.95 + 0.10 * (grain - 0.5))[..., None]
    for st, thr, k in ((stain, 0.55, 0.75), (stain2, 0.63, 0.55)):
        sm = smoothstep(thr, thr + 0.12, st)
        ring = np.exp(-((st - thr) / 0.025) ** 2)
        base = lerp(base, base * np.array([0.52, 0.42, 0.28]), sm[..., None] * k)
        base = lerp(base, np.array([0.18, 0.13, 0.08]), (ring * 0.40)[..., None])
    base *= (1.0 - cracks * 0.45)[..., None]
    h = 0.55 + 0.08 * (grain - 0.5) - cracks * 0.3
    rough = 0.92 + 0.05 * (grain - 0.5)
    save_set("CeilingStained", base, h, rough, normal_strength=4.0)


# ----------------------------------------------------------------- 3. herringbone parquet
def parquet_herringbone():
    k = 4          # plank length / width ratio
    w = 32         # plank width in pixels
    P = N // w     # lattice period in plank units (32)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float64)
    X = (xx + 0.5) / w
    Y = (yy + 0.5) / w
    m = np.floor(Y)
    d = X - m
    band = np.floor(d / (2 * k))
    t = d - band * 2 * k
    is_h = t < k

    # horizontal plank: origin (m + 2k*band, m)
    h_ox = np.mod(m + 2 * k * band, P)
    h_oy = np.mod(m, P)
    h_u = t
    h_v = Y - m
    # vertical plank: column c, n = c - k - 2k*band - m?? use absolute definition
    c = np.floor(X)
    n_ = c - k - 2 * k * band  # relative to band, includes row via t
    # vertical plank spans rows [n-k+1, n] in the frame where row index equals plank-diagonal
    # Recompute using diagonal frame: rows relative shift equals m - (t - k) offset
    tv = t - k  # 0..k within vertical block
    n_rel = m + np.floor(tv)  # vertical plank index along the diagonal
    v_top = n_rel - k + 1
    v_u = Y - v_top
    v_v = X - c
    v_ox = np.mod(c, P)
    v_oy = np.mod(v_top, P)

    pid = np.where(is_h, (h_ox * P + h_oy), P * P + (v_ox * P + v_oy)).astype(np.int64)
    u = np.where(is_h, h_u, v_u)          # along length 0..k
    v = np.where(is_h, h_v, v_v)          # across width 0..1

    r = np.random.default_rng(31)
    tint = r.uniform(0.82, 1.15, 2 * P * P)
    hue = r.uniform(-0.04, 0.04, 2 * P * P)
    hj = r.uniform(-0.02, 0.02, 2 * P * P)
    offx = r.integers(0, N, 2 * P * P)
    offy = r.integers(0, N, 2 * P * P)

    gh = fft_noise(N, 1.4, 32, aniso=(16.0, 1.0))   # streaks along X
    gv = fft_noise(N, 1.4, 33, aniso=(1.0, 16.0))   # streaks along Y
    fine = fft_noise(N, 0.7, 34)
    wear = fft_noise(N, 2.2, 35)

    sx = (xx.astype(np.int64) + offx[pid]) % N
    sy = (yy.astype(np.int64) + offy[pid]) % N
    warp = np.where(is_h, gh[sy, sx], gv[sy, sx])
    across_world = np.where(is_h, yy + offy[pid], xx + offx[pid])
    rings = 0.5 + 0.5 * np.sin(2 * np.pi * (across_world / 9.0 + warp * 4.0))
    rings = rings ** 2.2

    c_dark = np.array([0.13, 0.065, 0.032])
    c_light = np.array([0.26, 0.14, 0.07])
    tt = np.clip(0.45 + 0.35 * (warp - 0.5) + 0.25 * rings, 0, 1)
    base = colorize(tt, c_dark, c_light)
    base *= tint[pid][..., None]
    base[..., 0] *= (1 + hue[pid])
    base[..., 2] *= (1 - hue[pid])
    base *= (0.94 + 0.12 * (fine - 0.5))[..., None]
    base = lerp(base, base * 0.78, (smoothstep(0.60, 0.9, wear) * 0.45)[..., None])

    edge_v = np.minimum(v, 1 - v)               # in plank widths
    edge_u = np.minimum(u, k - u)
    gap = np.maximum(1 - smoothstep(0.0, 0.05, edge_v), 1 - smoothstep(0.0, 0.03, edge_u))
    bevel = smoothstep(0.0, 0.12, edge_v) * smoothstep(0.0, 0.08, edge_u)
    base *= (1 - gap * 0.85)[..., None]

    h = 0.55 + hj[pid] + 0.05 * bevel + 0.015 * (rings - 0.5) - gap * 0.40
    h = np.clip(h, 0, 1)
    rough = 0.52 + 0.14 * (fine - 0.5) + gap * 0.35 + smoothstep(0.6, 0.9, wear) * 0.22
    save_set("ParquetHerringbone", base, h, rough, normal_strength=3.5, ao_radius=2, ao_strength=3.5)


# ----------------------------------------------------------------- 4. wood door veneer (dark aged oak)
def wood_door():
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float64)
    warp = fft_noise(N, 1.8, 41, aniso=(1.0, 10.0))
    warp2 = fft_noise(N, 1.2, 42, aniso=(1.0, 6.0))
    fine = fft_noise(N, 0.8, 43, aniso=(1.0, 8.0))
    rings = 0.5 + 0.5 * np.sin(2 * np.pi * (xx / 38.0 + warp * 6.0 + warp2 * 1.5))
    rings = rings ** 1.6
    tt = np.clip(0.35 + 0.45 * rings + 0.25 * (fine - 0.5), 0, 1)
    base = colorize(tt, (0.12, 0.06, 0.03), (0.24, 0.125, 0.06))
    h = 0.5 + 0.05 * (rings - 0.5) + 0.04 * (fine - 0.5)
    rough = 0.58 + 0.14 * (fine - 0.5) + 0.08 * rings
    save_set("WoodDoor", base, h, rough, normal_strength=4.5)


# ----------------------------------------------------------------- 5. concrete (stairs / landing)
def concrete():
    grain = fft_noise(N, 0.5, 51)
    mid = fft_noise(N, 1.5, 52)
    low = fft_noise(N, 2.3, 53)
    stain = fft_noise(N, 2.4, 54)
    r = np.random.default_rng(55)
    pits = np.zeros((N, N))
    ix = r.integers(0, N, 2600)
    iy = r.integers(0, N, 2600)
    pits[iy, ix] = r.uniform(0.4, 1.0, 2600)
    pits = blur_wrap(pits, 1.2)
    pits = pits / pits.max()
    base = colorize(low, (0.47, 0.45, 0.42), (0.62, 0.60, 0.56))
    base *= (0.92 + 0.16 * (grain - 0.5))[..., None]
    base = lerp(base, base * np.array([0.80, 0.76, 0.68]), (smoothstep(0.6, 0.8, stain) * 0.6)[..., None])
    base *= (1 - pits * 0.6)[..., None]
    h = 0.55 + 0.12 * (grain - 0.5) + 0.12 * (mid - 0.5) - pits * 0.35
    rough = 0.88 + 0.06 * (grain - 0.5)
    save_set("Concrete", base, h, rough, normal_strength=6.0)


# ----------------------------------------------------------------- 6. ceramic tiles
def ceramic_tile():
    tiles = 4
    ts = N // tiles
    grout = 7
    yy, xx = np.mgrid[0:N, 0:N]
    lx = xx % ts
    ly = yy % ts
    tid = (yy // ts) * tiles + (xx // ts)
    edge = np.minimum(np.minimum(lx, ts - 1 - lx), np.minimum(ly, ts - 1 - ly)).astype(np.float64)
    is_grout = edge < grout * 0.5
    bevel = smoothstep(grout * 0.5, grout * 0.5 + 9, edge)
    r = np.random.default_rng(61)
    tv = r.uniform(0.95, 1.03, tiles * tiles)
    grain = fft_noise(N, 0.8, 62)
    dirt = fft_noise(N, 2.2, 63)
    base = np.ones((N, N, 3)) * np.array([0.46, 0.47, 0.45])
    base *= tv[tid][..., None]
    base *= (0.97 + 0.06 * (grain - 0.5))[..., None]
    gcol = colorize(dirt, (0.14, 0.13, 0.12), (0.22, 0.21, 0.19))
    base = np.where(is_grout[..., None], gcol, base)
    base = lerp(base, base * np.array([0.65, 0.62, 0.52]), (smoothstep(0.55, 0.85, dirt) * 0.55)[..., None])
    h = np.where(is_grout, 0.15 + 0.05 * grain, 0.55 + 0.20 * bevel)
    rough = np.where(is_grout, 0.92, 0.32 + 0.12 * grain + smoothstep(0.55, 0.85, dirt) * 0.25)
    save_set("CeramicTile", base, h, rough, normal_strength=4.5, ao_radius=3, ao_strength=3.5)


# ----------------------------------------------------------------- 7. exterior facade plaster
def facade():
    grain = fft_noise(N, 0.6, 71)
    low = fft_noise(N, 2.3, 72)
    streak = fft_noise(N, 1.6, 73, aniso=(1.0, 20.0))
    blot = fft_noise(N, 2.6, 74)
    base = colorize(low, (0.58, 0.50, 0.44), (0.74, 0.66, 0.58))
    base *= (0.95 + 0.1 * (grain - 0.5))[..., None]
    base = lerp(base, base * 0.68, (smoothstep(0.55, 0.85, streak) * 0.6)[..., None])
    base = lerp(base, base * np.array([0.78, 0.76, 0.72]), (smoothstep(0.62, 0.8, blot) * 0.5)[..., None])
    h = 0.5 + 0.14 * (grain - 0.5)
    rough = 0.9 + 0.05 * (grain - 0.5)
    save_set("Facade", base, h, rough, normal_strength=7.0)


# ----------------------------------------------------------------- 8. fabric weave
def fabric():
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float64)
    p = 8.0
    warpw = np.sin(2 * np.pi * xx / p) * 0.5 + 0.5
    weft = np.sin(2 * np.pi * yy / p) * 0.5 + 0.5
    checker = ((np.floor(xx / p) + np.floor(yy / p)) % 2).astype(np.float64)
    weave = lerp(warpw, weft, checker)
    fuzz = fft_noise(N, 0.6, 81)
    low = fft_noise(N, 2.0, 82)
    base = np.ones((N, N, 3)) * (0.78 + 0.08 * (weave - 0.5) + 0.06 * (low - 0.5))[..., None]
    h = 0.5 + 0.25 * (weave - 0.5) + 0.05 * (fuzz - 0.5)
    rough = 0.92 + 0.05 * (fuzz - 0.5)
    save_set("Fabric", base, h, rough, normal_strength=3.0)


# ----------------------------------------------------------------- 9. asphalt
def asphalt():
    grain = fft_noise(N, 0.3, 91)
    low = fft_noise(N, 2.2, 92)
    wet = fft_noise(N, 2.5, 93)
    r = np.random.default_rng(94)
    spk = np.zeros((N, N))
    ix = r.integers(0, N, 9000)
    iy = r.integers(0, N, 9000)
    spk[iy, ix] = 1
    spk = blur_wrap(spk, 0.8)
    spk /= spk.max()
    base = colorize(low, (0.07, 0.07, 0.075), (0.15, 0.15, 0.155))
    base *= (0.85 + 0.3 * (grain - 0.5))[..., None]
    base += spk[..., None] * 0.12
    wm = smoothstep(0.6, 0.72, wet)
    base *= (1 - wm * 0.35)[..., None]
    h = 0.5 + 0.2 * (grain - 0.5) + spk * 0.15 - wm * 0.08
    rough = 0.82 - wm * 0.62 + 0.08 * (grain - 0.5)
    save_set("Asphalt", base, h, rough, normal_strength=5.0)


# ----------------------------------------------------------------- 10. skin (for the head)
def skin():
    low = fft_noise(N, 2.0, 101)
    pores = fft_noise(N, 0.2, 102)
    veins = fft_noise(N, 1.6, 103)
    vein_lines = np.exp(-((veins - 0.5) / 0.012) ** 2)
    base = colorize(low, (0.62, 0.55, 0.50), (0.74, 0.67, 0.62))
    base = lerp(base, np.array([0.40, 0.42, 0.52]), (vein_lines * 0.28)[..., None])
    base *= (0.96 + 0.06 * (pores - 0.5))[..., None]
    h = 0.5 + 0.06 * (pores - 0.5) - vein_lines * 0.02
    rough = 0.55 + 0.12 * (pores - 0.5)
    save_set("Skin", base, h, rough, normal_strength=2.5)


# ----------------------------------------------------------------- 11. hair strands
def hair():
    strands = fft_noise(N, 1.0, 111, aniso=(1.0, 30.0))
    clumps = fft_noise(N, 1.8, 112, aniso=(1.0, 8.0))
    t = np.clip(strands * 0.7 + clumps * 0.3, 0, 1)
    base = colorize(t, (0.015, 0.012, 0.010), (0.07, 0.055, 0.045))
    h = 0.5 + 0.35 * (strands - 0.5)
    rough = 0.45 + 0.2 * (1 - strands)
    save_set("Hair", base, h, rough, normal_strength=6.0)


# ----------------------------------------------------------------- 12. kilim rug
def kilim():
    n = N
    img = Image.new("RGB", (n, n), (120, 24, 22))
    d = ImageDraw.Draw(img)
    navy, cream, ochre, red, dark = (24, 30, 58), (222, 205, 170), (186, 128, 42), (140, 28, 24), (40, 18, 14)
    d.rectangle([0, 0, n, n], outline=navy, width=70)
    d.rectangle([70, 70, n - 70, n - 70], outline=cream, width=16)
    d.rectangle([86, 86, n - 86, n - 86], outline=ochre, width=10)
    cx = cy = n // 2
    for s, col in ((380, navy), (300, cream), (230, red), (160, ochre), (90, navy), (40, cream)):
        d.polygon([(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy)], fill=col)
    for i in range(10):
        x = 150 + i * 80
        for y0 in (125, n - 125):
            d.polygon([(x, y0 - 20), (x + 20, y0), (x, y0 + 20), (x - 20, y0)], fill=ochre if i % 2 else cream)
    arr = np.asarray(img, dtype=np.float64) / 255.0
    fibre = fft_noise(n, 0.6, 121)
    wear = fft_noise(n, 2.2, 122)
    arr *= (0.88 + 0.18 * (fibre - 0.5))[..., None]
    arr = lerp(arr, arr * 0.8 + 0.06, (smoothstep(0.6, 0.85, wear) * 0.5)[..., None])
    h = 0.5 + 0.3 * (fibre - 0.5)
    rough = np.full((n, n), 0.95)
    save_set("Kilim", arr, h, rough, normal_strength=3.0)


# ----------------------------------------------------------------- 13. night facade with lit windows (distant buildings)
def night_windows():
    n = N
    cols, rows = 8, 8
    cw, rh = n // cols, n // rows
    r = np.random.default_rng(131)
    base = np.zeros((n, n, 3))
    emis = np.zeros((n, n, 3))
    fac = facade_base = colorize(fft_noise(n, 2.0, 132), (0.18, 0.17, 0.17), (0.28, 0.26, 0.25))
    base[:] = fac
    for i in range(rows):
        for j in range(cols):
            x0, y0 = j * cw + cw // 4, i * rh + rh // 5
            x1, y1 = x0 + cw // 2, y0 + int(rh * 0.55)
            lit = r.random() < 0.28
            col = np.array([1.0, 0.72, 0.38]) if r.random() < 0.7 else np.array([0.55, 0.7, 1.0])
            base[y0:y1, x0:x1] = np.array([0.03, 0.035, 0.04])
            if lit:
                emis[y0:y1, x0:x1] = col * r.uniform(0.4, 1.0)
            base[y0 - 4:y0, x0 - 4:x1 + 4] = 0.45
            base[y1:y1 + 6, x0 - 6:x1 + 6] = 0.5
    save_rgb("T_NightBuilding_BC.png", base)
    save_rgb("T_NightBuilding_E.png", emis)
    print("saved NightBuilding")


# ----------------------------------------------------------------- 14. decals / small textures
def small_textures():
    # police tape (red / white diagonal stripes)
    w, h = 1024, 128
    yy, xx = np.mgrid[0:h, 0:w]
    stripe = (((xx + yy) // 64) % 2).astype(bool)
    tape = np.where(stripe[..., None], np.array([0.80, 0.08, 0.07]), np.array([0.92, 0.92, 0.90]))
    Image.fromarray((tape * 255).astype(np.uint8)).save(os.path.join(OUT, "T_PoliceTape_BC.png"))

    # brass door number plates
    def plate(num, name):
        img = Image.new("RGB", (256, 160), (196, 156, 62))
        d = ImageDraw.Draw(img)
        d.rectangle([6, 6, 249, 153], outline=(120, 86, 30), width=6)
        try:
            f = ImageFont.truetype(r"C:\Windows\Fonts\georgiab.ttf", 110)
        except Exception:
            f = ImageFont.load_default()
        bbox = d.textbbox((0, 0), num, font=f)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.text(((256 - tw) / 2 - bbox[0], (160 - th) / 2 - bbox[1]), num, fill=(28, 20, 10), font=f)
        img.save(os.path.join(OUT, name))
    plate("8", "T_DoorPlate8_BC.png")
    plate("6", "T_DoorPlate6_BC.png")

    # wall clock face (stopped at 23:59)
    s = 512
    img = Image.new("RGB", (s, s), (235, 230, 215))
    d = ImageDraw.Draw(img)
    c = s // 2
    d.ellipse([8, 8, s - 8, s - 8], outline=(30, 30, 30), width=14)
    for i in range(60):
        a = np.radians(i * 6 - 90)
        r0 = c - 30 if i % 5 else c - 60
        d.line([(c + np.cos(a) * r0, c + np.sin(a) * r0), (c + np.cos(a) * (c - 22), c + np.sin(a) * (c - 22))],
               fill=(25, 25, 25), width=4 if i % 5 else 10)
    ah = np.radians((23 % 12 + 59 / 60) * 30 - 90)
    am = np.radians(59 * 6 - 90)
    d.line([(c, c), (c + np.cos(ah) * 130, c + np.sin(ah) * 130)], fill=(15, 15, 15), width=16)
    d.line([(c, c), (c + np.cos(am) * 200, c + np.sin(am) * 200)], fill=(15, 15, 15), width=9)
    d.ellipse([c - 14, c - 14, c + 14, c + 14], fill=(140, 20, 20))
    img.save(os.path.join(OUT, "T_ClockFace_BC.png"))

    # nazar boncugu (evil eye) disc
    img = Image.new("RGB", (s, s), (12, 40, 140))
    d = ImageDraw.Draw(img)
    for rad, col in ((250, (10, 36, 132)), (175, (235, 240, 245)), (120, (90, 170, 225)), (60, (8, 8, 10))):
        d.ellipse([c - rad, c - rad, c + rad, c + rad], fill=col)
    img.save(os.path.join(OUT, "T_Nazar_BC.png"))

    # newspaper (Loop 3 prop) - simple column layout
    img = Image.new("RGB", (512, 720), (214, 208, 190))
    d = ImageDraw.Draw(img)
    try:
        f1 = ImageFont.truetype(r"C:\Windows\Fonts\georgiab.ttf", 46)
        f2 = ImageFont.truetype(r"C:\Windows\Fonts\georgia.ttf", 18)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    d.text((20, 18), "GÜNDEM", fill=(20, 20, 20), font=f1)
    d.line([(20, 80), (492, 80)], fill=(20, 20, 20), width=3)
    d.text((20, 92), "Genç adam evinde ölü bulundu", fill=(20, 20, 20), font=f2)
    r = np.random.default_rng(141)
    for col in range(3):
        for line in range(30):
            x0 = 20 + col * 160
            y0 = 130 + line * 19
            d.line([(x0, y0), (x0 + r.integers(90, 145), y0)], fill=(70, 70, 70), width=5)
    img.save(os.path.join(OUT, "T_Newspaper_BC.png"))

    # intercom screen (static noise, used as emissive)
    noise = (np.random.default_rng(151).random((128, 160)) * 0.35 + 0.1)
    scr = np.stack([noise * 0.7, noise * 0.85, noise], -1)
    Image.fromarray((scr * 255).astype(np.uint8)).save(os.path.join(OUT, "T_IntercomScreen_BC.png"))
    print("saved small textures")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        for fn in sys.argv[1:]:
            globals()[fn]()
        raise SystemExit(0)
    plaster_wall()
    ceiling_stained()
    parquet_herringbone()
    wood_door()
    concrete()
    ceramic_tile()
    facade()
    fabric()
    asphalt()
    skin()
    hair()
    kilim()
    night_windows()
    small_textures()
    print("ALL_TEXTURES_DONE")
