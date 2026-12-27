"""
IronFront ModelForge software renderer (pure Python, no third-party packages).
Renders MeshBuilder objects to PNG using a z-buffered triangle rasterizer with
perspective-correct normal interpolation, 3-point studio lighting and a subtle
metallic / roughness response. Used only for preview / QA renders.
"""
import math
import os
import struct
import zlib
from mesh import MATERIALS, vsub, vadd, vmul, vdot, vcross, vnorm, vlen, vlerp


# ---------------------------------------------------------------------------
# PNG writer
# ---------------------------------------------------------------------------
def write_png(path, width, height, rgb_bytes):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(rgb_bytes[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------------------
# Color helpers
# ---------------------------------------------------------------------------
def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lin_to_srgb(c):
    if c <= 0.0:
        return 0.0
    if c >= 1.0:
        return 1.0
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055


def make_camera(eye, target, up=(0, 1, 0)):
    f = vnorm(vsub(target, eye))
    r = vnorm(vcross(f, up))
    if vlen(r) < 1e-6:
        r = (1, 0, 0)
    u = vcross(r, f)
    return {"eye": eye, "target": target, "f": f, "r": r, "u": u}


def studio_background(width, height, tint=(18, 22, 30), glow=(38, 48, 64), glow_pos=(0.5, 0.42)):
    buf = bytearray(width * height * 3)
    gx, gy = glow_pos[0] * width, glow_pos[1] * height
    maxd = math.sqrt(width * width + height * height) * 0.62
    w, h = width, height
    tr, tg, tb = tint
    gr, gg, gb = glow
    for y in range(h):
        t = y / max(1, h - 1)
        # vertical base gradient: lighter floor horizon -> darker top
        base_r = tr * (1.0 - 0.25 * t)
        base_g = tg * (1.0 - 0.25 * t)
        base_b = tb * (1.0 - 0.2 * t)
        row = y * w * 3
        dy2 = (y - gy) * (y - gy)
        for x in range(w):
            dx = x - gx
            d = math.sqrt(dx * dx + dy2)
            k = max(0.0, 1.0 - d / maxd)
            k = k * k * 0.9
            # vignette
            vig = 1.0 - 0.30 * (((x / w - 0.5) * 2) ** 2) - 0.25 * (((y / h - 0.5) * 2) ** 2)
            if vig < 0.45:
                vig = 0.45
            i = row + x * 3
            buf[i] = int(min(255, (base_r + gr * k) * vig))
            buf[i + 1] = int(min(255, (base_g + gg * k) * vig))
            buf[i + 2] = int(min(255, (base_b + gb * k) * vig))
    return buf


def render_mesh(mb, path, width=720, height=900, yaw=28.0, pitch=6.0, fov_y=26.0,
                margin=1.08, bg_tint=(17, 21, 29), bg_glow=(42, 54, 74),
                floor_y=None, floor_shadow=True, target_y_offset=0.0, zoom=1.0,
                rim_color=(0.62, 0.78, 1.0), key_color=(1.0, 0.95, 0.88),
                fill_color=(0.55, 0.68, 0.9), stats=None, fit_bounds=None):
    """Render MeshBuilder to a PNG. Returns path."""
    if fit_bounds is not None:
        lo, hi = fit_bounds
    else:
        lo, hi = mb.bounds()
    center = ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5 + target_y_offset, (lo[2] + hi[2]) * 0.5)
    # camera direction (from target to eye)
    ya, pa = math.radians(yaw), math.radians(pitch)
    cdir = (math.sin(ya) * math.cos(pa), math.sin(pa), math.cos(ya) * math.cos(pa))
    fov_y_rad = math.radians(fov_y)
    f = (-cdir[0], -cdir[1], -cdir[2])
    r = vnorm(vcross(f, (0.0, 1.0, 0.0)))
    if vlen(r) < 1e-6:
        r = (1.0, 0.0, 0.0)
    u = vcross(r, f)
    focal = 0.5 * height / math.tan(fov_y_rad * 0.5)
    # Fit distance tightly to the projected extents of the mesh so long, thin
    # weapons fill the frame instead of being fitted to their bounding sphere.
    half_w_lim = (width * 0.5) / (margin * zoom)
    half_h_lim = (height * 0.5) / (margin * zoom)
    dist = 0.1
    for p in mb.verts:
        dx, dy, dz = p[0] - center[0], p[1] - center[1], p[2] - center[2]
        xr = dx * r[0] + dy * r[1] + dz * r[2]
        yr = dx * u[0] + dy * u[1] + dz * u[2]
        zr = dx * f[0] + dy * f[1] + dz * f[2]
        need = max(abs(xr) * focal / half_w_lim, abs(yr) * focal / half_h_lim) - zr
        if need > dist:
            dist = need
    eye = vadd(center, vmul(cdir, dist))
    cam = {"eye": eye, "target": center, "f": f, "r": r, "u": u}

    # background
    buf = studio_background(width, height, bg_tint, bg_glow)

    # contact shadow (soft ellipse on floor, drawn under model)
    if floor_shadow and floor_y is not None:
        floor_pts = []
        for fx in (-0.42, 0.42):
            for fz in (-0.32, 0.32):
                p = (center[0] + fx, floor_y, center[2] + fz)
                d = vsub(p, eye)
                zc = vdot(d, f)
                if zc > 0.05:
                    floor_pts.append((width * 0.5 + vdot(d, r) * (0.5 * height / math.tan(fov_y_rad * 0.5)) / zc,
                                      height * 0.5 - vdot(d, u) * (0.5 * height / math.tan(fov_y_rad * 0.5)) / zc))
        if len(floor_pts) >= 4:
            cx = sum(p[0] for p in floor_pts) / len(floor_pts)
            cy = sum(p[1] for p in floor_pts) / len(floor_pts)
            rx = max(p[0] for p in floor_pts) - min(p[0] for p in floor_pts)
            ry = max(p[1] for p in floor_pts) - min(p[1] for p in floor_pts)
            # floor projects mostly as a thin ellipse; enforce visible depth
            ry = max(ry * 0.9, rx * 0.16)
            rx *= 1.12
            ry *= 1.2
            # manually expand ellipse a bit for a soft falloff
            ex0 = max(0, int(cx - rx * 1.5))
            ex1 = min(width, int(cx + rx * 1.5) + 1)
            ey0 = max(0, int(cy - ry * 1.6))
            ey1 = min(height, int(cy + ry * 1.6) + 1)
            for y in range(ey0, ey1):
                for x in range(ex0, ex1):
                    dx = (x - cx) / rx
                    dy = (y - cy) / ry
                    d2 = dx * dx + dy * dy
                    if d2 < 1.8:
                        a = max(0.0, 1.0 - d2 / 1.8)
                        a = a * a * 0.62
                        i = (y * width + x) * 3
                        inv = 1.0 - a
                        buf[i] = int(buf[i] * inv)
                        buf[i + 1] = int(buf[i + 1] * inv)
                        buf[i + 2] = int(buf[i + 2] * inv)

    # projections & normals
    verts = mb.verts
    n = len(verts)
    focal = 0.5 * height / math.tan(fov_y_rad * 0.5)
    hw, hh = width * 0.5, height * 0.5
    sx = [0.0] * n
    sy = [0.0] * n
    sz = [0.0] * n
    iz = [0.0] * n
    for i, p in enumerate(verts):
        d = vsub(p, eye)
        xc, yc, zc = vdot(d, r), vdot(d, u), vdot(d, f)
        if zc < 0.03:
            zc = 0.03
        sz[i] = zc
        iz[i] = 1.0 / zc
        sx[i] = hw + xc * focal * iz[i]
        sy[i] = hh - yc * focal * iz[i]

    normals = mb.compute_normals()
    # camera-space lights (from surface toward light)
    def cam_to_world(v):
        return (r[0] * v[0] + u[0] * v[1] - f[0] * v[2],
                r[1] * v[0] + u[1] * v[1] - f[1] * v[2],
                r[2] * v[0] + u[2] * v[1] - f[2] * v[2])
    L1 = vnorm(cam_to_world((-0.52, 0.74, 0.62)))   # key, upper-left front
    L2 = vnorm(cam_to_world((0.72, 0.10, 0.55)))    # fill, right front
    L3 = vnorm(cam_to_world((0.25, 0.55, -0.85)))   # rim, back
    view_dir = (-f[0], -f[1], -f[2])

    # material palettes converted to linear rgb once
    mat_cache = {}
    for mname, md in MATERIALS.items():
        c = md["color"]
        mat_cache[mname] = (srgb_to_lin(c[0]), srgb_to_lin(c[1]), srgb_to_lin(c[2]),
                            float(md["metallic"]), float(md["roughness"]))

    # z-buffer & image buffer float-ish (we shade directly into RGB byte buffer)
    zbuf = [1e9] * (width * height)  # camera-space depth (smaller = closer)
    buf_local = buf

    dr, dg, db = r
    dfx, dfy, dfz = f
    for (ia, ib, ic, mat) in mb.faces:
        ax, ay = sx[ia], sy[ia]
        bx, by = sx[ib], sy[ib]
        cx, cy = sx[ic], sy[ic]
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if -1e-5 < area < 1e-5:
            continue
        if area < 0:
            ia, ib = ib, ia
            ax, ay, bx, by = bx, by, ax, ay
            area = -area
        minx = int(max(0, math.floor(min(ax, bx, cx))))
        maxx = int(min(width - 1, math.ceil(max(ax, bx, cx))))
        miny = int(max(0, math.floor(min(ay, by, cy))))
        maxy = int(min(height - 1, math.ceil(max(ay, by, cy))))
        if minx > maxx or miny > maxy:
            continue
        inv_area = 1.0 / area
        dw0dx = (by - cy) * inv_area
        dw1dx = (cy - ay) * inv_area
        a0, a1, a2 = sx[ia], sy[ia], sz[ia]
        b0, b1, b2 = sx[ib], sy[ib], sz[ib]
        c0, c1, c2 = sx[ic], sy[ic], sz[ic]
        ia_z, ib_z, ic_z = 1.0 / a2, 1.0 / b2, 1.0 / c2
        na, nb, nc = normals[ia], normals[ib], normals[ic]
        cr, cg, cb, metal, rough = mat_cache.get(mat, (0.5, 0.5, 0.5, 0.0, 0.7))
        diff_k = 1.0 - 0.72 * metal
        # specular normalization
        gloss = max(2.0, 2.0 / (rough * rough * rough * rough + 1e-4) - 2.0)
        if gloss > 300.0:
            gloss = 300.0
        spec_norm = (gloss + 8.0) / 25.13
        spec_col = (0.04 + 0.8 * metal) * spec_norm
        spec_tint = (cr * 0.55 + 0.45, cg * 0.55 + 0.45, cb * 0.55 + 0.45) if metal > 0.5 else (1.0, 1.0, 1.0)
        for y in range(miny, maxy + 1):
            py = y + 0.5
            row_off = y * width
            px = minx + 0.5
            # barycentric weights: w0 for A, w1 for B, w2 for C
            # cross(B-P, C-P)/area == weight for A
            w0 = ((px - cx) * (by - cy) - (py - cy) * (bx - cx)) * inv_area
            w1 = ((px - ax) * (cy - ay) - (py - ay) * (cx - ax)) * inv_area
            for x in range(minx, maxx + 1):
                w2 = 1.0 - w0 - w1
                if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4:
                    # perspective-correct interpolation
                    z = 1.0 / (w0 * ia_z + w1 * ib_z + w2 * ic_z)
                    idx = row_off + x
                    if z < zbuf[idx]:
                        zbuf[idx] = z
                        p0 = w0 * ia_z
                        p1 = w1 * ib_z
                        p2 = w2 * ic_z
                        nx = (na[0] * p0 + nb[0] * p1 + nc[0] * p2) * z
                        ny = (na[1] * p0 + nb[1] * p1 + nc[1] * p2) * z
                        nz = (na[2] * p0 + nb[2] * p1 + nc[2] * p2) * z
                        nl = math.sqrt(nx * nx + ny * ny + nz * nz)
                        if nl > 1e-8:
                            nx /= nl
                            ny /= nl
                            nz /= nl
                        else:
                            nx, ny, nz = 0.0, 1.0, 0.0
                        ndv = nx * view_dir[0] + ny * view_dir[1] + nz * view_dir[2]
                        if ndv < 0.0:
                            # two-sided lighting for thin/inside faces
                            nx, ny, nz = -nx, -ny, -nz
                            ndv = -ndv
                        # lighting
                        d1 = nx * L1[0] + ny * L1[1] + nz * L1[2]
                        d2 = nx * L2[0] + ny * L2[1] + nz * L2[2]
                        d3 = nx * L3[0] + ny * L3[1] + nz * L3[2]
                        if d1 < 0.0: d1 = 0.0
                        if d2 < 0.0: d2 = 0.0
                        if d3 < 0.0: d3 = 0.0
                        # hemisphere ambient
                        hemi = 0.28 + 0.22 * (ny * 0.5 + 0.5)
                        # lights rgb
                        lr = hemi * 0.86 + d1 * 1.02 * key_color[0] + d2 * 0.30 * fill_color[0] + d3 * 0.55 * rim_color[0]
                        lg = hemi * 0.90 + d1 * 1.02 * key_color[1] + d2 * 0.32 * fill_color[1] + d3 * 0.62 * rim_color[1]
                        lb = hemi * 1.00 + d1 * 1.02 * key_color[2] + d2 * 0.36 * fill_color[2] + d3 * 0.72 * rim_color[2]
                        # fake sky/ground environment reflection for metals and fresnel
                        env_sky = 0.5 + 0.5 * ny
                        fres = (1.0 - ndv) ** 3
                        env_k = 0.07 + 0.28 * metal + 0.18 * rough * (1.0 - metal)
                        env_r = (0.16 + 0.55 * max(0.0, ny) + 0.30 * fres * env_sky)
                        env_g = (0.20 + 0.62 * max(0.0, ny) + 0.34 * fres * env_sky)
                        env_b = (0.27 + 0.80 * max(0.0, ny) + 0.45 * fres * (1.0 - env_sky * 0.5))
                        rr = cr * (lr * diff_k + env_k * env_r)
                        gg = cg * (lg * diff_k + env_k * env_g)
                        bb = cb * (lb * diff_k + env_k * env_b)
                        # specular highlights
                        for L, lc, strength in ((L1, (1.0, 0.96, 0.90), 1.0), (L2, (0.65, 0.78, 1.0), 0.45), (L3, (0.75, 0.86, 1.0), 0.38)):
                            hx, hy, hz = L[0] + view_dir[0], L[1] + view_dir[1], L[2] + view_dir[2]
                            hl = math.sqrt(hx * hx + hy * hy + hz * hz)
                            if hl < 1e-8:
                                continue
                            nh = (nx * hx + ny * hy + nz * hz) / hl
                            if nh > 0.0:
                                # only add spec if light contributes
                                d_l = nx * L[0] + ny * L[1] + nz * L[2]
                                if d_l > 0.0:
                                    sp = (nh ** gloss) * spec_col * strength
                                    rr += sp * lc[0] * spec_tint[0]
                                    gg += sp * lc[1] * spec_tint[1]
                                    bb += sp * lc[2] * spec_tint[2]
                        # tonemap (soft shoulder) + sRGB + tiny dithering
                        rr = rr / (1.0 + rr * 0.22) * 1.22
                        gg = gg / (1.0 + gg * 0.22) * 1.22
                        bb = bb / (1.0 + bb * 0.22) * 1.22
                        bi = idx * 3
                        buf_local[bi] = int(lin_to_srgb(rr) * 255.0 + 0.5)
                        buf_local[bi + 1] = int(lin_to_srgb(gg) * 255.0 + 0.5)
                        buf_local[bi + 2] = int(lin_to_srgb(bb) * 255.0 + 0.5)
                w0 += dw0dx
                w1 += dw1dx

    write_png(path, width, height, buf_local)
    if stats is not None:
        stats["drawn"] = True
    return path


def render_mesh_turntable(mb, out_dir, basename, angles=(0, 90, 180, 270), width=360, height=450, **kw):
    """Render several yaw angles and stitch into a single horizontal strip PNG."""
    paths = []
    for ya in angles:
        p = os.path.join(out_dir, f"{basename}_yaw{int(ya):03d}.png")
        render_mesh(mb, p, width=width, height=height, yaw=ya + 20, **kw)
        paths.append(p)
    strip = stitch_strip(paths, os.path.join(out_dir, basename + "_turnaround.png"))
    return strip, paths


def stitch_strip(paths, out_path):
    """Stitch same-height RGB PNG files horizontally (only files written by write_png)."""
    imgs = [read_png(p) for p in paths]
    h = imgs[0][1]
    w = sum(im[0] for im in imgs)
    buf = bytearray(w * h * 3)
    xoff = 0
    for (iw, ih, data) in imgs:
        for y in range(h):
            src = y * iw * 3
            dst = (y * w + xoff) * 3
            buf[dst:dst + iw * 3] = data[src:src + iw * 3]
        xoff += iw
    write_png(out_path, w, h, buf)
    return out_path


def read_png(path):
    """Minimal PNG reader for 8-bit RGB non-interlaced images (our own output)."""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    idat = bytearray()
    width = height = 0
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            width, height = struct.unpack(">II", chunk[:8])
        elif tag == b"IDAT":
            idat.extend(chunk)
    raw = zlib.decompress(bytes(idat))
    stride = width * 3
    out = bytearray(height * stride)
    for y in range(height):
        s = y * (stride + 1) + 1
        out[y * stride:(y + 1) * stride] = raw[s:s + stride]
    return width, height, out


def compose_grid(image_paths, cols, out_path, pad=14, bg=(12, 15, 21), labels=None):
    """Compose same-width PNGs into a grid with padding. Optional labels: list of (text, x, y, scale)."""
    imgs = [read_png(p) for p in image_paths]
    cw, ch = imgs[0][0], imgs[0][1]
    rows = (len(imgs) + cols - 1) // cols
    W = cols * cw + (cols + 1) * pad
    H = rows * ch + (rows + 1) * pad
    buf = bytearray(W * H * 3)
    for i in range(W * H):
        buf[i * 3] = bg[0]
        buf[i * 3 + 1] = bg[1]
        buf[i * 3 + 2] = bg[2]
    for idx, (iw, ih, data) in enumerate(imgs):
        r, c = divmod(idx, cols)
        ox = pad + c * (cw + pad)
        oy = pad + r * (ch + pad)
        for y in range(ih):
            src = y * iw * 3
            dst = ((oy + y) * W + ox) * 3
            buf[dst:dst + iw * 3] = data[src:src + iw * 3]
    write_png(out_path, W, H, buf)
    return out_path
