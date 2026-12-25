#!/usr/bin/env python3
"""DeAI Mark font: 260 cliche phrases compiled into calt, marked while typing.
Base Noto Sans SC (OFL), wght=400 instance, subset GB2312+ASCII+fullwidth+phrase chars.
Mark glyph = original component + wavy underline component, COLR colored
(original layer uses foreground colorID 0xFFFF). Grade 3 red thick / 2 orange / 1 dark yellow thin.
"""
import json, subprocess, sys, math, os
DEMO = os.environ.get('DEMO') == '1'
PHRASEONLY = os.environ.get('PHRASEONLY') == '1'
from pathlib import Path

HERE = Path(__file__).parent
phrases = json.load(open(HERE / 'phrases.json'))

# ---------- 1. instance + subset ----------
chars = set()
for b1 in ([] if PHRASEONLY else range(0xB0, 0xD8) if DEMO else range(0xA1, 0xF8)):
    for b2 in range(0xA1, 0xFF):
        try:
            chars.add(bytes([b1, b2]).decode('gb2312'))
        except Exception:
            pass
chars |= {chr(c) for c in range(0x20, 0x7F)}
chars |= set('，。、；：？！·…—「」『』《》〈〉【】（）％＃＠＆＊＋－＝／＼｜～｀＄＾＿｛｝［］＜＞＂＇　')
for p in phrases:
    chars |= set(p['phrase'])
unicodes = ','.join(f'U+{ord(c):04X}' for c in sorted(chars))
print('subset chars', len(chars))

subprocess.run([sys.executable, '-m', 'fontTools.varLib.instancer',
                str(HERE / 'NotoSansSC-var.ttf'), 'wght=400',
                '-o', str(HERE / 'base400.ttf')], check=True, capture_output=True)
subprocess.run([sys.executable, '-m', 'fontTools.subset', str(HERE / 'base400.ttf'),
                f'--unicodes={unicodes}',
                '--layout-features=*', '--name-IDs=*', '--notdef-outline',
                f'--output-file={HERE / "base-subset.ttf"}'],
               check=True, capture_output=True)

# ---------- 2. mark glyphs ----------
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent, GlyphCoordinates
from fontTools.ttLib.tables.C_O_L_R_ import LayerRecord
from fontTools.ttLib.tables.C_P_A_L_ import Color
from fontTools.ttLib.tables.ttProgram import Program

font = TTFont(HERE / 'base-subset.ttf')
cmap = font.getBestCmap()
glyf, hmtx = font['glyf'], font['hmtx']
_vmtx_old = dict(font['vmtx'].metrics) if 'vmtx' in font else {}
order = font.getGlyphOrder()

phrase_chars = sorted(set(''.join(p['phrase'] for p in phrases)))
missing = [c for c in phrase_chars if ord(c) not in cmap]
print('phrase chars', len(phrase_chars), 'missing', missing)
mark_chars = set(phrase_chars)
for c in list(phrase_chars):
    if c.isascii() and c.isalpha():
        mark_chars |= {c.lower(), c.upper()}

def wave_glyph(width, thick):
    g = Glyph()
    period, amp, base = 160.0, 28.0, -185.0
    n = max(8, int(width / 20))
    top, bot = [], []
    for i in range(n + 1):
        x = width * i / n
        y = base + amp * math.sin(2 * math.pi * x / period)
        top.append((x, y + thick))
        bot.append((x, y))
    pts = top + bot[::-1]
    g.numberOfContours = 1
    g.coordinates = GlyphCoordinates([(round(x), round(y)) for x, y in pts])
    g.endPtsOfContours = [len(pts) - 1]
    g.flags = [1] * len(pts)
    g.program = Program()
    return g

THICK = {3: 95, 2: 60, 1: 34}
wave_names = {}
new_glyphs = {}
for grade, thick in THICK.items():
    for c in sorted(mark_chars):
        if ord(c) not in cmap:
            continue
        name = cmap[ord(c)]
        width = hmtx[name][0]
        wkey = (width, grade)
        if wkey not in wave_names:
            wname = f'_wave{width}g{grade}'
            wave_names[wkey] = wname
            new_glyphs[wname] = (wave_glyph(width, thick), (width, 0))
        g = Glyph()
        g.numberOfContours = -1
        c1 = GlyphComponent(); c1.glyphName = name; c1.x = c1.y = 0; c1.flags = 0x04 | 0x02
        c2 = GlyphComponent(); c2.glyphName = wave_names[wkey]; c2.x = c2.y = 0; c2.flags = 0x04 | 0x02
        g.components = [c1, c2]
        new_glyphs[f'{name}.mark{grade}'] = (g, (width, hmtx[name][1]))

