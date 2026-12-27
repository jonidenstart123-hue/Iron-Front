"""
ModelForge contact-sheet composer with a built-in 5x7 pixel font (pure Python).
Builds labeled grids from rendered preview PNGs for Docs/Previews.
"""
import os
from render import read_png, write_png

FONT = {
    'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    'C': [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    'D': ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'G': [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    'J': ["..###", "....#", "....#", "....#", "....#", "#...#", ".###."],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    'N': ["#...#", "##..#", "#.#.#", "#.#.#", "#..##", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    'X': ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    '0': [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    '2': [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    '3': ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    '4': ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    '5': ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    '6': [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    '7': ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    '8': [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    '9': [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    '-': [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    '.': [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ',': [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    '/': ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    ':': [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    '+': [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    '_': [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
    '(': ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ')': [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    '%': ["##..#", "##..#", "...#.", "..#..", ".#...", "#..##", "#..##"],
    '&': [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
    '#': [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
    '|': ["..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    '!': ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    '\'': ["..#..", "..#..", ".....", ".....", ".....", ".....", "....."],
    '*': [".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."],
    '=': [".....", ".....", "#####", ".....", "#####", ".....", "....."],
    '>': ["#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."],
    '<': ["....#", "...#.", "..#..", ".#...", "..#..", "...#.", "....#"],
    ' ': [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def text_width(text, scale=2):
    return len(text) * 6 * scale - scale


def draw_text(buf, W, H, x, y, text, color=(230, 236, 244), scale=2, alpha=1.0):
    """Blend bitmap text into an RGB bytearray buffer."""
    r, g, b = color
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[' '])
        for gy, row in enumerate(glyph):
            for gx, c in enumerate(row):
                if c != '#':
                    continue
                px0 = x + gx * scale
                py0 = y + gy * scale
                for dy in range(scale):
                    py = py0 + dy
                    if py < 0 or py >= H:
                        continue
                    for dx in range(scale):
                        px = px0 + dx
                        if px < 0 or px >= W:
                            continue
                        i = (py * W + px) * 3
                        if alpha >= 0.999:
                            buf[i] = r; buf[i + 1] = g; buf[i + 2] = b
                        else:
                            ia = 1.0 - alpha
                            buf[i] = int(buf[i] * ia + r * alpha)
                            buf[i + 1] = int(buf[i + 1] * ia + g * alpha)
                            buf[i + 2] = int(buf[i + 2] * ia + b * alpha)
        x += 6 * scale


def fill_rect(buf, W, H, x0, y0, x1, y1, color, alpha=1.0):
    r, g, b = color
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(W, x1); y1 = min(H, y1)
    ia = 1.0 - alpha
    for y in range(y0, y1):
        row = y * W * 3
        for x in range(x0, x1):
            i = row + x * 3
            if alpha >= 0.999:
                buf[i] = r; buf[i + 1] = g; buf[i + 2] = b
            else:
                buf[i] = int(buf[i] * ia + r * alpha)
                buf[i + 1] = int(buf[i + 1] * ia + g * alpha)
                buf[i + 2] = int(buf[i + 2] * ia + b * alpha)


def blit(buf, W, H, src, sw, sh, ox, oy):
    for y in range(sh):
        dy = oy + y
        if dy < 0 or dy >= H:
            continue
        s = y * sw * 3
        d = (dy * W + ox) * 3
        buf[d:d + sw * 3] = src[s:s + sw * 3]


def compose_sheet(items, cols, out_path, title=None, subtitle=None, pad=16,
                  header=70, footer=10, bg=(11, 14, 20), cell_bg=(14, 17, 24),
                  label_scale=3, sub_scale=2, accent=(86, 196, 236)):
    """Compose a labeled contact sheet.

    items: list of dicts/tuples (image_path, label[, sublabel]) or dict
           {"path":..., "label":..., "sub":...}. Same image dimensions expected.
    """
    norm = []
    for it in items:
        if isinstance(it, dict):
            norm.append((it["path"], it.get("label", ""), it.get("sub", "")))
        else:
            norm.append((it[0], it[1] if len(it) > 1 else "", it[2] if len(it) > 2 else ""))
    imgs = [read_png(p) for p, _, _ in norm]
    cw, ch = imgs[0][0], imgs[0][1]
    rows = (len(imgs) + cols - 1) // cols
    top = header if (title or subtitle) else 0
    W = cols * cw + (cols + 1) * pad
    H = top + rows * ch + (rows + 1) * pad + footer
    buf = bytearray(W * H * 3)
    for i in range(W * H):
        buf[i * 3] = bg[0]; buf[i * 3 + 1] = bg[1]; buf[i * 3 + 2] = bg[2]
    if title:
        fill_rect(buf, W, H, 0, 0, W, top - 6, (15, 19, 28))
        fill_rect(buf, W, H, 0, top - 8, W, top - 6, accent)
        fill_rect(buf, W, H, pad, 20, pad + 6, top - 26, accent)
        draw_text(buf, W, H, pad + 20, 20, title, (236, 241, 248), scale=3)
        if subtitle:
            sw = text_width(subtitle, 2)
            draw_text(buf, W, H, max(pad, W - pad - sw), 26, subtitle, (132, 148, 168), scale=2)
    for idx, ((iw, ih, data), (_, label, sub)) in enumerate(zip(imgs, norm)):
        r, c = divmod(idx, cols)
        ox = pad + c * (cw + pad)
        oy = top + pad + r * (ch + pad)
        fill_rect(buf, W, H, ox - 1, oy - 1, ox + iw + 1, oy + ih + 1, cell_bg)
        blit(buf, W, H, data, iw, ih, ox, oy)
        # label plate bottom-left (auto-fit pixel-font scale so long labels never clip)
        ls = label_scale
        while ls > 1 and text_width(label, ls) > cw - 28:
            ls -= 1
        ss = sub_scale
        while ss > 1 and sub and text_width(sub, ss) > cw - 28:
            ss -= 1
        label_h = 7 * ls
        sub_h = 7 * ss if sub else 0
        plate_h = 12 + label_h + (6 + sub_h if sub else 0)
        plate_w = min(cw, max(text_width(label, ls), text_width(sub, ss) if sub else 0) + 28)
        fill_rect(buf, W, H, ox, oy + ih - plate_h, ox + plate_w, oy + ih, (8, 11, 17), alpha=0.72)
        fill_rect(buf, W, H, ox, oy + ih - plate_h, ox + 3, oy + ih, accent)
        ty = oy + ih - plate_h + 8
        draw_text(buf, W, H, ox + 14, ty, label, (240, 244, 250), scale=ls)
        if sub:
            draw_text(buf, W, H, ox + 14, ty + label_h + 7, sub, (150, 190, 214), scale=ss)
    write_png(out_path, W, H, buf)
    return out_path


def compose_raw_grid(image_paths, cols, out_path, pad=14, bg=(12, 15, 21)):
    """Plain grid without labels/header (kept for quick QA strips)."""
    imgs = [read_png(p) for p in image_paths]
    cw, ch = imgs[0][0], imgs[0][1]
    rows = (len(imgs) + cols - 1) // cols
    W = cols * cw + (cols + 1) * pad
    H = rows * ch + (rows + 1) * pad
    buf = bytearray(W * H * 3)
    for i in range(W * H):
        buf[i * 3] = bg[0]; buf[i * 3 + 1] = bg[1]; buf[i * 3 + 2] = bg[2]
    for idx, (iw, ih, data) in enumerate(imgs):
        r, c = divmod(idx, cols)
        blit(buf, W, H, data, iw, ih, pad + c * (cw + pad), pad + r * (ch + pad))
    write_png(out_path, W, H, buf)
    return out_path
