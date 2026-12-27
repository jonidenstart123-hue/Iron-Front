"""
IronFront ModelForge glTF 2.0 binary (.glb) exporter (pure Python).

Exports a rigged, animated humanoid agent:
  - one skinned mesh (primitives split by material, 4 weights per vertex)
  - 24-joint skin with inverse bind matrices
  - 18 baked animation clips (quaternion rotations + Hips translation)
  - PBR metallic-roughness materials (sRGB palette -> linear factors)
  - asset/node extras: sockets (RightHand, LeftHand, Head, Back), stats, clip list

Standard: glTF 2.0 (Khronos). Importable in Blender, Godot, three.js, Unity via
glTFast; self-validated by validate_glb().
"""
import json
import math
import os
import struct

import mesh as mesh_mod
import rig
import animations


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _pad4(b, pad_byte=b"\x00"):
    r = (-len(b)) % 4
    return b + pad_byte * r


class Builder:
    def __init__(self):
        self.bin = bytearray()
        self.buffer_views = []
        self.accessors = []

    def add_view(self, raw, target=None, byte_stride=None):
        while len(self.bin) % 4:
            self.bin.append(0)
        offset = len(self.bin)
        self.bin.extend(raw)
        view = {"buffer": 0, "byteOffset": offset, "byteLength": len(raw)}
        if target is not None:
            view["target"] = target
        if byte_stride is not None:
            view["byteStride"] = byte_stride
        self.buffer_views.append(view)
        return len(self.buffer_views) - 1

    def add_accessor(self, view, comp_type, count, type_, minmax=None, normalized=False):
        acc = {"bufferView": view, "componentType": comp_type, "count": count, "type": type_}
        if normalized:
            acc["normalized"] = True
        if minmax:
            acc["min"], acc["max"] = minmax
        self.accessors.append(acc)
        return len(self.accessors) - 1

    def add_floats(self, values_flat, count, type_, target=None, minmax=False, normalized=False):
        """values_flat: flat list of floats; returns accessor index."""
        raw = struct.pack("<" + "f" * len(values_flat), *values_flat)
        view = self.add_view(raw, target=target)
        mm = None
        if minmax:
            ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[type_]
            mins = [min(values_flat[i::ncomp]) for i in range(ncomp)]
            maxs = [max(values_flat[i::ncomp]) for i in range(ncomp)]
            mm = (mins, maxs)
        return self.add_accessor(view, 5126, count, type_, mm, normalized)

    def add_u16(self, values, target=None):
        raw = struct.pack("<" + "H" * len(values), *values)
        view = self.add_view(raw, target=target)
        return self.add_accessor(view, 5123, len(values), "SCALAR")

    def add_u32(self, values, target=None):
        raw = struct.pack("<" + "I" * len(values), *values)
        view = self.add_view(raw, target=target)
        return self.add_accessor(view, 5125, len(values), "SCALAR")

    def add_u8x4(self, values_flat, count, target=34962):
        raw = bytes(values_flat)
        view = self.add_view(raw, target=target)
        return self.add_accessor(view, 5121, count, "VEC4")


# ---------------------------------------------------------------------------
# mesh / skin
# ---------------------------------------------------------------------------
def _build_mesh(b, mb, skel, weights):
    verts = mb.verts
    n = len(verts)
    normals = mb.compute_normals()
    mats_order = []
    groups = {}
    for a, bb, c, m in mb.faces:
        if m not in groups:
            groups[m] = []
            mats_order.append(m)
        groups[m].append((a, bb, c))

    # vertex attributes
    pos_flat = []
    for p in verts:
        pos_flat.extend((p[0], p[1], p[2]))
    pos_acc = b.add_floats(pos_flat, n, "VEC3", target=34962, minmax=True)
    nrm_flat = []
    for nr in normals:
        nrm_flat.extend((nr[0], nr[1], nr[2]))
    nrm_acc = b.add_floats(nrm_flat, n, "VEC3", target=34962)
    jidx = skel["index"]
    joints_flat = []
    weights_flat = []
    for i in range(n):
        w = weights[i]
        for k in range(4):
            if k < len(w):
                joints_flat.append(jidx[w[k][0]])
                weights_flat.append(float(w[k][1]))
            else:
                joints_flat.append(0)
                weights_flat.append(0.0)
    joints_acc = b.add_u8x4(joints_flat, n)
    weights_acc = b.add_floats(weights_flat, n, "VEC4", target=34962)

    materials = []
    mat_index = {}
    primitives = []
    for m in mats_order:
        md = mesh_mod.MATERIALS.get(m, {"color": [0.5, 0.5, 0.5], "metallic": 0.0, "roughness": 0.7})
        col = [srgb_to_linear(c) for c in md["color"]]
        mat_index[m] = len(materials)
        materials.append({
            "name": m,
            "pbrMetallicRoughness": {
                "baseColorFactor": [round(col[0], 5), round(col[1], 5), round(col[2], 5), 1.0],
                "metallicFactor": round(float(md["metallic"]), 4),
                "roughnessFactor": round(float(md["roughness"]), 4),
            },
            "doubleSided": True,
        })
        tris = groups[m]
        idx = []
        for a, bb, c in tris:
            idx.extend((a, bb, c))
        if n <= 65535:
            idx_acc = b.add_u16(idx, target=34963)
        else:
            idx_acc = b.add_u32(idx, target=34963)
        primitives.append({
            "attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc, "JOINTS_0": joints_acc, "WEIGHTS_0": weights_acc},
            "indices": idx_acc,
            "material": mat_index[m],
            "mode": 4,
        })
    mesh = {"name": mb.name, "primitives": primitives}
    return mesh, materials, n, len(mb.faces)


