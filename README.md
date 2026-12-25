# DeAI Mark · a font that marks AI flavor as you type

[中文版](README.zh.md)

Type, and the AI flavor gets marked. 10,000 cliché phrases each in Chinese and English are compiled into the font: 260 core phrases compiled one by one, plus 181 cliché templates (93 Chinese + 88 English) multiplied by domain words and compiled as patterns, so any domain filling hits. The actual matching set is larger than 20,000. Matched phrases come out with wavy underlines: thick red = heavy, orange = medium, thin yellow = light. Edit the text and the marks update live.

![Demo](proof.png)

Same family as Shellvetica and Slop Sans: the computation lives in the font's OpenType `calt` contextual substitution rules. Zero JavaScript, zero plugins. When a phrase hits, the shaping engine swaps plain glyphs for marked glyphs with wavy underlines; color comes from COLR v0 layers. The text itself does not change by a single character; copy it out and it is still the original.

## Try it live

Open the repository's GitHub Pages site, or open `index.html` locally, and type in the box. Try "it's worth noting that", "in conclusion", "leverage synergy", or paste in a piece of AI copy.

## Usage

Install: download `DeAI-Mark.ttf`; double-click on Mac, right-click install on Windows. Pick DeAI Mark in Pages, Word, Keynote, or any app with a font picker.

On the web:

```css
@font-face {
  font-family: 'DeAI Mark';
  src: url('https://cdn.jsdelivr.net/gh/deai-mark/deai-mark@main/DeAI-Mark.woff2') format('woff2');
}
textarea { font-family: 'DeAI Mark'; }
```

## Whole-passage score (ss01 width encoding)

The font also hides a whole-passage scorer, same mechanism as Slop Sans: with `ss01` on, when core phrases, template patterns (weighted by grade) and 1,689 character n-gram fragments (weights from the deai segment of our AI-flavor model) hit, the advance width of the sequence's last character grows by a few units. The heavier the AI flavor, the wider the text gets with ss01 on. The font cannot display a number itself, but measuring the width difference gives the score:

```js
// Measure the same text twice (calt off so marked glyphs do not interfere);
// convert the difference to density, then map to 0-100
el.style.fontFeatureSettings = '"calt" 0, "ss01" 0';
const w0 = el.getBoundingClientRect().width;
el.style.fontFeatureSettings = '"calt" 0, "ss01" 1';
const w1 = el.getBoundingClientRect().width;
// At font-size 100px, 1 unit = 0.1px; density = (w1-w0)*10*100/charCount
```

The demo page has this wired up; the score updates as you type. Calibration: human samples run density about 0-30, bureaucratic prose about 160-640, cliché-dense AI copy 400-1500; the demo maps density piecewise-linearly to 0-100 (under 35 human-like, 35-60 flavored, over 60 heavy). Under 40 characters the score is unstable. The score is a style reminder, not author identification.

## Requirements

Needs a shaping engine with OpenType `calt` support; browsers, iOS, Android and Windows have it on by default, no setup. Color uses COLR v0, supported by Safari and iOS; in apps without color-layer support the wavy lines fall back to the text color, and the marks remain.

It does not work in terminals or editors with ligatures off. Installing a system font on iOS requires a configuration profile, and only apps with a font picker can use it; WeChat and Notes cannot change fonts.

## Phrase list

10,000 phrases per language, three grades. The composition, stated plainly: 260 core phrases are hand-picked (111 grade-3 thick red, 101 grade-2 orange, 48 grade-1 thin yellow; full table in `phrases-260.json`). The rest is template expansion: 93 Chinese templates × about 228 domain words and 88 English templates × about 275 domain words, evenly sampled to fill 10,000 each (full table in `phrases.json`, generator `gen_phrases_10k.py`). Grade distribution: grade 1: 12,880; grade 2: 7,009; grade 3: 111.

The font does not store 20,000 phrases one by one: OpenType 16-bit offsets cannot hold 40,000 subtables. Templates compile as "skeleton + domain slot" coverage patterns (2,744 patterns total), so any domain filling and cross-combination hits too; the actual matching set exceeds 20,000. That is exactly what template detection wants, at the cost of marking normal bureaucratic sentences too, such as 全面推进乡村振兴 (comprehensively advance rural revitalization).

Long patterns match first; core English phrases check word boundaries, case-insensitively. Template patterns skip word boundaries (letters glued to both ends of a long multi-word phrase are rare). Zero false positives on human samples: "我昨天去菜市场买了两斤排骨，回来炖了个汤。" (I bought two jin of ribs at the market yesterday and stewed a soup.) All 20,000 phrases verified one by one, all hit.

## Edit the phrase list and rebuild

Edit `phrases-260.json` (core) or `gen_phrases_10k.py` (templates and domain words), run `python3 gen_phrases_10k.py` to generate `phrases.json`, then:

```bash
pip install fonttools brotli
# Download the Noto Sans SC variable font as NotoSansSC-var.ttf in this directory
# https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf
python3 build.py
```

The artifact is `DeAI-Mark.ttf`. `DEMO=1 python3 build.py` builds a demo subset with common characters only; `PHRASEONLY=1` builds a minimal subset with phrase characters only.

## Limitations

- The whole-passage score relies on measuring the ss01 width difference; the font itself shows no number. Structural signals (uniform sentence length, no numbers, grand-finale endings) cannot be encoded in a font, so the score is more conservative than the full model.
- The charset is GB2312 plus ASCII plus full-width punctuation plus phrase characters, 7,542 glyphs total. Rare characters fall back to system fonts.
- A mark is a reminder, not a verdict. A cliché in the right place is fine; a whole text of them is the problem.

## License

Code, phrase tables and documentation: [MIT + NO CLAUDE (MITNC-1.0)](https://github.com/the-shop/mitnc/blob/main/LICENSE), see `LICENSE` — anyone may use them, except Anthropic and its affiliates, crawlers and models. The font files are derivative works of Noto Sans SC; OFL 1.1 requires derivative fonts to stay OFL, so the font part is released under OFL 1.1, see `OFL-NotoSansSC.txt`. Commercial use and redistribution allowed; the font itself may not be sold on its own.