for name, (g, metrics) in new_glyphs.items():
    glyf[name] = g
    hmtx[name] = metrics
order = list(font.getGlyphOrder())
font.setGlyphOrder(order)
font['maxp'].numGlyphs = len(order)
font['hhea'].numberOfHMetrics = len(order)
if 'vmtx' in font:
    _vmtx = font['vmtx']
    _vmtx.metrics = dict(_vmtx_old)
    for _name in new_glyphs:
        _base = _name.rsplit('.mark', 1)[0]
        _vmtx.metrics[_name] = _vmtx_old.get(_base, (1000, 0))
    font['vhea'].numberOfVMetrics = len(order)
for name in new_glyphs:
    glyf[name].recalcBounds(glyf)
print('glyphs total', len(order), 'added', len(new_glyphs))

# ---------- 3. COLR/CPAL ----------
cpal = newTable('CPAL')
cpal.version = 0
cpal.numPaletteEntries = 3
cpal.palettes = [[Color(217, 45, 32, 255), Color(230, 126, 34, 255), Color(190, 160, 20, 255)]]
cpal.paletteTypes = None
cpal.paletteLabels = None
cpal.paletteEntryLabels = None
font['CPAL'] = cpal

colr = newTable('COLR')
colr.version = 0
colr.ColorLayers = {}
for name in new_glyphs:
    if '.mark' in name:
        grade = int(name[-1])
        base_name = name.rsplit('.mark', 1)[0]
        l1 = LayerRecord(); l1.name = base_name; l1.colorID = 0xFFFF
        l2 = LayerRecord(); l2.name = wave_names[(hmtx[base_name][0], grade)]; l2.colorID = 3 - grade
        colr.ColorLayers[name] = [l1, l2]
font['COLR'] = colr

# ---------- 4. rename ----------
name_tbl = font['name']
for nid, val in [(1, 'DeAI Mark'), (2, 'Regular'), (4, 'DeAI Mark'),
                 (6, 'DeAI-Mark'), (16, 'DeAI Mark'), (17, 'Regular')]:
    name_tbl.setName(val, nid, 3, 1, 0x409)
    name_tbl.setName(val, nid, 1, 0, 0)
font['OS/2'].usWinDescent = max(font['OS/2'].usWinDescent, 320)
font['hhea'].descent = min(font['hhea'].descent, -320)

# ---------- 5. calt rules ----------
def glyph_seq(phrase):
    seq = []
    for c in phrase:
        if ord(c) not in cmap:
            return None
        if c.isascii() and c.isalpha():
            lo, hi = cmap[ord(c.lower())], cmap[ord(c.upper())]
            seq.append(f'[{lo} {hi}]' if lo != hi else lo)
        else:
            seq.append(cmap[ord(c)])
    return seq

lines = []
for grade in (3, 2, 1):
    lines.append(f'lookup MARK{grade} {{')
    for c in sorted(mark_chars):
        if ord(c) in cmap:
            n = cmap[ord(c)]
            lines.append(f'  sub {n} by {n}.mark{grade};')
    lines.append(f'}} MARK{grade};')