def _build_skin(b, skel):
    bones = skel["bones"]
    ibm_flat = []
    for bn in bones:
        hx, hy, hz = bn["head"]
        # column-major inverse bind = translation(-head)
        ibm_flat.extend((1.0, 0.0, 0.0, 0.0,
                         0.0, 1.0, 0.0, 0.0,
                         0.0, 0.0, 1.0, 0.0,
                         -hx, -hy, -hz, 1.0))
    ibm_acc = b.add_floats(ibm_flat, len(bones), "MAT4")
    return {"inverseBindMatrices": ibm_acc, "skeleton": None, "joints": []}, ibm_acc


# ---------------------------------------------------------------------------
# animation baking
# ---------------------------------------------------------------------------
def bake_clip(skel, clip):
    """Bake every frame of a clip. Returns dict with times and per-bone local quats,
    hips translations (world root-space local + offset), and loop flags."""
    name, loop, dur, frames, fn = clip
    fps = frames / float(dur)      # e.g. 30 fps for all current clips
    nkeys = frames + 1
    times = [round(i * dur / frames, 5) for i in range(nkeys)]
    bone_names = [bn["name"] for bn in skel["bones"]]
    rot_keys = {bn: [] for bn in bone_names}
    hips_rest = skel["by_name"]["Hips"]["head"]
    par_head = skel["by_name"]["Root"]["head"]
    hips_local0 = (hips_rest[0] - par_head[0], hips_rest[1] - par_head[1], hips_rest[2] - par_head[2])
    trans_keys = []
    for fi in range(nkeys):
        # For looping clips frame `frames` == frame 0 (t=0)
        f = fi % frames if loop else fi
        t = f / float(frames)
        pose = fn(skel, t)
        for bi, bn in enumerate(skel["bones"]):
            nm = bn["name"]
            if nm == "Root":
                m = rig.rot_value(pose.get("root_rot", rig.I3))
            else:
                m = rig.rot_value(pose.get(nm, rig.I3))
            q = rig.m3_to_quat(m)
            prev = rot_keys[nm][-1] if rot_keys[nm] else None
            q = rig.quat_normalize(q, prev)
            rot_keys[nm].append(q)
        hl = pose.get("hips_loc", (0.0, 0.0, 0.0))
        trans_keys.append((hips_local0[0] + hl[0], hips_local0[1] + hl[1], hips_local0[2] + hl[2]))
    return {"name": name, "loop": loop, "duration": dur, "frames": frames, "fps": fps,
            "times": times, "rot": rot_keys, "hips_trans": trans_keys, "nkeys": nkeys}


def bake_all(skel):
    return [bake_clip(skel, c) for c in animations.CLIPS]


