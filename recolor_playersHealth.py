# -*- coding: utf-8 -*-
# KRYSYS.HP.Sport: recolor playersHealth.swf to tournament palette.
# Python 2.7 / 3.x compatible, stdlib only (no PIL).
#
# What it does (parsing, no blind byte patching):
#   1. "default" skin: solid DefineShape fills
#        ally  green #669900 -> TOURN_ALLY
#        enemy red   #9A0201 -> TOURN_ENEMY
#   2. "shine" skin: DefineBitsLossless2 ARGB bitmaps, hue-rotated
#        green bitmap -> blue (TOURN_ALLY hue), red bitmap -> TOURN_ENEMY hue
#      (colorblind purple assets are left untouched)
#
# Usage: python recolor_playersHealth.py <in.swf> <out.swf>

from __future__ import print_function
import colorsys
import json
import os
import struct
import sys
import zlib

# --- tournament palette (read from config.json if available) ---------------
_DEFAULT_ALLY = (68, 114, 196)    # #4472C4 muted broadcast blue
_DEFAULT_ENEMY = (185, 66, 66)    # #B94242 muted broadcast red

def _read_config_colors():
    """Read barColorAlly/barColorEnemy from config.json."""
    _tanki = os.environ.get('TANKI_DIR', r'E:\Games\Tanki')
    paths = [
        os.path.join(os.getcwd(), 'mods', 'configs', 'KRYSYS.HPSport', 'config.json'),
        os.path.join(_tanki, 'mods', 'configs', 'KRYSYS.HPSport', 'config.json'),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'mods', 'configs', 'KRYSYS.HPSport', 'config.json'),
    ]
    for p in paths:
        try:
            with open(p, 'r') as f:
                cfg = json.load(f)
            nb = cfg.get('nativebar', {})
            ally = tuple(nb.get('barColorAlly', list(_DEFAULT_ALLY)))[:3]
            enemy = tuple(nb.get('barColorEnemy', list(_DEFAULT_ENEMY)))[:3]
            print('  recolor: config colors from %s -> ally=%s enemy=%s' % (p, ally, enemy))
            return ally, enemy
        except Exception:
            continue
    print('  recolor: no config found, using defaults ally=%s enemy=%s' % (_DEFAULT_ALLY, _DEFAULT_ENEMY))
    return _DEFAULT_ALLY, _DEFAULT_ENEMY

TOURN_ALLY, TOURN_ENEMY = _read_config_colors()

# exact source colors baked in the SWF (verified by parsing v2025-08-29)
SRC_SOLID_ALLY = (102, 153, 0)     # #669900 default-ally
SRC_SOLID_ENEMY = (154, 2, 1)      # #9A0201 default-enemy
SRC_SHINE_ALLY = (149, 198, 60)    # dominant of shine-ally bitmap
SRC_SHINE_ENEMY = (228, 91, 73)    # dominant of shine-enemy bitmap


def _u8(data, pos):
    return struct.unpack_from('B', data, pos)[0]


class BitReader(object):
    def __init__(self, data, pos=0):
        self.data = data
        self.byte = pos
        self.bit = 0

    def read_ub(self, n):
        v = 0
        for _ in range(n):
            v = (v << 1) | ((_u8(self.data, self.byte) >> (7 - self.bit)) & 1)
            self.bit += 1
            if self.bit == 8:
                self.bit = 0
                self.byte += 1
        return v

    def read_sb(self, n):
        v = self.read_ub(n)
        if v & (1 << (n - 1)):
            v -= (1 << n)
        return v

    def align(self):
        if self.bit:
            self.bit = 0
            self.byte += 1


def skip_rect(data, pos):
    br = BitReader(data, pos)
    nbits = br.read_ub(5)
    for _ in range(4):
        br.read_sb(nbits)
    br.align()
    return br.byte


def skip_matrix(data, pos):
    br = BitReader(data, pos)
    if br.read_ub(1):
        nb = br.read_ub(5)
        br.read_sb(nb)
        br.read_sb(nb)
    if br.read_ub(1):
        nb = br.read_ub(5)
        br.read_sb(nb)
        br.read_sb(nb)
    nb = br.read_ub(5)
    br.read_sb(nb)
    br.read_sb(nb)
    br.align()
    return br.byte


