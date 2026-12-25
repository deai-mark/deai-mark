#!/usr/bin/env python3
"""扩词表到中英各 10000 条：260 核心手工词组 + 模板展开生成。
方法同 Slop Sans 的 curated templates expansion：强套话模板 × 领域词填充。
生成条目 grade1（弱信号，靠密度），少数强模板 grade2。核心条目标 core=1，
打分碎片表只从核心生成，避免碎片爆炸。"""
import json
from pathlib import Path
HERE = Path(__file__).parent
core = json.load(open(HERE / 'phrases-260.json'))
for p in core:
    p['core'] = 1
seen = {p['phrase'].lower() for p in core}
out = list(core)

ZH_TOPICS = """数字化 智能化 人工智能 大数据 云计算 物联网 区块链 新能源 绿色低碳 科技 教育 医疗 金融 制造 农业 文旅 城市 乡村 产业 企业 品牌 市场 消费 服务 管理 创新 人才 生态 文化 健康 养老 交通 能源 环保 安全 治理 社区 校园 职场 创业 电商 直播 短视频 游戏 影视 音乐 体育 旅游 餐饮 零售 物流 建筑 汽车 手机 软件 硬件 芯片 机器人 无人机 航天 海洋 生物 医药 食品 服装 家居 美妆 母婴 宠物 健身 阅读 写作 设计 摄影 电影 动漫 电竞 元宇宙 虚拟现实 量子计算 碳中和 乡村振兴 数字经济 平台经济 共享经济 低空经济 银发经济 知识付费 在线教育 远程办公 新质生产力 产教融合 文旅融合 数实融合 供应链 产业链 价值链 创新链 人才链 资金链""".split()
# (模板, grade, cat)
ZH_TEMPLATES = [
 ("在{T}的背景下",2,"正确废话"),("在{T}浪潮下",2,"正确废话"),("在{T}时代",1,"正确废话"),
 ("随着{T}的不断发展",2,"正确废话"),("随着{T}的深入推进",2,"正确废话"),("随着{T}的快速发展",2,"正确废话"),
 ("{T}赋能",2,"抽象黑话"),("赋能{T}",2,"抽象黑话"),("打造{T}生态",1,"抽象黑话"),
 ("构建{T}新格局",2,"模板"),("开创{T}新局面",2,"模板"),("推动{T}高质量发展",1,"模板"),
 ("实现{T}全面升级",1,"模板"),("为{T}注入新动能",2,"模板"),("{T}迎来新机遇",1,"模板"),
 ("把握{T}新机遇",1,"模板"),("抢抓{T}发展机遇",2,"模板"),("深耕{T}领域",1,"抽象黑话"),
 ("聚焦{T}领域",1,"抽象黑话"),("助力{T}发展",1,"模板"),("引领{T}未来",2,"升华收尾"),
 ("{T}的未来已来",2,"升华收尾"),("让{T}更美好",1,"升华收尾"),("共创{T}美好未来",2,"升华收尾"),
 ("谱写{T}新篇章",2,"升华收尾"),("开启{T}新征程",2,"升华收尾"),("迈上{T}新台阶",2,"升华收尾"),
 ("{T}高质量发展",1,"模板"),("{T}创新发展",1,"模板"),("{T}融合发展",1,"模板"),
 ("{T}协同发展",1,"模板"),("{T}可持续发展",1,"模板"),("全面推进{T}",1,"模板"),
 ("深入推进{T}",1,"模板"),("加快推进{T}",1,"模板"),("大力发展{T}",1,"模板"),
 ("积极拥抱{T}",2,"升华收尾"),("{T}浪潮",1,"抽象黑话"),("站在{T}风口",2,"抽象黑话"),
 ("布局{T}赛道",2,"抽象黑话"),("开拓{T}蓝海",2,"抽象黑话"),("释放{T}红利",1,"抽象黑话"),
 ("激发{T}潜能",1,"抽象黑话"),("挖掘{T}潜力",1,"抽象黑话"),("重塑{T}价值",1,"抽象黑话"),
 ("升级{T}体验",1,"抽象黑话"),("优化{T}体验",1,"抽象黑话"),("{T}解决方案",1,"抽象黑话"),
 ("一站式{T}解决方案",2,"抽象黑话"),("全方位{T}服务",1,"抽象黑话"),("全链条{T}",1,"抽象黑话"),
 ("全场景{T}",1,"抽象黑话"),("打造{T}闭环",2,"抽象黑话"),("构建{T}矩阵",2,"抽象黑话"),
 ("完善{T}体系",1,"模板"),("创新{T}机制",1,"模板"),("探索{T}新模式",1,"模板"),
 ("培育{T}新业态",1,"模板"),("培育{T}新动能",1,"模板"),("打造{T}增长极",2,"抽象黑话"),
 ("抢占{T}制高点",2,"抽象黑话"),("提升{T}竞争力",1,"模板"),("扩大{T}影响力",1,"模板"),
]
EN_TOPICS = """technology innovation business marketing healthcare education finance retail manufacturing agriculture energy transportation entertainment media gaming fashion travel fitness beauty logistics cybersecurity data cloud computing artificial intelligence machine learning blockchain e-commerce social media content creation customer service productivity collaboration communication design development engineering research sustainability wellness mindfulness leadership entrepreneurship startups remote work digital transformation automation robotics biotechnology insurance banking investing cryptocurrency web design mobile apps video production photography music sports hospitality construction legal services human resources supply chain project management data analysis user experience brand building storytelling personal growth self-improvement time management financial planning career development online learning virtual reality augmented reality renewable energy climate change urban planning smart cities electric vehicles drones mental health nutrition parenting pet care home improvement gardening cooking interior design quantum computing gene editing space exploration nanotechnology 3d printing internet of things""".split('|')
EN_TOPICS = [t.strip() for t in """technology|innovation|business|marketing|healthcare|education|finance|retail|manufacturing|agriculture|energy|transportation|entertainment|media|gaming|fashion|travel|fitness|beauty|logistics|cybersecurity|data|cloud computing|artificial intelligence|machine learning|blockchain|e-commerce|social media|content creation|customer service|productivity|collaboration|communication|design|development|engineering|research|sustainability|wellness|mindfulness|leadership|entrepreneurship|startups|remote work|digital transformation|automation|robotics|biotechnology|insurance|banking|investing|cryptocurrency|web design|mobile apps|video production|photography|music|sports|hospitality|construction|legal services|human resources|supply chain|project management|data analysis|user experience|brand building|storytelling|personal growth|self-improvement|time management|financial planning|career development|online learning|virtual reality|augmented reality|renewable energy|climate change|urban planning|smart cities|electric vehicles|drones|mental health|nutrition|parenting|pet care|home improvement|gardening|cooking|interior design|quantum computing|gene editing|space exploration|nanotechnology|3d printing|internet of things|real estate|automotive|pharmaceuticals|quality control|brand strategy|digital marketing|content marketing|email marketing|seo|data science|software development|app development|game development|film production|fashion design|graphic design|product design""".split('|')]
EN_TEMPLATES = [
 ("unlock the power of {T}",2,"抽象黑话"),("harness the power of {T}",2,"抽象黑话"),
 ("in the realm of {T}",2,"连接套话"),("in the world of {T}",1,"连接套话"),
 ("the future of {T}",1,"正确废话"),("revolutionize {T}",2,"抽象黑话"),
 ("transform {T}",1,"抽象黑话"),("the landscape of {T}",2,"抽象黑话"),
 ("navigating {T}",1,"抽象黑话"),("explore the world of {T}",1,"模板"),
 ("the power of {T}",1,"抽象黑话"),("the importance of {T}",1,"正确废话"),
 ("the benefits of {T}",1,"正确废话"),("the rise of {T}",1,"正确废话"),
 ("the evolution of {T}",1,"正确废话"),("the impact of {T}",1,"正确废话"),
 ("the role of {T}",1,"正确废话"),("a new era of {T}",2,"升华收尾"),
 ("the next generation of {T}",1,"抽象黑话"),("cutting-edge {T}",2,"抽象黑话"),
 ("state-of-the-art {T}",2,"抽象黑话"),("innovative {T} solutions",2,"抽象黑话"),
 ("comprehensive {T} solutions",1,"抽象黑话"),("seamless {T} experience",2,"抽象黑话"),
 ("elevate your {T}",2,"抽象黑话"),("enhance your {T}",1,"抽象黑话"),
 ("optimize your {T}",1,"抽象黑话"),("streamline your {T}",2,"抽象黑话"),
 ("maximize your {T}",1,"抽象黑话"),("unlock your {T} potential",2,"升华收尾"),
 ("take your {T} to the next level",2,"升华收尾"),("{T} made easy",1,"模板"),
 ("{T} made simple",1,"模板"),("the ultimate guide to {T}",2,"宣布句"),
 ("everything you need to know about {T}",2,"宣布句"),("a deep dive into {T}",2,"抽象黑话"),
 ("an in-depth look at {T}",1,"模板"),("the key to {T}",1,"正确废话"),
 ("mastering {T}",1,"模板"),("the art of {T}",1,"造比喻"),
 ("the science of {T}",1,"造比喻"),("trends in {T}",1,"正确废话"),
 ("embrace {T}",1,"升华收尾"),("leverage {T}",2,"抽象黑话"),
 ("utilizing {T}",1,"抽象黑话"),("implementing {T}",1,"抽象黑话"),
 ("adopting {T}",1,"抽象黑话"),("integrating {T}",1,"抽象黑话"),
 ("shaping the future of {T}",2,"升华收尾"),("paving the way for {T}",2,"抽象黑话"),
 ("at the forefront of {T}",2,"抽象黑话"),("game-changing {T}",2,"抽象黑话"),
 ("transformative {T}",2,"抽象黑话"),("groundbreaking {T}",1,"抽象黑话"),
 ("revolutionary {T}",1,"抽象黑话"),("next-level {T}",2,"抽象黑话"),
 ("world-class {T}",1,"抽象黑话"),("industry-leading {T}",1,"抽象黑话"),
]