# ---------------------------------------------------------------------------
# GLB assembly
# ---------------------------------------------------------------------------
def build_agent_glb(style, mb, weights, baked=None, socket_info=None):
    """Return GLB bytes for an agent."""
    skel = rig.build_skeleton(style)
    if baked is None:
        baked = bake_all(skel)
    b = Builder()
    mesh, materials, nverts, ntris = _build_mesh(b, mb, skel, weights)

    bones = skel["bones"]
    nb = len(bones)
    # node indices: 0 = mesh node, 1..nb = bones (bone i at node 1+i)
    bone_node0 = 1
    children = {i: [] for i in range(nb)}
    for i, bn in enumerate(bones):
        if bn["parent"] is not None:
            children[skel["index"][bn["parent"]]].append(bone_node0 + i)
    nodes = [{"name": "Agent_" + style["name"], "mesh": 0, "skin": 0}]
    for i, bn in enumerate(bones):
        par = bn["parent"]
        if par is None:
            trans = list(bn["head"])
        else:
            ph = bones[skel["index"][par]]["head"]
            trans = [bn["head"][0] - ph[0], bn["head"][1] - ph[1], bn["head"][2] - ph[2]]
        node = {"name": bn["name"], "translation": [round(v, 6) for v in trans]}
        if children[i]:
            node["children"] = children[i]
        nodes.append(node)

    skin, _ = _build_skin(b, skel)
    skin["joints"] = [bone_node0 + i for i in range(nb)]
    skin["skeleton"] = bone_node0  # Root bone

    channel_names = {"translation": "translation", "rotation": "rotation", "scale": "scale"}
    anims = []
    for clip in baked:
        times = clip["times"]
        t_acc = b.add_floats(times, len(times), "SCALAR", minmax=True)
        samplers = []
        channels = []
        for i, bn in enumerate(bones):
            nm = bn["name"]
            # rotation channel for every bone
            qflat = []
            for q in clip["rot"][nm]:
                qflat.extend(q)
            out_acc = b.add_floats(qflat, clip["nkeys"], "VEC4")
            samplers.append({"input": t_acc, "output": out_acc, "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers) - 1, "target": {"node": bone_node0 + i, "path": "rotation"}})
            if nm == "Hips":
                tflat = []
                for tr in clip["hips_trans"]:
                    tflat.extend(tr)
                tout = b.add_floats(tflat, clip["nkeys"], "VEC3")
                samplers.append({"input": t_acc, "output": tout, "interpolation": "LINEAR"})
                channels.append({"sampler": len(samplers) - 1, "target": {"node": bone_node0 + i, "path": "translation"}})
        anims.append({
            "name": clip["name"],
            "samplers": samplers,
            "channels": channels,
            "extras": {"loop": clip["loop"], "duration": clip["duration"], "fps": clip["fps"], "frames": clip["frames"]},
        })

    sockets = {
        "RightHand": {"bone": "Hand.R", "translation": [0.0, -0.075, 0.02], "rotation": [0.0, 0.0, 0.0, 1.0]},
        "LeftHand": {"bone": "Hand.L", "translation": [0.0, -0.075, 0.02], "rotation": [0.0, 0.0, 0.0, 1.0]},
        "Head": {"bone": "Head", "translation": [0.0, 0.18, 0.02], "rotation": [0.0, 0.0, 0.0, 1.0]},
        "Back": {"bone": "Chest", "translation": [0.0, 0.0, -0.16], "rotation": [0.0, 0.0, 0.0, 1.0]},
        "Muzzle": {"bone": "Hand.R", "translation": [0.0, -0.10, 0.26], "rotation": [0.0, 0.0, 0.0, 1.0]},
    }
    if socket_info:
        sockets.update(socket_info)

    gltf = {
        "asset": {"version": "2.0", "generator": "IronFront ModelForge 2.0 (pure Python)",
                  "extras": {"agent": style["name"], "team": style["team"], "units": "meters", "up": "+Y", "forward": "+Z"}},
        "scene": 0,
        "scenes": [{"name": "Agent_" + style["name"], "nodes": [0, bone_node0]}],
        "nodes": nodes,
        "meshes": [mesh],
        "materials": materials,
        "skins": [skin],
        "animations": anims,
        "accessors": b.accessors,
        "bufferViews": b.buffer_views,
        "buffers": [{"byteLength": 0}],
        "extras": {
            "sockets": sockets,
            "skeleton": [{"name": bn["name"], "parent": bn["parent"], "head": list(bn["head"]), "tail": list(bn["tail"])}
                         for bn in bones],
            "clips": [{"name": c["name"], "loop": c["loop"], "duration": c["duration"], "fps": round(c["fps"], 3)} for c in baked],
            "stats": {"vertices": nverts, "triangles": ntris, "joints": nb, "materials": len(materials)},
        },
    }
    # assemble binary
    gltf["buffers"][0]["byteLength"] = len(b.bin)
    # use_bone_hierarchy: roots order in scene: mesh node + Root bone node
    json_bytes = _pad4(json.dumps(gltf, separators=(",", ":")).encode("utf-8"), b" ")
    bin_bytes = _pad4(bytes(b.bin), b"\x00")
    total = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
    out = bytearray()
    out += struct.pack("<4sII", b"glTF", 2, total)
    out += struct.pack("<I4s", len(json_bytes), b"JSON") + json_bytes
    out += struct.pack("<I4s", len(bin_bytes), b"BIN\x00") + bin_bytes
    return bytes(out), {"verts": nverts, "tris": ntris, "materials": len(materials), "joints": nb,
                        "animations": len(anims), "bytes": total}


def write_agent_glb(style, mb, weights, out_path, baked=None):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    data, info = build_agent_glb(style, mb, weights, baked=baked)
    with open(out_path, "wb") as f:
        f.write(data)
    return info


# ---------------------------------------------------------------------------
# validation
# ---------------------------------------------------------------------------
def validate_glb(path_or_bytes):
    """Structural + semantic validation of a .glb. Returns dict of checks."""
    if isinstance(path_or_bytes, (bytes, bytearray)):
        data = bytes(path_or_bytes)
    else:
        with open(path_or_bytes, "rb") as f:
            data = f.read()
    errors = []
    if len(data) < 20:
        raise ValueError("file too small")
    magic, ver, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or ver != 2:
        errors.append("bad header")
    if length != len(data):
        errors.append("length mismatch")
    jlen, jtype = struct.unpack_from("<I4s", data, 12)
    if jtype != b"JSON":
        errors.append("first chunk not JSON")
    gltf = json.loads(data[20:20 + jlen].decode("utf-8"))
    off = 20 + jlen
    blen, btype = struct.unpack_from("<I4s", data, off)
    binc = data[off + 8: off + 8 + blen]
    if btype != b"BIN\x00":
        errors.append("second chunk not BIN")
    buf = gltf["buffers"][0]
    if buf["byteLength"] > len(binc):
        errors.append("buffer length exceeds BIN chunk")
    accs = gltf["accessors"]
    views = gltf["bufferViews"]
    ctype_size = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
    for i, a in enumerate(accs):
        if a["bufferView"] >= len(views):
            errors.append(f"accessor {i} bad view")
            continue
        v = views[a["bufferView"]]
        need = a["count"] * ncomp[a["type"]] * ctype_size[a["componentType"]]
        if v["byteOffset"] + need > buf["byteLength"]:
            errors.append(f"accessor {i} overruns buffer")
        if "min" in a:
            # verify min/max against actual data (float accessors only)
            if a["componentType"] == 5126:
                raw = binc[v["byteOffset"]: v["byteOffset"] + need]
                vals = struct.unpack("<" + "f" * (need // 4), raw)
                nc = ncomp[a["type"]]
                mn = [min(vals[k::nc]) for k in range(nc)]
                mx = [max(vals[k::nc]) for k in range(nc)]
                for k in range(nc):
                    if abs(mn[k] - a["min"][k]) > 1e-5 or abs(mx[k] - a["max"][k]) > 1e-5:
                        errors.append(f"accessor {i} min/max mismatch")
    # skin
    skin = gltf["skins"][0]
    joints = skin["joints"]
    if len(joints) != 24:
        errors.append(f"expected 24 joints, got {len(joints)}")
    ibm_acc = accs[skin["inverseBindMatrices"]]
    if ibm_acc["count"] != len(joints) or ibm_acc["type"] != "MAT4":
        errors.append("bad inverse bind accessor")
    # mesh primitives
    total_tris = 0
    total_verts = 0
    for prim in gltf["meshes"][0]["primitives"]:
        attrs = prim["attributes"]
        pos = accs[attrs["POSITION"]]
        n = pos["count"]
        total_verts = max(total_verts, n)
        wacc = accs[attrs["WEIGHTS_0"]]
        jacc = accs[attrs["JOINTS_0"]]
        if wacc["count"] != n or jacc["count"] != n:
            errors.append("attribute count mismatch")
        wv = views[wacc["bufferView"]]
        jv = views[jacc["bufferView"]]
        wraw = struct.unpack_from("<" + "f" * (n * 4), binc, wv["byteOffset"])
        jraw = binc[jv["byteOffset"]: jv["byteOffset"] + n * 4]
        for vi in range(n):
            s = wraw[vi * 4] + wraw[vi * 4 + 1] + wraw[vi * 4 + 2] + wraw[vi * 4 + 3]
            if abs(s - 1.0) > 1e-4:
                errors.append(f"weights sum {s} at vertex {vi}")
                break
            for k in range(4):
                if wraw[vi * 4 + k] > 0 and jraw[vi * 4 + k] >= len(joints):
                    errors.append(f"joint index out of range at vertex {vi}")
                    break
        iacc = accs[prim["indices"]]
        if iacc["count"] % 3 != 0:
            errors.append("index count not multiple of 3")
        total_tris += iacc["count"] // 3
        iv = views[iacc["bufferView"]]
        if iacc["componentType"] == 5123:
            idx = struct.unpack_from("<" + "H" * iacc["count"], binc, iv["byteOffset"])
        else:
            idx = struct.unpack_from("<" + "I" * iacc["count"], binc, iv["byteOffset"])
        if idx and max(idx) >= n:
            errors.append("index out of range")
    # animations
    node_count = len(gltf["nodes"])
    clip_report = []
    for an in gltf["animations"]:
        name = an["name"]
        ch_nodes = set()
        dur = 0.0
        for ch in an["channels"]:
            if ch["target"]["node"] >= node_count:
                errors.append(f"{name}: bad target node")
            if ch["target"]["path"] not in ("rotation", "translation", "scale"):
                errors.append(f"{name}: bad path")
            ch_nodes.add(ch["target"]["node"])
            s = an["samplers"][ch["sampler"]]
            tin = accs[s["input"]]
            tout = accs[s["output"]]
            if tin["count"] != tout["count"]:
                errors.append(f"{name}: key count mismatch")
            tv = views[tin["bufferView"]]
            tvals = struct.unpack_from("<" + "f" * tin["count"], binc, tv["byteOffset"])
            dur = max(dur, tvals[-1])
            for k in range(1, len(tvals)):
                if tvals[k] <= tvals[k - 1]:
                    errors.append(f"{name}: non-increasing time")
                    break
            if abs(tvals[0]) > 1e-6:
                errors.append(f"{name}: does not start at t=0")
            ov = views[tout["bufferView"]]
            if ch["target"]["path"] == "rotation":
                q = struct.unpack_from("<" + "f" * (tout["count"] * 4), binc, ov["byteOffset"])
                for k in range(tout["count"]):
                    qx, qy, qz, qw = q[k * 4:k * 4 + 4]
                    nrm = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw)
                    if abs(nrm - 1.0) > 1e-3:
                        errors.append(f"{name}: non-unit quaternion")
                        break
        if len(ch_nodes) != len(joints):
            errors.append(f"{name}: not all joints animated ({len(ch_nodes)}/{len(joints)})")
        clip_report.append({"name": name, "duration": round(dur, 3), "channels": len(an["channels"])})
    return {
        "ok": len(errors) == 0,
        "errors": errors[:20],
        "error_count": len(errors),
        "verts": total_verts, "tris": total_tris, "joints": len(joints),
        "materials": len(gltf["materials"]),
        "animations": clip_report,
    }


def read_glb_json(data):
    jlen, jtype = struct.unpack_from("<I4s", data, 12)
    return json.loads(data[20:20 + jlen].decode("utf-8"))


def sample_glb_pose(path, clip_name, frame, ni=20):
    """Read back an animation keyframe from a GLB and return local (quat, trans) per bone name."""
    with open(path, "rb") as f:
        data = f.read()
    gltf = read_glb_json(data)
    off = 20 + struct.unpack_from("<I", data, 12)[0]
    blen = struct.unpack_from("<I", data, off)[0]
    binc = data[off + 8: off + 8 + blen]
    accs, views = gltf["accessors"], gltf["bufferViews"]
    names = {i: n.get("name") for i, n in enumerate(gltf["nodes"])}

    def read_acc(ai, ncomp):
        a = accs[ai]
        v = views[a["bufferView"]]
        n = a["count"] * ncomp
        fmt = {5126: "f", 5123: "H", 5121: "B"}[a["componentType"]]
        return struct.unpack_from("<" + fmt * n, binc, v["byteOffset"])

    an = [a for a in gltf["animations"] if a["name"] == clip_name][0]
    out = {}
    for ch in an["channels"]:
        node = ch["target"]["node"]
        path_ = ch["target"]["path"]
        s = an["samplers"][ch["sampler"]]
        ti = read_acc(s["input"], 1)
        fi = min(frame, len(ti) - 1)
        if path_ == "rotation":
            o = read_acc(s["output"], 4)
            q = o[fi * 4: fi * 4 + 4]
            out.setdefault(names[node], {})["rot"] = q
        elif path_ == "translation":
            o = read_acc(s["output"], 3)
            out.setdefault(names[node], {})["trans"] = o[fi * 3: fi * 3 + 3]
    return out


if __name__ == "__main__":
    import time
    import agents
    t0 = time.time()
    style = agents.AGENTS[0]
    mb = agents.build_agent(style)
    sk = rig.build_skeleton(style)
    w = rig.compute_weights(mb, sk)
    data, info = build_agent_glb(style, mb, w)
    print("built", info, "in", round(time.time() - t0, 2), "s")
    rep = validate_glb(data)
    print("validate ok:", rep["ok"], "errors:", rep["errors"])
    for c in rep["animations"]:
        print("  ", c)
