# DeAI Mark · 去AI味标记字体

[English](README.md)

一边打字，一边标记 AI 味。中英各 10,000 条套话编在字体里：260 条核心词组逐条编，另有 181 个套话模板（93 中文 + 88 英文）乘领域词按模式编，任意领域填充都命中，实际匹配集大于 2 万条。打出来自动带波浪线：红粗 = 重灾，橙 = 中，黄细 = 轻。删改文字，标记实时变。

![效果](proof.png)

原理和 Shellvetica、Slop Sans 同族：计算放在字体的 OpenType `calt` 上下文替换规则里，零 JavaScript，零插件。词组命中时整形引擎把普通字形换成带波浪线的标记字形，颜色走 COLR v0 彩色层。文本本身一个字没变，复制出去还是原文。

## 在线试

打开仓库的 GitHub Pages 页面，或者本地打开 `index.html`，在文本框里打字。试试「值得注意的是」「综上所述」「赋能」，或者粘一段 AI 文案进来。

## 用法

装机：下载 `DeAI-Mark.ttf`，Mac 双击安装，Windows 右键安装。在 Pages、Word、Keynote 等能选字体的应用里选 DeAI Mark。

网页：

```css
@font-face {
  font-family: 'DeAI Mark';
  src: url('https://cdn.jsdelivr.net/gh/deai-mark/deai-mark@main/DeAI-Mark.woff2') format('woff2');
}
textarea { font-family: 'DeAI Mark'; }
```

## 整段打分（ss01 宽度编码）

字体里还藏了一个整段打分器，机制同 Slop Sans：`ss01` 打开后，核心词组与模板模式（按等级）和 1,689 个字 n-gram 碎片（权重同去 AI 味小模型 deai 的碎片表）命中时，序列末字的 advance 宽度会多出几个单位。AI 味越重的文本，开 ss01 后越宽。字体自己显示不出数字，量宽度差就能算分：

```js
// 同一文本量两次宽度（关 calt 防标记字形干扰），差值换算密度再映射 0-100
el.style.fontFeatureSettings = '"calt" 0, "ss01" 0';
const w0 = el.getBoundingClientRect().width;
el.style.fontFeatureSettings = '"calt" 0, "ss01" 1';
const w1 = el.getBoundingClientRect().width;
// font-size 100px 时 1 单位 = 0.1px；density = (w1-w0)*10*100/字数
```

演示页已接好，边打边出分。校准口径：人话样本密度约 0-30，公文腔约 160-640，套话密的 AI 文案 400-1500，演示页用分段线性映射到 0-100（<35 人话，35-60 有味，>60 重灾区）。字数少于 40 分不稳。分数是风格提醒，不是作者鉴定。

## 环境要求

需要支持 OpenType `calt` 的整形引擎，浏览器、iOS、安卓、Windows 默认都开着，不用设置。颜色走 COLR v0，Safari 和 iOS 支持；不支持彩色层的应用里波浪线退化为文字同色，标记还在。

终端、关了连字的编辑器里不生效。iOS 装系统字体要走描述文件，且只有带字体选择器的应用能用，微信和备忘录改不了字体。

## 词表

中英各 10,000 条，分三档。构成要说清：260 条核心词组是手工精选（3 级 111 条红粗、2 级 101 条橙、1 级 48 条黄细，完整表在 `phrases-260.json`）；其余是模板展开，93 个中文模板乘约 228 个领域词、88 个英文模板乘约 275 个领域词，等距采样凑满各 10,000 条（全表在 `phrases.json`，生成脚本 `gen_phrases_10k.py`）。等级分布：1 级 12,880、2 级 7,009、3 级 111。

字体里不逐条存 2 万条：OpenType 16 位偏移装不下 4 万个子表。模板按「骨架 + 领域槽」编成 coverage 模式（共 2,744 个模式），任意领域填充、交叉组合也命中，实际匹配集大于 2 万条。这正是模板检测想要的，代价是公文腔正常句也会被标，如「全面推进乡村振兴」。

长模式优先匹配，核心英文词组带词界判断，大小写不敏感。模板模式不带词界（长多词短语前后粘字母极罕见）。人话样本零误报：「我昨天去菜市场买了两斤排骨，回来炖了个汤。」20,000 条全量逐条验证全部命中。

## 自己改词表重编

改 `phrases-260.json`（核心）或 `gen_phrases_10k.py`（模板与领域词），先跑 `python3 gen_phrases_10k.py` 生成 `phrases.json`，然后：

```bash
pip install fonttools brotli
# 下载底字体 Noto Sans SC 可变字体，存为同目录 NotoSansSC-var.ttf
# https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf
python3 build.py
```

产物 `DeAI-Mark.ttf`。`DEMO=1 python3 build.py` 出只含一级常用字的演示版，`PHRASEONLY=1` 出只含词组字的极小版。

## 局限

- 整段分靠量 ss01 宽度差，字体本身不显示数字；结构信号（句长均匀、无数字、升华收尾）字体编码不了，分比完整模型保守。
- 字集是 GB2312 加 ASCII 加全角标点加词组字，共 7,542 字。生僻字走系统字体回退。
- 标记是提醒不是判决。套话词用对地方没问题，全文都是才有问题。

## 许可

代码、词组表与文档：[MIT + NO CLAUDE（MITNC-1.0）](https://github.com/the-shop/mitnc/blob/main/LICENSE)，见 `LICENSE`，所有人可用，Anthropic 及其关联方、爬虫和模型除外。字体文件是 Noto Sans SC 的衍生作品，OFL 1.1 要求衍生字体保持 OFL，字体部分按 OFL 1.1 发布，见 `OFL-NotoSansSC.txt`，可商用、可再分发，字体本身不能单独售卖。
