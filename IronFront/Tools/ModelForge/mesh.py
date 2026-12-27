"""
ModelForge core mesh library (pure Python, no dependencies).
Generates real 3D geometry and exports Wavefront OBJ/MTL + material manifest.
Coordinate convention: Y up, +Z forward, +X right (Unity-friendly).
"""
import math
import os
import json

# ---------------------------------------------------------------------------
# Material registry
# ---------------------------------------------------------------------------
MATERIALS = {}


def register_mat(name, color, metallic=0.0, roughness=0.65):
    if name not in MATERIALS:
        if isinstance(color, int):
            color = (((color >> 16) & 255) / 255.0, ((color >> 8) & 255) / 255.0, (color & 255) / 255.0)
        MATERIALS[name] = {
            "color": [round(float(c), 4) for c in color],
            "metallic": float(metallic),
            "roughness": float(roughness),
        }
    return name


# ---------------------------------------------------------------------------
# small vector helpers
# ---------------------------------------------------------------------------
def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vmul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def vdot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def vcross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def vlen(a): return math.sqrt(vdot(a, a))
def vnorm(a):
    l = vlen(a)
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-12 else (0.0, 0.0, 0.0)
def vlerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def rot_axis(p, axis, angle):
    """Rodrigues rotate point p around unit axis by angle (radians)."""
    axis = vnorm(axis)
    c, s = math.cos(angle), math.sin(angle)
    return vadd(vadd(vmul(p, c), vmul(vcross(axis, p), s)), vmul(axis, vdot(axis, p) * (1.0 - c)))


def rot_euler(p, rot_deg):
    """Rotate using (pitch around X, yaw around Y, roll around Z) in degrees."""
    x, y, z = p
    rx, ry, rz = [math.radians(a) for a in rot_deg]
    # X
    c, s = math.cos(rx), math.sin(rx)
    y, z = y * c - z * s, y * s + z * c
    # Y
    c, s = math.cos(ry), math.sin(ry)
    x, z = x * c + z * s, -x * s + z * c
    # Z
    c, s = math.cos(rz), math.sin(rz)
    x, y = x * c - y * s, x * s + y * c
    return (x, y, z)


def frame_for(tangent):
    """Return orthonormal (u, v, t) with u x v = t."""
    t = vnorm(tangent)
    if abs(t[1]) < 0.9:
        ref = (0.0, 1.0, 0.0)
    else:
        ref = (0.0, 0.0, 1.0)
    u = vnorm(vcross(ref, t))
    if vlen(u) < 1e-8:
        u = (1.0, 0.0, 0.0)
    v = vnorm(vcross(t, u))
    return u, v, t


def rounded_rect(w, h, r, seg=3, cx=0.0, cy=0.0):
    """CCW rounded rectangle profile centered at (cx, cy)."""
    r = min(r, w * 0.5 - 1e-4, h * 0.5 - 1e-4)
    pts = []
    corners = [
        (w * 0.5 - r, h * 0.5 - r, 0.0, 90.0),
        (-w * 0.5 + r, h * 0.5 - r, 90.0, 180.0),
        (-w * 0.5 + r, -h * 0.5 + r, 180.0, 270.0),
        (w * 0.5 - r, -h * 0.5 + r, 270.0, 360.0),
    ]
    for ox, oy, a0, a1 in corners:
        for i in range(seg + 1):
            a = math.radians(a0 + (a1 - a0) * i / seg)
            pts.append((cx + ox + math.cos(a) * r, cy + oy + math.sin(a) * r))
    return pts


def circle_profile(r, n=16, cx=0.0, cy=0.0, sx=1.0, sy=1.0):
    return [(cx + math.cos(2 * math.pi * i / n) * r * sx, cy + math.sin(2 * math.pi * i / n) * r * sy) for i in range(n)]