ZH_TOPICS += """半导体 新材料 高端装备 工业互联网 智能制造 智慧城市 智慧农业 智慧医疗 智慧教育 智慧交通 智慧能源 智慧社区 智慧园区 数字政府 数字乡村 数字贸易 数字金融 数字文化 数字健康 数字出行 数字消费 数字办公 数字营销 数字广告 数字出版 数字娱乐 数字体育 数字旅游 数字餐饮 数字零售 数字物流 数字建筑 数字家居 数字家电 数字汽车 数字手机 数字电视 数字广播 数字电影 数字音乐 数字游戏 数字动漫 数字电竞 数字阅读 数字写作 数字设计 数字摄影 数字绘画 数字书法 数字舞蹈 数字戏剧 数字曲艺 数字杂技 数字魔术 数字马戏 数字动物园 数字植物园 数字博物馆 数字图书馆 数字档案馆 数字美术馆 数字科技馆 数字天文馆 数字海洋馆 数字水族馆""".split()
ZH_TEMPLATES += [
 ("{T}新发展格局",1,"模板"),("构建{T}发展新格局",1,"模板"),("推动{T}高质量发展新局面",1,"模板"),
 ("{T}现代化建设",1,"模板"),("推进{T}现代化",1,"模板"),("加快{T}现代化进程",1,"模板"),
 ("{T}转型升级",1,"抽象黑话"),("推动{T}转型升级",1,"模板"),("加快{T}转型升级",1,"模板"),
 ("{T}提质增效",1,"抽象黑话"),("实现{T}提质增效",1,"模板"),("{T}降本增效",1,"抽象黑话"),
 ("{T}精细化管理",1,"抽象黑话"),("{T}数字化转型",2,"抽象黑话"),("推进{T}数字化转型",2,"模板"),
 ("加快{T}数字化转型",2,"模板"),("{T}智能化升级",2,"抽象黑话"),("推动{T}智能化升级",2,"模板"),
 ("{T}绿色低碳发展",1,"模板"),("推动{T}绿色发展",1,"模板"),("{T}可持续发展战略",1,"模板"),
 ("深入实施{T}战略",1,"模板"),("全面实施{T}战略",1,"模板"),("大力实施{T}战略",1,"模板"),
 ("{T}创新驱动发展",1,"模板"),("坚持{T}创新驱动",1,"模板"),("强化{T}科技创新",1,"模板"),
 ("提升{T}创新能力",1,"模板"),("增强{T}创新活力",1,"模板"),("激发{T}创新活力",1,"模板"),
]
EN_TOPICS += [t.strip() for t in """digital marketing|content strategy|brand management|customer experience|customer engagement|customer retention|lead generation|sales enablement|business development|market research|competitive analysis|product management|product development|software engineering|web development|mobile development|cloud infrastructure|data engineering|data visualization|business intelligence|artificial intelligence ethics|machine learning operations|natural language processing|computer vision|speech recognition|recommendation systems|search engine optimization|social media marketing|influencer marketing|affiliate marketing|video marketing|podcast production|live streaming|online education|e-learning|corporate training|employee engagement|talent acquisition|performance management|organizational culture|change management|risk management|financial management|investment management|wealth management|asset management|property management|facility management|inventory management|warehouse management|fleet management|energy management|waste management|water management|forest management|wildlife conservation|ocean conservation|climate adaptation|disaster preparedness|public health|healthcare management|patient care|elderly care|child care|pet nutrition|plant care|home organization|personal finance|retirement planning|tax planning|estate planning|insurance planning|travel planning|event planning|wedding planning|party planning|meal planning|fitness training|strength training|yoga practice|meditation practice|mindfulness practice""".split('|')]
EN_TEMPLATES += [
 ("the complete guide to {T}",2,"宣布句"),("a comprehensive guide to {T}",2,"宣布句"),
 ("an introduction to {T}",1,"模板"),("getting started with {T}",1,"模板"),
 ("best practices for {T}",2,"模板"),("tips and tricks for {T}",1,"模板"),
 ("how to succeed in {T}",1,"模板"),("the secrets of {T}",1,"造比喻"),
 ("unlocking the secrets of {T}",2,"造比喻"),("demystifying {T}",1,"模板"),
 ("rethinking {T}",1,"翻案腔"),("reimagining {T}",2,"抽象黑话"),
 ("reinventing {T}",1,"抽象黑话"),("the {T} revolution",1,"抽象黑话"),
 ("{T} in the digital age",2,"正确废话"),("{T} in the modern world",1,"正确废话"),
 ("{T} for the future",1,"升华收尾"),("building a better {T}",1,"升华收尾"),
 ("creating a sustainable {T}",1,"模板"),("driving innovation in {T}",2,"抽象黑话"),
 ("fostering innovation in {T}",1,"抽象黑话"),("promoting {T} excellence",1,"模板"),
 ("achieving {T} excellence",1,"模板"),("delivering {T} excellence",1,"抽象黑话"),
 ("empowering {T}",2,"抽象黑话"),("enabling {T}",1,"抽象黑话"),
 ("accelerating {T}",1,"抽象黑话"),("advancing {T}",1,"抽象黑话"),
 ("enhancing {T}",1,"抽象黑话"),("improving {T}",1,"模板"),
]

