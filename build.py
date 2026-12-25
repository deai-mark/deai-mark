#!/usr/bin/env python3
"""DeAI Mark font: 10000 cliche phrases (260 core + template-expanded) into calt.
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
# 模板展开的 19740 条不逐条编码：OpenType 16 位偏移装不下 4 万子表
# （实测 GPOS Lookup147 溢出）。按模板×领域词长度分组编码为 coverage
# 模式：固定字单字集、领域槽每位取该长度领域词该位字符并集。
# 匹配集是 2 万条的超集（同模板任意领域词及交叉组合也命中），
# 这正是模板检测想要的：套话骨架 + 任意领域填充。
_gen_src = open(HERE / 'gen_phrases_10k.py').read()
_gen_ns = {'__file__': str(HERE / 'gen_phrases_10k.py')}
exec(_gen_src.split('ADVICE =')[0], _gen_ns)
ZH_TEMPLATES, ZH_TOPICS = _gen_ns['ZH_TEMPLATES'], _gen_ns['ZH_TOPICS']
EN_TEMPLATES, EN_TOPICS = _gen_ns['EN_TEMPLATES'], _gen_ns['EN_TOPICS']
_template_chars = set()
for _tpl, _g, _c in ZH_TEMPLATES + EN_TEMPLATES:
    _template_chars |= set(_tpl.replace('{T}', ''))
for _t in ZH_TOPICS + EN_TOPICS:
    _template_chars |= set(_t)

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
chars |= _template_chars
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

phrase_chars = sorted(set(''.join(p['phrase'] for p in phrases)) | _template_chars)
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
# fontTools Color positional order is (blue, green, red, alpha) per CPAL BGRA storage;
# use kwargs so intended RGB red/orange/dark-yellow does not swap red and blue.
cpal.palettes = [[Color(blue=32, green=45, red=217, alpha=255), Color(blue=34, green=126, red=230, alpha=255), Color(blue=20, green=160, red=190, alpha=255)]]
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

# ---------- 5. 直接构建 GSUB/GPOS 表（绕 feaLib，2万条规则秒级） ----------
# feaLib 编译 4 万条链式规则要数分钟且 format2 溢出重试；这里手工拼
# format3 coverage 子表：calt 命中换标记字形，ss01 命中末字加宽度。
import re as _re
from collections import Counter as _Counter, defaultdict as _dd
from fontTools.ttLib.tables import otTables as ot

def seq_classes(text):
    seq = []
    for c in text:
        if ord(c) not in cmap:
            return None
        if c.isascii() and c.isalpha():
            lo, hi = cmap[ord(c.lower())], cmap[ord(c.upper())]
            seq.append(sorted({lo, hi}))
        else:
            seq.append([cmap[ord(c)]])
    return seq

_glyph_index = {g: i for i, g in enumerate(font.getGlyphOrder())}
def coverage(glyphs):
    cov = ot.Coverage()
    cov.glyphs = sorted(glyphs, key=lambda g: _glyph_index[g])
    return cov

def lookup(ltype, subtables):
    lk = ot.Lookup(); lk.LookupType = ltype; lk.LookupFlag = 0
    lk.SubTable = subtables; lk.SubTableCount = len(subtables)
    return lk

def chain_subst(seq, records, backtrack=(), lookahead=()):
    st = ot.ChainContextSubst(); st.Format = 3
    st.BacktrackGlyphCount = len(backtrack)
    st.BacktrackCoverage = [coverage(g) for g in backtrack]
    st.InputGlyphCount = len(seq)
    st.InputCoverage = [coverage(g) for g in seq]
    st.LookAheadGlyphCount = len(lookahead)
    st.LookAheadCoverage = [coverage(g) for g in lookahead]
    st.SubstCount = len(records)
    st.SubstLookupRecord = []
    for idx, lk_idx in records:
        r = ot.SubstLookupRecord(); r.SequenceIndex = idx
        r.LookupListIndex = lk_idx; st.SubstLookupRecord.append(r)
    return st

def chain_pos(seq, records, backtrack=(), lookahead=()):
    st = ot.ChainContextPos(); st.Format = 3
    st.BacktrackGlyphCount = len(backtrack)
    st.BacktrackCoverage = [coverage(g) for g in backtrack]
    st.InputGlyphCount = len(seq)
    st.InputCoverage = [coverage(g) for g in seq]
    st.LookAheadGlyphCount = len(lookahead)
    st.LookAheadCoverage = [coverage(g) for g in lookahead]
    st.PosCount = len(records)
    st.PosLookupRecord = []
    for idx, lk_idx in records:
        r = ot.PosLookupRecord(); r.SequenceIndex = idx
        r.LookupListIndex = lk_idx; st.PosLookupRecord.append(r)
    return st

def make_ot_table(cls, lookups, features):
    """features: {tag: [lookup indices]}，脚本 DFLT/hani/latn 全注册。"""
    table = cls(); table.Version = 0x00010000
    feat_records = []
    for tag, idxs in features.items():
        fr = ot.FeatureRecord(); fr.FeatureTag = tag
        fr.Feature = ot.Feature(); fr.Feature.FeatureParams = None
        fr.Feature.LookupListIndex = idxs
        fr.Feature.LookupCount = len(idxs)
        feat_records.append(fr)
    table.FeatureList = ot.FeatureList()
    table.FeatureList.FeatureRecord = feat_records
    table.FeatureList.FeatureCount = len(feat_records)
    script_records = []
    for stag in ('DFLT', 'hani', 'latn'):
        sr = ot.ScriptRecord(); sr.ScriptTag = stag
        sr.Script = ot.Script()
        ls = ot.LangSys(); ls.LookupOrder = None
        ls.ReqFeatureIndex = 0xFFFF
        ls.FeatureIndex = list(range(len(feat_records)))
        ls.FeatureCount = len(feat_records)
        sr.Script.DefaultLangSys = ls
        sr.Script.LangSysRecord = []; sr.Script.LangSysCount = 0
        script_records.append(sr)
    table.ScriptList = ot.ScriptList()
    table.ScriptList.ScriptRecord = script_records
    table.ScriptList.ScriptCount = len(script_records)
    table.LookupList = ot.LookupList()
    table.LookupList.Lookup = lookups
    table.LookupList.LookupCount = len(lookups)
    t = newTable('GSUB' if cls is ot.GSUB else 'GPOS')
    t.table = table
    return t

# calt 走 feaLib 编译：手工 format3 子表 GSUB 1.43MB、30 个 extension
# lookup，iOS Safari 不触发标记（旧版 feaLib 单 lookup 正常）。
# feaLib 共享 coverage，GSUB 约 554KB、calt 单 lookup。
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

def char_class(c):
    if ord(c) not in cmap:
        return None
    if c.isascii() and c.isalpha():
        return frozenset((cmap[ord(c.lower())], cmap[ord(c.upper())]))
    return frozenset((cmap[ord(c)],))

def pattern_seq(template, topics_of_len):
    pre, _, post = template.partition('{T}')
    seq = []
    for c in pre:
        cc = char_class(c)
        if cc is None: return None
        seq.append(cc)
    for i in range(len(topics_of_len[0])):
        glyphs = set()
        for t in topics_of_len:
            cc = char_class(t[i])
            if cc is None: return None
            glyphs |= set(cc)
        seq.append(frozenset(glyphs))
    for c in post:
        cc = char_class(c)
        if cc is None: return None
        seq.append(cc)
    return seq

patterns = []  # (seq of glyph sets, grade, en_boundary)
for p in phrases:
    if p.get('core'):
        seq = [char_class(c) for c in p['phrase']]
        if all(seq):
            patterns.append((seq, p['grade'],
                             all(ord(c) < 128 for c in p['phrase'])))
for templates, topics in ((ZH_TEMPLATES, ZH_TOPICS), (EN_TEMPLATES, EN_TOPICS)):
    by_len = _dd(list)
    for t in topics:
        by_len[len(t)].append(t)
    for tpl, grade, _cat in templates:
        for L, ts in sorted(by_len.items()):
            seq = pattern_seq(tpl, ts)
            if seq:
                # 模板模式不带词界忽略：长多词短语前后粘字母极罕见，
                # 忽略子表会把子表数撑爆 64KB 偏移窗口
                patterns.append((seq, grade, False))
patterns.sort(key=lambda x: (-len(x[0]), -x[1]))
print('patterns', len(patterns))

_fea = []
for grade in (3, 2, 1):
    _fea.append(f'lookup MARK{grade} {{')
    for c in sorted(mark_chars):
        if ord(c) in cmap and cmap[ord(c)] + f'.mark{grade}' in new_glyphs:
            _fea.append(f" sub {cmap[ord(c)]} by {cmap[ord(c)]}.mark{grade};")
    _fea.append(f'}} MARK{grade};')
_fea.append('@LETTERS=[' + ' '.join(
    cmap[ord(c)] for c in
    'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ') + '];')
_class_ids = {}
def _cls(s):
    if len(s) == 1:
        return next(iter(s))
    if s not in _class_ids:
        _class_ids[s] = f'@C{len(_class_ids)}'
    return _class_ids[s]
_rules = []
for seq, grade, en in patterns:
    toks = [_cls(s) for s in seq]
    if en:
        _rules.append(" ignore sub @LETTERS " + " ".join(t + "'" for t in toks) + ";")
        _rules.append(" ignore sub " + " ".join(t + "'" for t in toks) + " @LETTERS;")
    _rules.append(" sub " + " ".join(f"{t}' lookup MARK{grade}" for t in toks) + ";")
_fea += [f"{cid}=[{' '.join(sorted(s))}];" for s, cid in _class_ids.items()]
_fea += ['feature calt {'] + _rules + ['} calt;']
addOpenTypeFeaturesFromString(font, '\n'.join(_fea))
print('calt fea compiled, classes', len(_class_ids), 'rules', len(_rules))

# ---------- 6. ss01 整段打分（宽度编码） ----------
# 词组按等级×12、核心词组 n-gram 碎片按 deai 同表权重、序数/破折号/句首连接词。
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
    if not _p.get('core'):
        continue
    for _g in set(_phrase_ngrams(_p['phrase'])):
        _w[_g] += _p['grade']; _sup[_g] += 1
fragments = {_g: round(min(_w[_g], 9) / math.sqrt(_sup[_g]) * 10) for _g in _w}

score_rules = []  # (seq, dx, backtrack)
for _seq, _grade, _en in patterns:
    score_rules.append((_seq, _grade * 12, ()))
for _g, _dx in sorted(fragments.items(), key=lambda kv: -len(kv[0])):
    _seq = seq_classes(_g)
    if _seq and _dx:
        score_rules.append((_seq, _dx, ()))
for _x in '一二三四五六七八九十':
    _seq = seq_classes('第' + _x)
    if _seq:
        score_rules.append((_seq, 6, ()))
if ord('—') in cmap:
    score_rules.append(([[cmap[ord('—')]]], 8, ()))
_sentend = [[cmap[ord(c)] for c in '。！？；' if ord(c) in cmap]]
for _c in ('首先','其次','最后','此外','同时','另外','然而','因此','总之','综上'):
    _seq = seq_classes(_c)
    if _seq:
        score_rules.append((_seq, 10, _sentend))

# dx 单定位 lookup：覆盖所有可能作末字的字形
dx_values = sorted({dx for _, dx, _ in score_rules})
last_glyphs = sorted({g for seq, _, _ in score_rules for g in seq[-1]})
gpos_lookups = []
dx_lookup_idx = {}
for dx in dx_values:
    st = ot.SinglePos(); st.Format = 2
    st.Coverage = coverage(last_glyphs)
    st.ValueFormat = 0x0004  # XAdvance
    st.ValueCount = len(last_glyphs)
    vals = []
    for _ in last_glyphs:
        v = ot.ValueRecord(); v.XAdvance = dx; vals.append(v)
    st.Value = vals
    dx_lookup_idx[dx] = len(gpos_lookups)
    gpos_lookups.append(lookup(1, [st]))
score_subtables = [chain_pos(seq, [(len(seq) - 1, dx_lookup_idx[dx])],
                             backtrack=bt)
                   for seq, dx, bt in score_rules]
_CH = 100
score_lookup_idx = []
for _i in range(0, len(score_subtables), _CH):
    score_lookup_idx.append(len(gpos_lookups))
    gpos_lookups.append(lookup(8, score_subtables[_i:_i+_CH]))
font['GPOS'] = make_ot_table(ot.GPOS, gpos_lookups, {'ss01': score_lookup_idx})
print('ss01 scorer rules', len(score_rules), 'fragments', len(fragments))

out = HERE / ('DeAI-Mark-qr.ttf' if PHRASEONLY else 'DeAI-Mark-demo.ttf' if DEMO else 'DeAI-Mark.ttf')
font.save(out)
print('saved', out, out.stat().st_size)