def iter_tags(body, pos):
    """Yield (code, tag_pos, data_pos, data_len). Stops at End tag."""
    while pos < len(body):
        code_len = struct.unpack_from('<H', body, pos)[0]
        code = code_len >> 6
        length = code_len & 0x3F
        header = 2
        if length == 0x3F:
            length = struct.unpack_from('<I', body, pos + 2)[0]
            header = 6
        yield code, pos, pos + header, length
        pos += header + length
        if code == 0:
            break


def solid_fill_offsets(body, data_pos, shape_ver):
    """Return [(abs_offset_of_rgb, (r,g,b))] for solid fills of a DefineShape tag."""
    pos = data_pos + 2                     # shape id
    pos = skip_rect(body, pos)             # shape bounds
    if shape_ver == 4:
        pos = skip_rect(body, pos)
        pos += 1
    out = []
    count = _u8(body, pos)
    pos += 1
    if count == 0xFF and shape_ver >= 2:
        count = struct.unpack_from('<H', body, pos)[0]
        pos += 2
    for _ in range(count):
        ftype = _u8(body, pos)
        pos += 1
        if ftype == 0x00:
            rgb = (_u8(body, pos), _u8(body, pos + 1), _u8(body, pos + 2))
            out.append((pos, rgb))
            pos += 4 if shape_ver >= 3 else 3
        elif ftype in (0x10, 0x12, 0x13):
            pos = skip_matrix(body, pos)
            n = _u8(body, pos) & 0x0F
            pos += 1
            pos += n * (4 if shape_ver >= 3 else 3) + n  # ratio+color per record
            if ftype == 0x13:
                pos += 1
        elif ftype in (0x40, 0x41, 0x42, 0x43):
            pos += 2
            pos = skip_matrix(body, pos)
        else:
            raise ValueError('unknown fill type 0x%02x' % ftype)
    return out