def signed_area(profile):
    a = 0.0
    n = len(profile)
    for i in range(n):
        x1, y1 = profile[i]
        x2, y2 = profile[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return a * 0.5


def point_in_tri(p, a, b, c):
    def cross(o, u, v): return (u[0] - o[0]) * (v[1] - o[1]) - (u[1] - o[1]) * (v[0] - o[0])
    d1 = cross(a, b, p)
    d2 = cross(b, c, p)
    d3 = cross(c, a, p)
    has_neg = (d1 < -1e-9) or (d2 < -1e-9) or (d3 < -1e-9)
    has_pos = (d1 > 1e-9) or (d2 > 1e-9) or (d3 > 1e-9)
    return not (has_neg and has_pos)


def triangulate(profile):
    """Ear-clip a simple polygon. Returns list of triples of indices (CCW for CCW input)."""
    n = len(profile)
    if n < 3:
        return []
    idx = list(range(n))
    if signed_area(profile) < 0:
        idx.reverse()
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        ear_found = False
        m = len(idx)
        for i in range(m):
            ia, ib, ic = idx[(i - 1) % m], idx[i], idx[(i + 1) % m]
            a, b, c = profile[ia], profile[ib], profile[ic]
            cr = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cr <= 1e-10:
                continue  # reflex / collinear
            inside = False
            for k in idx:
                if k in (ia, ib, ic):
                    continue
                if point_in_tri(profile[k], a, b, c):
                    inside = True
                    break
            if inside:
                continue
            tris.append((ia, ib, ic))
            idx.pop(i)
            ear_found = True
            break
        if not ear_found:
            # fallback fan
            for i in range(1, len(idx) - 1):
                tris.append((idx[0], idx[i], idx[i + 1]))
            return tris
    if len(idx) == 3:
        tris.append((idx[0], idx[1], idx[2]))
    return tris


# ---------------------------------------------------------------------------
# Mesh builder
# ---------------------------------------------------------------------------
class MeshBuilder:
    def __init__(self, name="Model"):
        self.name = name
        self.verts = []
        self.faces = []  # (i0, i1, i2, material)

    # -- low level ---------------------------------------------------------
    def add_vert(self, p):
        self.verts.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.verts) - 1

    def add_verts(self, pts):
        start = len(self.verts)
        for p in pts:
            self.verts.append((float(p[0]), float(p[1]), float(p[2])))
        return start

    def tri(self, a, b, c, mat):
        self.faces.append((a, b, c, mat))

    def quad(self, a, b, c, d, mat):
        self.faces.append((a, b, c, mat))
        self.faces.append((a, c, d, mat))

    # -- primitives --------------------------------------------------------
    def box(self, center, size, mat, rot=None):
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        corners = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
                   (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
        if rot is not None:
            corners = [rot_euler(c, rot) for c in corners]
        pts = [(cx + c[0], cy + c[1], cz + c[2]) for c in corners]
        face_defs = [
            ([4, 5, 6, 7], (0, 0, 1)),   # +Z
            ([1, 0, 3, 2], (0, 0, -1)),  # -Z
            ([5, 1, 2, 6], (1, 0, 0)),   # +X
            ([0, 4, 7, 3], (-1, 0, 0)),  # -X
            ([3, 7, 6, 2], (0, 1, 0)),   # +Y
            ([0, 1, 5, 4], (0, -1, 0)),  # -Y
        ]
        for ids, _ in face_defs:
            s = self.add_verts([pts[i] for i in ids])
            self.faces.append((s, s + 1, s + 2, mat))
            self.faces.append((s, s + 2, s + 3, mat))

    def loft(self, sections, mat, n=14, cap_start=True, cap_end=True, closed=True):
        """Sections: list of (center(x,y,z), rx, rz). Path ordered start->end."""
        if len(sections) < 2:
            return
        pts_centers = [s[0] for s in sections]
        rings = []
        m = len(sections)
        for i, (c, rx, rz) in enumerate(sections):
            if i == 0:
                tang = vsub(pts_centers[1], pts_centers[0])
            elif i == m - 1:
                tang = vsub(pts_centers[-1], pts_centers[-2])
            else:
                tang = vadd(vnorm(vsub(pts_centers[i + 1], pts_centers[i])), vnorm(vsub(pts_centers[i], pts_centers[i - 1])))
            if vlen(tang) < 1e-9:
                tang = (0, 1, 0)
            u, v, t = frame_for(tang)
            ring = []
            for j in range(n):
                a = 2 * math.pi * j / n
                p = vadd(c, vadd(vmul(u, math.cos(a) * rx), vmul(v, math.sin(a) * rz)))
                ring.append(p)
            rings.append(ring)
        # side verts
        ring_starts = []
        for ring in rings:
            ring_starts.append(self.add_verts(ring))
        for i in range(m - 1):
            s0 = ring_starts[i]
            s1 = ring_starts[i + 1]
            for j in range(n):
                jn = (j + 1) % n
                a, b = s0 + j, s0 + jn
                c, d = s1 + jn, s1 + j
                self.quad(a, b, c, d, mat)
        # caps (separate vertices for crisp edge)
        if cap_start:
            c0, rx, rz = sections[0]
            tang = vsub(pts_centers[0], pts_centers[1])
            u, v, t = frame_for(tang)  # outward = -tang direction
            # build ring again in this frame? use existing ring but reversed orientation
            ring = rings[0]
            ring_i = [self.add_vert(p) for p in ring]
            center_i = self.add_vert(c0)
            for j in range(n):
                jn = (j + 1) % n
                # outward for cap facing tang (reverse of path): fan (center, jn, j)?
                # path start outward normal = -T. Existing ring order gives +T; swap
                self.tri(center_i, ring_i[jn], ring_i[j], mat)
        if cap_end:
            cN = sections[-1][0]
            ring = rings[-1]
            ring_i = [self.add_vert(p) for p in ring]
            center_i = self.add_vert(cN)
            for j in range(n):
                jn = (j + 1) % n
                self.tri(center_i, ring_i[j], ring_i[jn], mat)

    def tube(self, p0, p1, r0, r1, mat, n=12, cap=True, rz_scale=1.0):
        self.loft([(p0, r0, r0 * rz_scale), (p1, r1, r1 * rz_scale)], mat, n=n, cap_start=cap, cap_end=cap)

    def ellipsoid(self, center, radii, mat, n=16, m=8):
        cx, cy, cz = center
        rx, ry, rz = radii
        sections = []
        # phi from -pi/2 .. pi/2 (skip exact poles)
        for i in range(m + 1):
            phi = -math.pi / 2 + math.pi * i / m
            if i == 0:
                phi = -math.pi / 2 + 0.06
            if i == m:
                phi = math.pi / 2 - 0.06
            sections.append(((cx, cy + ry * math.sin(phi), cz), max(0.0005, rx * math.cos(phi)), max(0.0005, rz * math.cos(phi))))
        self.loft(sections, mat, n=n, cap_start=True, cap_end=True)

    def prism(self, profile, thickness, mat, origin=(0, 0, 0), a=(0, 0, 1), b=(0, 1, 0)):
        """Extrude 2D profile (a,b) along n = b x a by thickness. Supports concave polygons."""
        a = vnorm(a)
        b = vnorm(vsub(b, vmul(a, vdot(a, b))))
        n_axis = vnorm(vcross(b, a))
        origin = (origin[0], origin[1], origin[2])
        prof = list(profile)
        if signed_area(prof) < 0:
            prof.reverse()
        tris = triangulate(prof)
        half = thickness * 0.5
        def world(p, w):
            return vadd(origin, vadd(vadd(vmul(a, p[0]), vmul(b, p[1])), vmul(n_axis, w)))
        # caps: back layer (-n) uses CCW tris; front (+n) reversed
        back_pts = [world(p, -half) for p in prof]
        front_pts = [world(p, half) for p in prof]
        sb = self.add_verts(back_pts)
        for ia, ib, ic in tris:
            self.tri(sb + ia, sb + ib, sb + ic, mat)  # -n outward
        sf = self.add_verts(front_pts)
        for ia, ib, ic in tris:
            self.tri(sf + ia, sf + ic, sf + ib, mat)  # +n outward
        # side walls: separate verts per quad for crisp edges
        cnt = len(prof)
        for i in range(cnt):
            j = (i + 1) % cnt
            bi = world(prof[i], -half)
            bj = world(prof[j], -half)
            fi = world(prof[i], half)
            fj = world(prof[j], half)
            s = self.add_verts([bi, fi, fj, bj])
            self.quad(s, s + 1, s + 2, s + 3, mat)

    def torus(self, center, axis, major_r, minor_r, mat, n=18, m=8, arc=2 * math.pi):
        u, v, ax = frame_for(axis)  # u x v = axis
        cx, cy, cz = center
        grid = []
        closed = abs(arc - 2 * math.pi) < 1e-6
        count = n if closed else n + 1
        for i in range(count):
            th = arc * i / n
            radial = vadd(vmul(u, math.cos(th)), vmul(v, math.sin(th)))
            cpt = vadd(center, vmul(radial, major_r))
            ring = []
            for j in range(m):
                ph = 2 * math.pi * j / m
                p = vadd(cpt, vadd(vmul(radial, math.cos(ph) * minor_r), vmul(ax, math.sin(ph) * minor_r)))
                ring.append(p)
            grid.append(self.add_verts(ring))
        n_rings = count if closed else count - 1
        for i in range(n_rings):
            s0 = grid[i]
            s1 = grid[(i + 1) % count]
            for j in range(m):
                jn = (j + 1) % m
                self.quad(s0 + j, s1 + j, s1 + jn, s0 + jn, mat)
        if not closed:
            for idx, flip in ((0, True), (count - 1, False)):
                s = grid[idx]
                cpt = vadd(center, vmul(vadd(vmul(u, math.cos(arc * idx / n)), vmul(v, math.sin(arc * idx / n))), major_r))
                ci = self.add_vert(cpt)
                for j in range(m):
                    jn = (j + 1) % m
                    if flip:
                        self.tri(ci, s + jn, s + j, mat)
                    else:
                        self.tri(ci, s + j, s + jn, mat)

    def capsule(self, p0, p1, r0, r1, mat, n=12):
        """Tapered tube with rounded ends (ellipsoid caps approximated by extra loft sections)."""
        d = vsub(p1, p0)
        L = vlen(d)
        if L < 1e-6:
            return
        t = vnorm(d)
        # rounded end extensions
        a0 = vsub(p0, vmul(t, r0 * 0.6))
        a1 = vadd(p1, vmul(t, r1 * 0.6))
        self.loft([
            (a0, 0.25 * r0, 0.25 * r0),
            (vsub(p0, vmul(t, r0 * 0.25)), r0 * 0.88, r0 * 0.88),
            (p0, r0, r0),
            (p1, r1, r1),
            (vadd(p1, vmul(t, r1 * 0.25)), r1 * 0.88, r1 * 0.88),
            (a1, 0.25 * r1, 0.25 * r1),
        ], mat, n=n, cap_start=True, cap_end=True)

    # -- stats / export ----------------------------------------------------
    def stats(self):
        tris = len(self.faces)
        return len(self.verts), tris

    def bounds(self):
        xs = [p[0] for p in self.verts]
        ys = [p[1] for p in self.verts]
        zs = [p[2] for p in self.verts]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def compute_normals(self):
        normals = [[0.0, 0.0, 0.0] for _ in self.verts]
        for a, b, c, _ in self.faces:
            pa, pb, pc = self.verts[a], self.verts[b], self.verts[c]
            fn = vcross(vsub(pb, pa), vsub(pc, pa))
            for vi in (a, b, c):
                normals[vi][0] += fn[0]
                normals[vi][1] += fn[1]
                normals[vi][2] += fn[2]
        out = []
        for nx, ny, nz in normals:
            l = math.sqrt(nx * nx + ny * ny + nz * nz)
            if l > 1e-12:
                out.append((nx / l, ny / l, nz / l))
            else:
                out.append((0.0, 1.0, 0.0))
        return out

    def export_obj(self, obj_path, mtl_name=None):
        os.makedirs(os.path.dirname(obj_path), exist_ok=True)
        if mtl_name is None:
            mtl_name = os.path.splitext(os.path.basename(obj_path))[0] + ".mtl"
        mtl_path = os.path.join(os.path.dirname(obj_path), mtl_name)
        used_mats = []
        for _, _, _, m in self.faces:
            if m not in used_mats:
                used_mats.append(m)
        # MTL
        with open(mtl_path, "w", encoding="utf-8") as f:
            f.write(f"# IronFront ModelForge material library\n")
            for m in used_mats:
                md = MATERIALS.get(m, {"color": [0.5, 0.5, 0.5], "metallic": 0.0, "roughness": 0.7})
                r, g, b = md["color"]
                ks = 0.15 + 0.65 * md["metallic"]
                ns = max(8.0, (1.0 - md["roughness"]) * 220.0 + 8.0)
                f.write(f"newmtl {m}\n")
                f.write(f"Kd {r:.4f} {g:.4f} {b:.4f}\n")
                f.write(f"Ka 0.08 0.08 0.08\n")
                f.write(f"Ks {ks:.3f} {ks:.3f} {ks:.3f}\n")
                f.write(f"Ns {ns:.1f}\n")
                f.write(f"d 1.0\nillum 2\n\n")
        normals = self.compute_normals()
        with open(obj_path, "w", encoding="utf-8") as f:
            f.write(f"# IronFront ModelForge generated model: {self.name}\n")
            f.write(f"mtllib {mtl_name}\n")
            f.write(f"o {self.name}\n")
            for p in self.verts:
                f.write(f"v {p[0]:.5f} {p[1]:.5f} {p[2]:.5f}\n")
            for nrm in normals:
                f.write(f"vn {nrm[0]:.5f} {nrm[1]:.5f} {nrm[2]:.5f}\n")
            cur_mat = None
            for a, b, c, m in self.faces:
                if m != cur_mat:
                    f.write(f"usemtl {m}\n")
                    f.write("s 1\n")
                    cur_mat = m
                f.write(f"f {a + 1}//{a + 1} {b + 1}//{b + 1} {c + 1}//{c + 1}\n")
        return {"obj": obj_path, "mtl": mtl_path, "verts": len(self.verts), "tris": len(self.faces)}


def save_materials_manifest(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(MATERIALS, f, indent=2, sort_keys=True)