ADVICE = {"连接套话":"删掉，直接说下一句","抽象黑话":"换成具体说法","模板":"换个说法，别套模板",
          "正确废话":"删掉，没有信息量","升华收尾":"停在事实上","宣布句":"直接说内容",
          "造比喻":"直说，别造比喻","无源引用":"给出处或删掉","翻案腔":"直说结论"}
def add(phrase, grade, cat, cap):
    key = phrase.lower()
    if key in seen or len(out) >= cap:
        return False
    seen.add(key)
    out.append({"phrase": phrase, "grade": grade, "cat": cat,
                "advice": ADVICE.get(cat, "删或换具体说法")})
    return True

ZH_TARGET = 10000
zh_core = sum(1 for p in out if any('\u4e00' <= c <= '\u9fff' for c in p['phrase']))
zh_combos = [(tpl.format(T=t), grade, cat)
             for tpl, grade, cat in ZH_TEMPLATES for t in ZH_TOPICS]
need = ZH_TARGET - zh_core
step = len(zh_combos) / need
for i in range(need):
    phrase, grade, cat = zh_combos[int(i * step)]
    add(phrase, grade, cat, 20000)
# 偶有重复被跳过时补齐
for phrase, grade, cat in zh_combos:
    if sum(1 for p in out if any('\u4e00' <= c <= '\u9fff' for c in p['phrase'])) >= ZH_TARGET:
        break
    add(phrase, grade, cat, 20000)
zh_n = sum(1 for p in out if any('\u4e00' <= c <= '\u9fff' for c in p['phrase']))
print('zh after templates', zh_n, 'topics', len(ZH_TOPICS), 'templates', len(ZH_TEMPLATES))
en_combos = [(tpl.format(T=t), grade, cat)
             for tpl, grade, cat in EN_TEMPLATES for t in EN_TOPICS]
need = 20000 - len(out)
step = len(en_combos) / need
for i in range(need):
    phrase, grade, cat = en_combos[int(i * step)]
    add(phrase, grade, cat, 20000)
for phrase, grade, cat in en_combos:
    if len(out) >= 20000:
        break
    add(phrase, grade, cat, 20000)
print('total', len(out), 'en topics', len(EN_TOPICS), 'en templates', len(EN_TEMPLATES))
zh_n = sum(1 for p in out if any('\u4e00' <= c <= '\u9fff' for c in p['phrase']))
print('zh', zh_n, 'en', len(out) - zh_n)
from collections import Counter
print(Counter(p['grade'] for p in out))
json.dump(out, open(HERE / 'phrases.json', 'w'), ensure_ascii=False, indent=1)
print('written phrases.json')