def hue_transform(pixels, src_rgb, dst_rgb):
    """Rotate hue / rescale sat+val of premultiplied ARGB pixel bytes so that
    src_rgb maps onto dst_rgb; keeps internal gradients. Returns new bytes."""
    sh, ss, sv = colorsys.rgb_to_hsv(src_rgb[0] / 255.0, src_rgb[1] / 255.0, src_rgb[2] / 255.0)
    dh, ds, dv = colorsys.rgb_to_hsv(dst_rgb[0] / 255.0, dst_rgb[1] / 255.0, dst_rgb[2] / 255.0)
    dhue = dh - sh
    smul = (ds / ss) if ss > 1e-6 else 1.0
    vmul = (dv / sv) if sv > 1e-6 else 1.0
    out = bytearray(pixels)
    cache = {}
    for i in range(0, len(out), 4):
        a = out[i]
        r, g, b = out[i + 1], out[i + 2], out[i + 3]
        key = (a, r, g, b)
        got = cache.get(key)
        if got is None:
            if a == 0:
                got = (r, g, b)
            else:
                # un-premultiply
                ur = min(255, r * 255 // a)
                ug = min(255, g * 255 // a)
                ub = min(255, b * 255 // a)
                h, s, v = colorsys.rgb_to_hsv(ur / 255.0, ug / 255.0, ub / 255.0)
                h = (h + dhue) % 1.0
                s = min(1.0, max(0.0, s * smul))
                v = min(1.0, max(0.0, v * vmul))
                nr, ng, nb = colorsys.hsv_to_rgb(h, s, v)
                # re-premultiply
                got = (int(round(nr * 255)) * a // 255,
                       int(round(ng * 255)) * a // 255,
                       int(round(nb * 255)) * a // 255)
            cache[key] = got
        out[i + 1], out[i + 2], out[i + 3] = got
    return bytes(out)


def classify_bitmap(pixels):
    """'ally' (green), 'enemy' (red/orange) or None, by average hue of opaque pixels."""
    tr = tg = tb = n = 0
    for i in range(0, len(pixels), 4):
        a = pixels[i] if isinstance(pixels[i], int) else ord(pixels[i])
        if a < 200:
            continue
        px = pixels[i + 1:i + 4]
        r, g, b = (px[0], px[1], px[2]) if isinstance(px[0], int) else (ord(px[0]), ord(px[1]), ord(px[2]))
        tr += r
        tg += g
        tb += b
        n += 1
    if not n:
        return None
    r, g, b = tr / float(n) / 255, tg / float(n) / 255, tb / float(n) / 255
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    deg = h * 360.0
    if s < 0.25:
        return None
    if 60 <= deg <= 160:
        return 'ally'
    if deg <= 25 or deg >= 345:
        return 'enemy'
    return None            # purple colorblind etc.


def make_tag(code, payload):
    if len(payload) >= 0x3F:
        return struct.pack('<HI', (code << 6) | 0x3F, len(payload)) + payload
    return struct.pack('<H', (code << 6) | len(payload)) + payload


def recolor(swf_bytes):
    sig = swf_bytes[:3]
    if sig not in (b'CWS', 'CWS'):
        raise ValueError('expected zlib-compressed SWF (CWS)')
    version = swf_bytes[3] if isinstance(swf_bytes[3], int) else ord(swf_bytes[3])
    body = bytearray(zlib.decompress(swf_bytes[8:]))

    header_end = skip_rect(body, 0) + 4    # rect + framerate + framecount
    patched_solids = []
    bitmap_jobs = []                       # (tag_pos, data_pos, length, kind)

    for code, tag_pos, data_pos, length in iter_tags(bytes(body), header_end):
        if code in (2, 22, 32, 83):        # DefineShape 1..4
            ver = {2: 1, 22: 2, 32: 3, 83: 4}[code]
            try:
                fills = solid_fill_offsets(bytes(body), data_pos, ver)
            except ValueError:
                continue
            for off, rgb in fills:
                if rgb == SRC_SOLID_ALLY:
                    body[off:off + 3] = bytearray(TOURN_ALLY)
                    patched_solids.append(('ally', off))
                elif rgb == SRC_SOLID_ENEMY:
                    body[off:off + 3] = bytearray(TOURN_ENEMY)
                    patched_solids.append(('enemy', off))
        elif code == 36:                   # DefineBitsLossless2
            fmt = _u8(body, data_pos + 2)
            if fmt == 5:
                bitmap_jobs.append((tag_pos, data_pos, length))

    # rebuild bitmaps back-to-front so earlier offsets stay valid
    recolored_bitmaps = []
    for tag_pos, data_pos, length in reversed(bitmap_jobs):
        head = bytes(body[data_pos:data_pos + 7])          # id, fmt, w, h
        pixels = zlib.decompress(bytes(body[data_pos + 7:data_pos + length]))
        kind = classify_bitmap(bytearray(pixels))
        if kind == 'ally':
            pixels = hue_transform(bytearray(pixels), SRC_SHINE_ALLY, TOURN_ALLY)
        elif kind == 'enemy':
            pixels = hue_transform(bytearray(pixels), SRC_SHINE_ENEMY, TOURN_ENEMY)
        else:
            continue
        bid = struct.unpack_from('<H', head, 0)[0]
        recolored_bitmaps.append((bid, kind))
        new_payload = head + zlib.compress(pixels, 9)
        new_tag = make_tag(36, new_payload)
        tag_header = data_pos - tag_pos
        body[tag_pos:data_pos + length] = new_tag

    new_body = bytes(body)
    out = (b'CWS' + struct.pack('B', version) +
           struct.pack('<I', 8 + len(new_body)) + zlib.compress(new_body, 9))
    return out, patched_solids, recolored_bitmaps


def main():
    if len(sys.argv) != 3:
        print(__doc__ or 'usage: recolor_playersHealth.py <in.swf> <out.swf>')
        sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, 'rb') as f:
        data = f.read()
    out, solids, bitmaps = recolor(data)
    if len(solids) < 2:
        raise SystemExit('FAILED: expected >=2 solid patches (ally+enemy), got %r' % solids)
    if len(bitmaps) < 2:
        raise SystemExit('FAILED: expected >=2 bitmap recolors (ally+enemy), got %r' % bitmaps)
    with open(dst, 'wb') as f:
        f.write(out)
    print('recolored OK: solids=%r bitmaps=%r -> %s (%d bytes)' % (solids, bitmaps, dst, len(out)))


if __name__ == '__main__':
    main()