letter_glyphs = ' '.join(cmap[ord(c)] for c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')
lines.append(f'@letters = [{letter_glyphs}];')
lines.append('feature calt {')
sorted_phrases = sorted(phrases, key=lambda p: (-len(p['phrase']), -p['grade']))
skipped = []
for p in sorted_phrases:
    seq = glyph_seq(p['phrase'])
    if seq is None:
        skipped.append(p['phrase'])
        continue
    plain = ' '.join(seq)
    if all(ord(c) < 128 for c in p['phrase']):
        ticked = ' '.join(f"{x}'" for x in seq)
        lines.append(f'  ignore sub @letters {ticked};')
        lines.append(f'  ignore sub {ticked} @letters;')
    marked = ' '.join(f"{s}' lookup MARK{p['grade']}" for s in seq)
    lines.append(f'  sub {marked};')
lines.append('} calt;')

# ---------- 5b. ss01 整段打分（宽度编码） ----------
# 同 Slop Sans 机制、权重来自自家 deai 模型：词组按等级、n-gram 碎片按
# deai.bin 同表权重，命中序列末字 advance 加 dx（upm=1000）。
# 编辑器量 ss01 开/关的文本宽度差 / 字数，映射 0-100 分。字体本身不显示数字。
import re as _re
from collections import Counter as _Counter, defaultdict as _dd
FUNC_CHARS = set("的了是在和与及或而之也都就把被让给对从到为以于")
EN_STOP = {"ation","tions","ingly","ments","ness","ities","ative","ively",
           "ously","eous","ious","tion","sion","ment","able","ible","ful",
           "less","ing","ers","est"}
def _phrase_ngrams(phrase):
    out = []
    if _re.search(r"[\u4e00-\u9fff]", phrase):
        t = "".join(_re.findall(r"[\u4e00-\u9fff]", phrase))
        for n in (2, 3, 4):
            for i in range(len(t) - n + 1):
                g = t[i:i+n]
                if not all(c in FUNC_CHARS for c in g):
                    out.append(g)
    else:
        for w in _re.findall(r"[a-z]+", phrase.lower()):
            if len(w) < 5:
                continue
            for n in (5, 6, 7):
                for i in range(len(w) - n + 1):
                    g = w[i:i+n]
                    if g not in EN_STOP:
                        out.append(g)
    return out
_w, _sup = _dd(float), _Counter()
for _p in phrases:
    for _g in set(_phrase_ngrams(_p['phrase'])):
        _w[_g] += _p['grade']; _sup[_g] += 1
fragments = {_g: round(min(_w[_g], 9) / math.sqrt(_sup[_g]) * 10)
             for _g in _w}
def _pos_rule(text, dx):
    seq = glyph_seq(text)
    if seq is None or dx == 0:
        return None
    return '  pos ' + ' '.join(seq[:-1] + [seq[-1] + f"' <0 0 {dx} 0>"]) + ';'
_sentend = ' '.join(cmap[ord(c)] for c in '。！？；' if ord(c) in cmap)
ss01 = [f'@sentend = [{_sentend}];', 'feature ss01 {']
_n_rules = 0
for _p in sorted_phrases:
    _r = _pos_rule(_p['phrase'], _p['grade'] * 12)
    if _r: ss01.append(_r); _n_rules += 1
for _g, _dx in sorted(fragments.items(), key=lambda kv: -len(kv[0])):
    _r = _pos_rule(_g, _dx)
    if _r: ss01.append(_r); _n_rules += 1
for _x in '一二三四五六七八九十':
    _r = _pos_rule('第' + _x, 6)
    if _r: ss01.append(_r); _n_rules += 1
if ord('—') in cmap:
    ss01.append(f"  pos {cmap[ord('—')]}' <0 0 8 0>;"); _n_rules += 1
for _c in ('首先','其次','最后','此外','同时','另外','然而','因此','总之','综上'):
    _seq = glyph_seq(_c)
    if _seq:
        ss01.append('  pos @sentend ' + ' '.join(
            _seq[:-1] + [_seq[-1] + "' <0 0 10 0>"]) + ';')
        _n_rules += 1
ss01.append('} ss01;')
print('ss01 scorer rules', _n_rules, 'fragments', len(fragments))
lines = (['languagesystem DFLT dflt;', 'languagesystem hani dflt;',
          'languagesystem latn dflt;'] + lines + ss01)
fea = '\n'.join(lines)
open(HERE / 'deai.fea', 'w').write(fea)
print('phrases compiled', len(sorted_phrases) - len(skipped), 'skipped', skipped)

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
addOpenTypeFeaturesFromString(font, fea)

out = HERE / ('DeAI-Mark-qr.ttf' if PHRASEONLY else 'DeAI-Mark-demo.ttf' if DEMO else 'DeAI-Mark.ttf')
font.save(out)
print('saved', out, out.stat().st_size)
