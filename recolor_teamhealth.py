# -*- coding: utf-8 -*-
# KRYSYS.HP.Sport: restyle TeamHealth.swf (WGL panel) to tournament palette.
# Python 2.7 / 3.x compatible, stdlib only.
#
# What it does:
#   1. DoABC constant pool: green color ints -> tournament blue family,
#      pure red ints -> muted tournament red family (same varint length,
#      in-place, offsets preserved). Purple colorblind & oranges untouched.
#   2. String pool: '#A9FD00' / '#FF0000' -> '#FFFFFF', '#FFB0B0' -> '#E8E8E8'
#      (same length, in-place).
#   3. WGL background bitmap (DefineBitsLossless2): green/red corner tabs
#      hue-shifted to the same blue/red families (per-pixel classify).
#      JPEG colorblind background untouched.
#
# Usage: python recolor_teamhealth.py <in.swf> <out.swf>

from __future__ import print_function
import colorsys
import struct
import sys
import zlib

TOURN_ALLY = (68, 114, 196)     # #4472C4
TOURN_ENEMY = (185, 66, 66)     # #B94242

STRING_MAP = {
    b'#A9FD00': b'#FFFFFF',
    b'#FF0000': b'#FFFFFF',
    b'#FFB0B0': b'#E8E8E8',
}


def _u8(data, pos):
    return struct.unpack_from('B', data, pos)[0]


def read_u30(data, p):
    v = 0
    shift = 0
    while True:
        b = _u8(data, p)
        p += 1
        v |= (b & 0x7F) << shift
        if not (b & 0x80):
            break
        shift += 7
    return v, p


def encode_u30(v):
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def iter_tags(body, pos):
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


def skip_rect(data, pos):
    nbits = _u8(data, pos) >> 3
    bits = 5 + 4 * nbits
    return pos + (bits + 7) // 8


# ---------------------------------------------------------------- color math

def classify_rgb(r, g, b):
    if max(r, g, b) < 64:
        return None                      # слишком тёмное: скорее число, не цвет
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    deg = h * 360.0
    if s < 0.35:
        return None
    if 70.0 <= deg <= 165.0:
        return 'green'
    if (deg <= 8.0 or deg >= 350.0) and s >= 0.6:
        return 'red'
    return None


def retarget(r, g, b, kind):
    """Map color into the tournament family, preserving relative s/v."""
    if kind == 'green':
        th, ts, tv = colorsys.rgb_to_hsv(TOURN_ALLY[0] / 255.0, TOURN_ALLY[1] / 255.0, TOURN_ALLY[2] / 255.0)
        sh, ss, sv = colorsys.rgb_to_hsv(116 / 255.0, 199 / 255.0, 48 / 255.0)  # #74C730 bar dominant
    else:
        th, ts, tv = colorsys.rgb_to_hsv(TOURN_ENEMY[0] / 255.0, TOURN_ENEMY[1] / 255.0, TOURN_ENEMY[2] / 255.0)
        sh, ss, sv = colorsys.rgb_to_hsv(225 / 255.0, 31 / 255.0, 17 / 255.0)  # #E11F11 dominant
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    h = (h + (th - sh)) % 1.0
    s = min(1.0, max(0.0, s * (ts / ss if ss > 1e-6 else 1.0)))
    v = min(1.0, max(0.0, v * (tv / sv if sv > 1e-6 else 1.0)))
    nr, ng, nb = colorsys.hsv_to_rgb(h, s, v)
    return int(round(nr * 255)), int(round(ng * 255)), int(round(nb * 255))


def fit_varint_len(value, kind, target_len):
    """Return a color whose u30 encoding is exactly target_len bytes."""
    if len(encode_u30(value)) == target_len:
        return value
    # scale value into the valid range for target_len, keeping it a sane color
    lo = 1 << (7 * (target_len - 1)) if target_len > 1 else 0
    hi = (1 << (7 * target_len)) - 1
    if kind == 'green':
        presets = [0x4472C4, 0x1080C0, 0x3D6EC7, 0x0F79D0]
    else:
        presets = [0xB94242, 0x1F5060, 0xC24B4B]
    for pcolor in presets:
        if lo <= pcolor <= hi:
            return pcolor
    return None


# ---------------------------------------------------------------- ABC patch

def patch_abc(body, data_pos, length):
    """In-place patch of DoABC constant pool. Returns (n_ints, n_strings)."""
    p = data_pos + 4                       # flags
    while _u8(body, p) != 0:
        p += 1
    p += 1
    p += 4                                 # minor+major
    end = data_pos + length

    int_count, p = read_u30(body, p)
    patched_ints = []
    for i in range(1, int_count):
        off = p
        v, p = read_u30(body, p)
        if 0x000100 <= v <= 0xFFFFFF and v != 0xBB99FF:
            r, g, b = (v >> 16) & 255, (v >> 8) & 255, v & 255
            kind = classify_rgb(r, g, b)
            if kind:
                nr, ng, nb = retarget(r, g, b, kind)
                nv = (nr << 16) | (ng << 8) | nb
                nv = fit_varint_len(nv, kind, p - off)
                if nv is not None:
                    enc = encode_u30(nv)
                    assert len(enc) == p - off
                    body[off:p] = enc
                    patched_ints.append(('#%06X' % v, '#%06X' % nv))

    uint_count, p = read_u30(body, p)
    for i in range(1, uint_count):
        _, p = read_u30(body, p)
    double_count, p = read_u30(body, p)
    if double_count:
        p += 8 * (double_count - 1)
    string_count, p = read_u30(body, p)
    for i in range(1, string_count):
        ln, p2 = read_u30(body, p)
        p = p2 + ln
    assert p <= end
    # hex-цвета встречаются ПОДСТРОКАМИ внутри html-шаблонов строкового пула —
    # заменяем по всему телу DoABC (длина не меняется, офсеты целы)
    patched_strs = []
    region = bytes(body[data_pos:data_pos + length])
    for needle, repl in STRING_MAP.items():
        assert len(needle) == len(repl)
        count = region.count(needle)
        if count:
            region = region.replace(needle, repl)
            patched_strs.append((needle.decode(), repl.decode(), count))
    body[data_pos:data_pos + length] = region
    return patched_ints, patched_strs


# ---------------------------------------------------------------- bitmaps

def recolor_pixels(pixels):
    """Per-pixel selective hue-shift of premultiplied ARGB data."""
    out = bytearray(pixels)
    cache = {}
    changed = 0
    for i in range(0, len(out), 4):
        a, r, g, b = out[i], out[i + 1], out[i + 2], out[i + 3]
        key = (a, r, g, b)
        got = cache.get(key)
        if got is None:
            if a == 0:
                got = (r, g, b, False)
            else:
                ur = min(255, r * 255 // a)
                ug = min(255, g * 255 // a)
                ub = min(255, b * 255 // a)
                kind = classify_rgb(ur, ug, ub)
                if kind:
                    nr, ng, nb = retarget(ur, ug, ub, kind)
                    got = (nr * a // 255, ng * a // 255, nb * a // 255, True)
                else:
                    got = (r, g, b, False)
            cache[key] = got
        if got[3]:
            out[i + 1], out[i + 2], out[i + 3] = got[0], got[1], got[2]
            changed += 1
    return bytes(out), changed


def make_tag(code, payload):
    if len(payload) >= 0x3F:
        return struct.pack('<HI', (code << 6) | 0x3F, len(payload)) + payload
    return struct.pack('<H', (code << 6) | len(payload)) + payload


# ---------------------------------------------------------------- main

def recolor(swf_bytes):
    if swf_bytes[:3] not in (b'CWS', 'CWS'):
        raise ValueError('expected CWS swf')
    version = swf_bytes[3] if isinstance(swf_bytes[3], int) else ord(swf_bytes[3])
    body = bytearray(zlib.decompress(swf_bytes[8:]))

    header_end = skip_rect(body, 0) + 4
    abc_report = None
    bitmap_jobs = []
    for code, tag_pos, data_pos, length in iter_tags(bytes(body), header_end):
        if code == 82:                     # DoABC — in-place, offsets stable
            abc_report = patch_abc(body, data_pos, length)
        elif code == 36:                   # DefineBitsLossless2
            fmt = _u8(body, data_pos + 2)
            if fmt == 5:
                bitmap_jobs.append((tag_pos, data_pos, length))

    bitmap_report = []
    for tag_pos, data_pos, length in reversed(bitmap_jobs):
        head = bytes(body[data_pos:data_pos + 7])
        pixels = zlib.decompress(bytes(body[data_pos + 7:data_pos + length]))
        new_pixels, changed = recolor_pixels(bytearray(pixels))
        if not changed:
            continue
        bid = struct.unpack_from('<H', head, 0)[0]
        bitmap_report.append((bid, changed))
        new_tag = make_tag(36, head + zlib.compress(new_pixels, 9))
        body[tag_pos:data_pos + length] = new_tag

    new_body = bytes(body)
    out = (b'CWS' + struct.pack('B', version)
           + struct.pack('<I', 8 + len(new_body)) + zlib.compress(new_body, 9))
    return out, abc_report, bitmap_report


def main():
    if len(sys.argv) != 3:
        print('usage: recolor_teamhealth.py <in.swf> <out.swf>')
        sys.exit(1)
    with open(sys.argv[1], 'rb') as f:
        data = f.read()
    out, abc_report, bitmap_report = recolor(data)
    if not abc_report or not abc_report[0]:
        raise SystemExit('FAILED: no ABC ints patched')
    ints, strs = abc_report
    with open(sys.argv[2], 'wb') as f:
        f.write(out)
    print('TeamHealth recolored: %d ints, %d strings, bitmaps=%r -> %s (%d bytes)'
          % (len(ints), len(strs), bitmap_report, sys.argv[2], len(out)))
    for a, b in ints:
        print('  int %s -> %s' % (a, b))
    for a, b, n in strs:
        print('  str %s -> %s x%d' % (a, b, n))


if __name__ == '__main__':
    main()
