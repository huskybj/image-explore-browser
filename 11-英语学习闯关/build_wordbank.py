# -*- coding: utf-8 -*-
"""生成游戏最终词库：权威3500(已修复) + 2025课标新增词 + 高考障碍词，交叉比对去重"""
import json, re, os

BASE = r"F:\workbuddy\2026-11-01-09-22-25\EnglishGameAndroid\.sheet-materials\20261215_073900"
OUT  = r"F:\workbuddy\2026-11-01-09-22-25\EnglishGameAndroid\app\src\main\assets"
os.makedirs(OUT, exist_ok=True)

base = json.load(open(os.path.join(BASE,"wordlist_fixed.json"),encoding="utf-8"))

def core(w):
    s=re.split(r'[\(（“=＝/]', w)[0].strip()
    return re.sub(r'[^a-zA-Z]','',s).lower()

# 权威表：取核心词为键，释义最全者保留
bank={}
for d in base:
    c=core(d["word"])
    if not c: continue
    if c not in bank or len(d["mean"])>len(bank[c]["mean"]):
        bank[c]={"w":c,"ph":d["ph"],"mean":d["mean"],"cat":0}
print("权威大纲词(去重后)",len(bank))

# 2025课标新增词 + 高考真题高频补充词（400）
NEW = """
anniversary|/ˌænɪˈvɜːsəri/|n.周年纪念
bacteria|/bækˈtɪəriə/|n.细菌
brand|/brænd/|n.品牌；牌子
burst|/bɜːst/|v.爆发；爆破
capture|/ˈkæptʃə(r)/|v.捕获；俘虏
charm|/tʃɑːm/|n.魅力；v.迷住
childhood|/ˈtʃaɪldhʊd/|n.童年
collaborate|/kəˈlæbəreɪt/|v.合作；协作
command|/kəˈmɑːnd/|v./n.命令；控制
compass|/ˈkʌmpəs/|n.指南针；罗盘
confident|/ˈkɒnfɪdənt/|a.自信的
curve|/kɜːv/|n.曲线；v.弯曲
dam|/dæm/|n.水坝；堤
dawn|/dɔːn/|n.黎明；v.破晓
delight|/dɪˈlaɪt/|n.高兴；v.使高兴
drone|/drəʊn/|n.无人机
drown|/draʊn/|v.淹死；淹没
economy|/ɪˈkɒnəmi/|n.经济；节约
elevator|/ˈelɪveɪtə(r)/|n.电梯
fable|/ˈfeɪbl/|n.寓言
fertile|/ˈfɜːtaɪl/|a.肥沃的；多产的
float|/fləʊt/|v.漂浮；n.浮子
fortune|/ˈfɔːtʃuːn/|n.财富；运气
furthermore|/ˌfɜːðəˈmɔː(r)/|ad.此外
gesture|/ˈdʒestʃə(r)/|n.手势；姿态
giant|/ˈdʒaɪənt/|a.巨大的；n.巨人
headline|/ˈhedlaɪn/|n.标题；头条
helicopter|/ˈhelɪkɒptə(r)/|n.直升机
heritage|/ˈherɪtɪdʒ/|n.遗产；传统
highway|/ˈhaɪweɪ/|n.公路；大道
horror|/ˈhɒrə(r)/|n.恐怖；厌恶
humorous|/ˈhjuːmərəs/|a.幽默的
ingredient|/ɪnˈɡriːdiənt/|n.配料；成分
ink|/ɪŋk/|n.墨水
invest|/ɪnˈvest/|v.投资
irrigation|/ˌɪrɪˈɡeɪʃn/|n.灌溉
keen|/kiːn/|a.热切的；渴望的
lean|/liːn/|v.倾斜；依靠
lifestyle|/ˈlaɪfstaɪl/|n.生活方式
lip|/lɪp/|n.嘴唇
livestock|/ˈlaɪvstɒk/|n.家畜；牲畜
modernization|/ˌmɒdənaɪˈzeɪʃn/|n.现代化
modest|/ˈmɒdɪst/|a.谦虚的；适度的
monument|/ˈmɒnjumənt/|n.纪念碑
mystery|/ˈmɪstri/|n.谜；神秘
numerous|/ˈnjuːmərəs/|a.众多的
obey|/əˈbeɪ/|v.服从；遵守
offend|/əˈfend/|v.冒犯；得罪
pagoda|/pəˈɡəʊdə/|n.宝塔
pants|/pænts/|n.裤子
patriotism|/ˈpætriətɪzəm/|n.爱国主义
portrait|/ˈpɔːtrət/|n.肖像；画像
poverty|/ˈpɒvəti/|n.贫穷
pyramid|/ˈpɪrəmɪd/|n.金字塔
relieve|/rɪˈliːv/|v.减轻；缓解
religion|/rɪˈlɪdʒən/|n.宗教
revolution|/ˌrevəˈluːʃn/|n.革命；变革
rhythm|/ˈrɪðəm/|n.节奏；韵律
sauce|/sɔːs/|n.酱汁；调味汁
scale|/skeɪl/|n.规模；刻度；v.攀登
scan|/skæn/|v.扫描；浏览
sigh|/saɪ/|v./n.叹息
slave|/sleɪv/|n.奴隶
spacecraft|/ˈspeɪskrɑːft/|n.宇宙飞船
spicy|/ˈspaɪsi/|a.辣的；辛辣的
split|/splɪt/|v.分裂；分开
steady|/ˈstedi/|a.稳定的；稳固的
tomb|/tuːm/|n.坟墓
transfer|/trænsˈfɜː(r)/|v.转移；转让
tunnel|/ˈtʌnl/|n.隧道
union|/ˈjuːniən/|n.联盟；工会
web|/web/|n.网；网络
wetland|/ˈwetlænd/|n.湿地
alert|/əˈlɜːt/|a.警觉的；v.警告
Antarctica|/ænˈtɑːktɪkə/|n.南极洲
Arctic|/ˈɑːktɪk/|a.北极的
bias|/ˈbaɪəs/|n.偏见；偏向
casual|/ˈkæʒuəl/|a.随意的；偶然的
cautious|/ˈkɔːʃəs/|a.谨慎的
ceremony|/ˈserəməni/|n.仪式；典礼
conscious|/ˈkɒnʃəs/|a.意识到的；有意识的
controversial|/ˌkɒntrəˈvɜːʃl/|a.有争议的
convey|/kənˈveɪ/|v.传达；运送
craft|/krɑːft/|n.工艺；手艺
currency|/ˈkʌrənsi/|n.货币
dedicate|/ˈdedɪkeɪt/|v.奉献；致力于
eliminate|/ɪˈlɪmɪneɪt/|v.消除；淘汰
empathy|/ˈempəθi/|n.同理心；共鸣
endangered|/ɪnˈdeɪndʒəd/|a.濒危的
ethical|/ˈeθɪkl/|a.道德的；伦理的
ethnic|/ˈeθnɪk/|a.民族的；种族的
evolve|/ɪˈvɒlv/|v.进化；演变
exceed|/ɪkˈsiːd/|v.超过；超出
exhaust|/ɪɡˈzɔːst/|v.耗尽；使精疲力竭
faint|/feɪnt/|a.微弱的；昏眩的
fascinating|/ˈfæsɪneɪtɪŋ/|a.迷人的
flame|/fleɪm/|n.火焰
frame|/freɪm/|n.框架；画面
fulfil|/fʊlˈfɪl/|v.履行；实现
gene|/dʒiːn/|n.基因
glance|/ɡlɑːns/|v./n.瞥一眼
graceful|/ˈɡreɪsfl/|a.优雅的
gratitude|/ˈɡrætɪtjuːd/|n.感激
humanity|/hjuːˈmænəti/|n.人类；人性
hybrid|/ˈhaɪbrɪd/|n.杂交；混合物
intellectual|/ˌɪntəˈlektʃuəl/|a.智力的；n.知识分子
leap|/liːp/|v./n.跳跃
legend|/ˈledʒənd/|n.传说；传奇
loyal|/ˈlɔɪəl/|a.忠诚的
magnificent|/mæɡˈnɪfɪsnt/|a.壮丽的；宏伟的
marine|/məˈriːn/|a.海洋的
meanwhile|/ˈmiːnwaɪl/|ad.与此同时
metaphor|/ˈmetəfɔː(r)/|n.隐喻
migration|/maɪˈɡreɪʃn/|n.迁移；迁徙
miracle|/ˈmɪrəkl/|n.奇迹
modify|/ˈmɒdɪfaɪ/|v.修改；调整
mutual|/ˈmjuːtʃuəl/|a.相互的；共同的
myth|/mɪθ/|n.神话；谬见
neutral|/ˈnjuːtrəl/|a.中立的
obstacle|/ˈɒbstəkl/|n.障碍
orchestra|/ˈɔːkɪstrə/|n.管弦乐队
perspective|/pəˈspektɪv/|n.视角；观点
principal|/ˈprɪnsəpl/|a.主要的；n.校长
proportion|/prəˈpɔːʃn/|n.比例
prosperity|/prɒˈsperəti/|n.繁荣
puzzle|/ˈpʌzl/|n.谜；v.使困惑
reinforce|/ˌriːɪnˈfɔːs/|v.加强；增强
rejuvenate|/rɪˈdʒuːvəneɪt/|v.使恢复活力
rival|/ˈraɪvl/|n.对手；竞争者
rough|/rʌf/|a.粗糙的；粗略的
sacrifice|/ˈsækrɪfaɪs/|v./n.牺牲
selfish|/ˈselfɪʃ/|a.自私的
semester|/sɪˈmestə(r)/|n.学期
shell|/ʃel/|n.壳；贝壳
souvenir|/ˌsuːvəˈnɪə(r)/|n.纪念品
status|/ˈsteɪtəs/|n.地位；状态
supplement|/ˈsʌplɪmənt/|n.补充；增刊
symptom|/ˈsɪmptəm/|n.症状
transition|/trænˈzɪʃn/|n.过渡；转变
tropical|/ˈtrɒpɪkl/|a.热带的
valid|/ˈvælɪd/|a.有效的；合理的
voyage|/ˈvɔɪɪdʒ/|n.航行；旅行
yield|/jiːld/|v.产生；屈服
# 高考真题高频补充
acknowledge|/əkˈnɒlɪdʒ/|v.承认；致谢
anticipation|/ænˌtɪsɪˈpeɪʃn/|n.期待；预期
assume|/əˈsjuːm/|v.假定；认为
barrier|/ˈbæriə/|n.障碍；隔阂
budget|/ˈbʌdʒɪt/|n.预算
coincidence|/kəʊˈɪnsɪdəns/|n.巧合
concept|/ˈkɒnsept/|n.概念
conservation|/ˌkɒnsəˈveɪʃn/|n.保护；保存
consume|/kənˈsjuːm/|v.消耗；消费
cooperative|/kəʊˈɒpərətɪv/|a.合作的
critical|/ˈkrɪtɪkl/|a.批判的；关键的
decline|/dɪˈklaɪn/|v./n.下降； decline
deliberate|/dɪˈlɪbərət/|a.故意的；深思熟虑的
demonstrate|/ˈdemənstreɪt/|v.证明；演示
derive|/dɪˈraɪv/|v.源于；获得
determine|/dɪˈtɜːmɪn/|v.决定；确定
diverse|/daɪˈvɜːs/|a.多样的
domestic|/dəˈmestɪk/|a.国内的；家庭的
doubtful|/ˈdaʊtfl/|a.怀疑的
enhance|/ɪnˈhɑːns/|v.提高；增强
enthusiastic|/ɪnˌθjuːziˈæstɪk/|a.热情的
equipment|/ɪˈkwɪpmənt/|n.设备
establish|/ɪˈstæblɪʃ/|v.建立
evaluate|/ɪˈvæljueɪt/|v.评估
exhibition|/ˌeksɪˈbɪʃn/|n.展览
explore|/ɪkˈsplɔː(r)/|v.探索
favorable|/ˈfeɪvərəbl/|a.有利的；赞成的
feedback|/ˈfiːdbæk/|n.反馈
flexible|/ˈfleksəbl/|a.灵活的
generate|/ˈdʒenəreɪt/|v.产生
genuine|/ˈdʒenjuɪn/|a.真正的；真诚的
guarantee|/ˌɡærənˈtiː/|v./n.保证
guardian|/ˈɡɑːdiən/|n.守卫；监护人
identify|/aɪˈdentɪfaɪ/|v.识别；确认
illustrate|/ˈɪləstreɪt/|v.说明；阐明
impact|/ˈɪmpækt/|n.影响；冲击
implement|/ˈɪmplɪment/|v.实施
imply|/ɪmˈplaɪ/|v.暗示
impose|/ɪmˈpəʊz/|v.强加；征收
incentive|/ɪnˈsentɪv/|n.激励；动机
indicate|/ˈɪndɪkeɪt/|v.表明；指出
indifferent|/ɪnˈdɪfrənt/|a.漠不关心的
individual|/ˌɪndɪˈvɪdʒuəl/|n.个人；a.个别的
innovation|/ˌɪnəˈveɪʃn/|n.创新
insight|/ˈɪnsaɪt/|n.洞察力；见解
integrate|/ˈɪntɪɡreɪt/|v.整合
interpret|/ɪnˈtɜːprɪt/|v.解释；口译
investigate|/ɪnˈvestɪɡeɪt/|v.调查
involve|/ɪnˈvɒlv/|v.涉及；使参与
issue|/ˈɪʃuː/|n.问题；v.发行
maintain|/meɪnˈteɪn/|v.维持；主张
matter|/ˈmætə/|v.要紧；n.事情
mechanism|/ˈmekənɪzəm/|n.机制
monitor|/ˈmɒnɪtə/|v.监控；n.显示器
motivation|/ˌməʊtɪˈveɪʃn/|n.动机；积极性
negative|/ˈneɡətɪv/|a.消极的；否定的
nevertheless|/ˌnevəðəˈles/|ad.然而
objective|/əbˈdʒektɪv/|a.客观的；n.目标
observe|/əbˈzɜːv/|v.观察；遵守；庆祝
occupy|/ˈɒkjupaɪ/|v.占据；占用
optimistic|/ˌɒptɪˈmɪstɪk/|a.乐观的
participate|/pɑːˈtɪsɪpeɪt/|v.参与
perceive|/pəˈsiːv/|v.感知；察觉
persist|/pəˈsɪst/|v.坚持
phenomenon|/fəˈnɒmɪnən/|n.现象
policy|/ˈpɒləsi/|n.政策
positive|/ˈpɒzətɪv/|a.积极的；肯定的
potential|/pəˈtenʃl/|a.潜在的；n.潜力
precise|/prɪˈsaɪs/|a.精确的
predict|/prɪˈdɪkt/|v.预测
prejudice|/ˈpredʒudɪs/|n.偏见
preserve|/prɪˈzɜːv/|v.保护；保存
principle|/ˈprɪnsəpl/|n.原则
priority|/praɪˈɒrəti/|n.优先；优先权
procedure|/prəˈsiːdʒə(r)/|n.程序；步骤
promote|/prəˈməʊt/|v.促进；晋升
propose|/prəˈpəʊz/|v.提议；求婚
pursue|/pəˈsjuː/|v.追求；从事
react|/riˈækt/|v.反应
reasonable|/ˈriːznəbl/|a.合理的
recognize|/ˈrekəɡnaɪz/|v.认出；承认
recommend|/ˌrekəˈmend/|v.推荐；建议
reflect|/rɪˈflekt/|v.反映；反射
reform|/rɪˈfɔːm/|n./v.改革
regulate|/ˈreɡjuleɪt/|v.调节；管理
relevant|/ˈreləvənt/|a.相关的
reliable|/rɪˈlaɪəbl/|a.可靠的
relieve|/rɪˈliːv/|v.减轻
represent|/ˌreprɪˈzent/|v.代表
reputation|/ˌrepjuˈteɪʃn/|n.名声；声誉
resource|/rɪˈsɔːs/|n.资源
respond|/rɪˈspɒnd/|v.回应
restriction|/rɪˈstrɪkʃn/|n.限制
retain|/rɪˈteɪn/|v.保留
reveal|/rɪˈviːl/|v.揭示；透露
reverse|/rɪˈvɜːs/|v.颠倒；n.相反
rural|/ˈrʊrəl/|a.农村的
satisfy|/ˈsætɪsfaɪ/|v.满足
scenario|/səˈnɑːriəʊ/|n.情景；方案
secure|/sɪˈkjʊə(r)/|a.安全的；v.获得
seek|/siːk/|v.寻求
sensitive|/ˈsensətɪv/|a.敏感的
significant|/sɪɡˈnɪfɪkənt/|a.重要的；显著的
similar|/ˈsɪmɪlə(r)/|a.相似的
simulate|/ˈsɪmjuleɪt/|v.模拟
skeptical|/ˈskeptɪkl/|a.怀疑的
sophisticated|/səˈfɪstɪkeɪtɪd/|a.复杂的；老练的
specific|/spəˈsɪfɪk/|a.具体的；特定的
stable|/ˈsteɪbl/|a.稳定的
strategy|/ˈstrætədʒi/|n.策略
strengthen|/ˈstreŋθn/|v.加强
substantial|/səbˈstænʃl/|a.大量的；实质的
substitute|/ˈsʌbstɪtjuːt/|n.替代品；v.代替
sufficient|/səˈfɪʃnt/|a.足够的
sustainable|/səˈsteɪnəbl/|a.可持续的
tackle|/ˈtækl/|v.处理；应对
tendency|/ˈtendənsi/|n.趋势；倾向
thorough|/ˈθʌrə/|a.彻底的
threaten|/ˈθretn/|v.威胁
tolerance|/ˈtɒlərəns/|n.容忍；耐受
transform|/trænsˈfɔːm/|v.转变
tremendous|/trəˈmendəs/|a.巨大的
trigger|/ˈtrɪɡə(r)/|v.引发；n.扳机
typical|/ˈtɪpɪkl/|a.典型的
ultimate|/ˈʌltɪmət/|a.最终的
undertake|/ˌʌndəˈteɪk/|v.承担；着手
unique|/juˈniːk/|a.独特的
urban|/ˈɜːbən/|a.城市的
urgent|/ˈɜːdʒənt/|a.紧急的
variety|/vəˈraɪəti/|n.多样；种类
vary|/ˈveəri/|v.变化
vast|/vɑːst/|a.巨大的；广阔的
vehicle|/ˈviːəkl/|n.车辆
venture|/ˈventʃə(r)/|n.冒险；v.冒险尝试
version|/ˈvɜːʃn/|n.版本
victim|/ˈvɪktɪm/|n.受害者
vigorous|/ˈvɪɡərəs/|a.有力的；精力充沛的
virtual|/ˈvɜːtʃuəl/|a.虚拟的；实际的
vital|/ˈvaɪtl/|a.至关重要的
vulnerable|/ˈvʌlnərəbl/|a.脆弱的；易受伤的
widespread|/ˈwaɪdspred/|a.广泛的
willing|/ˈwɪlɪŋ/|a.愿意的
withdraw|/wɪðˈdrɔː/|v.撤退；撤回
witness|/ˈwɪtnəs/|v.目击；n.证人
worthwhile|/ˌwɜːθˈwaɪl/|a.值得的
"""

# 高考障碍词：熟词生义/派生词/易混词/生僻抽象词（精选高频）
OBSTACLE = """
address|/əˈdres/|v.解决；演讲；n.地址
book|/bʊk/|v.预订；n.书
course|/kɔːs/|n.一道菜；课程；航向
charge|/tʃɑːdʒ/|v.收费；指控；充电；n.费用
deliver|/dɪˈlɪvə(r)/|v.发表；接生；递送
fine|/faɪn/|v.罚款；a.好的
firm|/fɜːm/|a.坚定的；n.公司
handle|/ˈhændl/|v.处理；n.把手
observe|/əbˈzɜːv/|v.遵守；庆祝；观察
run|/rʌn/|v.经营；运转；跑
shape|/ʃeɪp/|v.塑造；n.形状
tap|/tæp/|v.开发；利用；n.水龙头
appeal|/əˈpiːl/|v.呼吁；上诉；吸引
interpret|/ɪnˈtɜːprɪt/|v.诠释；口译
preserve|/prɪˈzɜːv/|v.保护；保存
relate|/rɪˈleɪt/|v.与…相关；讲述
owe|/əʊ/|v.归功于；欠
weather|/ˈweðə(r)/|v.经受住；n.天气
land|/lænd/|v.谋得；着陆；n.土地
shoulder|/ˈʃəʊldə(r)/|v.承担；n.肩膀
house|/haʊs/|v.容纳；n.房子
board|/bɔːd/|v.登上；n.木板；膳食
conduct|/kənˈdʌkt/|v.实施；指挥；n.行为
exploit|/ɪkˈsplɔɪt/|v.利用；剥削
govern|/ˈɡʌvən/|v.统治；控制
drive|/draɪv/|v.推动；驾驶
note|/nəʊt/|n.纸币；音符；笔记
station|/ˈsteɪʃn/|v.部署；n.车站
persuasive|/pəˈsweɪsɪv/|a.有说服力的
unreliable|/ˌʌnrɪˈlaɪəbl/|a.不可靠的
unrealistic|/ˌʌnrɪəˈlɪstɪk/|a.不现实的
extensive|/ɪkˈstensɪv/|a.广泛的
distrust|/dɪsˈtrʌst/|v.不信任
globalization|/ˌɡləʊbəlaɪˈzeɪʃn/|n.全球化
motivational|/ˌməʊtɪˈveɪʃnl/|a.激励的
unimaginable|/ˌʌnɪˈmædʒɪnəbl/|a.难以想象的
incurable|/ɪnˈkjʊərəbl/|a.无法治愈的
absorption|/əbˈzɔːpʃn/|n.吸收；专注
complainer|/kəmˈpleɪnə(r)/|n.抱怨者
promotion|/prəˈməʊʃn/|n.晋升；促销
donor|/ˈdəʊnə(r)/|n.捐赠者
publication|/ˌpʌblɪˈkeɪʃn/|n.出版；出版物
digestion|/daɪˈdʒestʃn/|n.消化；领悟
reprogram|/ˌriːˈprəʊɡræm/|v.重新编程
unnatural|/ʌnˈnætʃrəl/|a.不自然的
workout|/ˈwɜːkaʊt/|n.锻炼
emotionally|/ɪˈməʊʃənəli/|ad.情绪上
historically|/hɪˈstɒrɪkli/|ad.历史上
preferably|/ˈprefrəbli/|ad.更可取地
aspirational|/ˌæspɪˈreɪʃnl/|a.有抱负的
packed|/pækt/|a.挤满人的
co-author|/ˌkəʊ ˈɔːθə(r)/|n.合著者
aboard|/əˈbɔːd/|ad.在船/车上
abroad|/əˈbrɔːd/|ad.在国外
adapt|/əˈdæpt/|v.适应；改编
adopt|/əˈdɒpt/|v.采纳；收养
affect|/əˈfekt/|v.影响
effect|/ɪˈfekt/|n.效果；影响
altitude|/ˈæltɪtjuːd/|n.海拔
attitude|/ˈætɪtjuːd/|n.态度
angel|/ˈeɪndʒl/|n.天使
angle|/ˈæŋɡl/|n.角度
ankle|/ˈæŋkl/|n.脚踝
appropriate|/əˈprəʊpriət/|a.适当的
approximately|/əˈprɒksɪmətli/|ad.大约
attach|/əˈtætʃ/|v.附上；依恋
attack|/əˈtæk/|v./n.攻击
broad|/brɔːd/|a.宽阔的
breath|/breθ/|n.呼吸
breathe|/briːð/|v.呼吸
capital|/ˈkæpɪtl/|n.首都；资本；a.大写的
captain|/ˈkæptɪn/|n.船长；队长
caption|/ˈkæpʃn/|n.说明文字
change|/tʃeɪndʒ/|n.零钱；v.改变
clear|/klɪə(r)/|a.清楚的；v.清除
colleague|/ˈkɒliːɡ/|n.同事
college|/ˈkɒlɪdʒ/|n.大学
compete|/kəmˈpiːt/|v.竞争
complete|/kəmˈpliːt/|v.完成；a.完全的
conversation|/ˌkɒnvəˈseɪʃn/|n.对话
cycle|/ˈsaɪkl/|v.骑自行车；n.循环
couch|/kaʊtʃ/|n.长沙发
coach|/kəʊtʃ/|n.教练；长途车
dessert|/dɪˈzɜːt/|n.甜点
desert|/ˈdezət/|n.沙漠；v.抛弃
dive|/daɪv/|v.跳水
dust|/dʌst/|n.灰尘
dusk|/dʌsk/|n.黄昏
expect|/ɪkˈspekt/|v.期待
except|/ɪkˈsept/|prep.除…之外
quiet|/ˈkwaɪət/|a.安静的
quite|/kwaɪt/|ad.相当
optimistic|/ˌɒptɪˈmɪstɪk/|a.乐观的
pessimistic|/ˌpesɪˈmɪstɪk/|a.悲观的
neutral|/ˈnjuːtrəl/|a.中立的
objective|/əbˈdʒektɪv/|a.客观的
impartial|/ɪmˈpɑːʃl/|a.公正的
prejudiced|/ˈpredʒudɪst/|a.有偏见的
unbiased|/ʌnˈbaɪəst/|a.无偏见的
detached|/dɪˈtætʃt/|a.超然的
moderate|/ˈmɒdərət/|a.适度的
factual|/ˈfæktʃuəl/|a.事实的
ambiguous|/æmˈbɪɡjuəs/|a.模棱两可的
cautious|/ˈkɔːʃəs/|a.谨慎的
reserved|/rɪˈzɜːvd/|a.有所保留的
approving|/əˈpruːvɪŋ/|a.赞成的
supportive|/səˈpɔːtɪv/|a.支持的
doubtful|/ˈdaʊtfl/|a.怀疑的
skeptical|/ˈskeptɪkl/|a.怀疑的
dismissive|/dɪsˈmɪsɪv/|a.轻蔑的
indifferent|/ɪnˈdɪfrənt/|a.漠不关心的
critical|/ˈkrɪtɪkl/|a.批评的
blessing|/ˈblesɪŋ/|n.祝福
budget|/ˈbʌdʒɪt/|n.预算
coincidence|/kəʊˈɪnsɪdəns/|n.巧合
nervousness|/ˈnɜːvəsnəs/|n.紧张
presentation|/ˌpreznˈteɪʃn/|n.呈现；演讲
restriction|/rɪˈstrɪkʃn/|n.限制
greenery|/ˈɡriːnəri/|n.绿色植物
infrequent|/ɪnˈfriːkwənt/|a.不频繁的
worthless|/ˈwɜːθləs/|a.无价值的
evolve|/ɪˈvɒlv/|v.进化
exceed|/ɪkˈsiːd/|v.超过
exhaust|/ɪɡˈzɔːst/|v.耗尽
fascinating|/ˈfæsɪneɪtɪŋ/|a.迷人的
frame|/freɪm/|n.框架
graceful|/ˈɡreɪsfl/|a.优雅的
gratitude|/ˈɡrætɪtjuːd/|n.感激
hybrid|/ˈhaɪbrɪd/|n.杂交种
leap|/liːp/|v.跳跃
magnificent|/mæɡˈnɪfɪsnt/|a.壮丽的
marine|/məˈriːn/|a.海洋的
metaphor|/ˈmetəfɔː(r)/|n.隐喻
migration|/maɪˈɡreɪʃn/|n.迁移
miracle|/ˈmɪrəkl/|n.奇迹
modify|/ˈmɒdɪfaɪ/|v.修改
mutual|/ˈmjuːtʃuəl/|a.相互的
obstacle|/ˈɒbstəkl/|n.障碍
perspective|/pəˈspektɪv/|n.视角
proportion|/prəˈpɔːʃn/|n.比例
prosperity|/prɒˈsperəti/|n.繁荣
reinforce|/ˌriːɪnˈfɔːs/|v.加强
rival|/ˈraɪvl/|n.对手
sacrifice|/ˈsækrɪfaɪs/|v./n.牺牲
semester|/sɪˈmestə(r)/|n.学期
supplement|/ˈsʌplɪmənt/|n.补充
transition|/trænˈzɪʃn/|n.过渡
valid|/ˈvælɪd/|a.有效的
tropical|/ˈtrɒpɪkl/|a.热带的
"""

def parse(block):
    out=[]
    for line in block.strip().splitlines():
        line=line.strip()
        if not line or line.startswith('#'): continue
        parts=line.split('|')
        if len(parts)!=3: continue
        w,ph,mean=parts
        out.append((w.strip().lower(),ph.strip(),mean.strip()))
    return out

new_words=parse(NEW); obs_words=parse(OBSTACLE)
new_add=obs_add=dup_new=dup_obs=0
for w,ph,mean in new_words:
    if w in bank: dup_new+=1
    else: bank[w]={"w":w,"ph":ph,"mean":mean,"cat":1}; new_add+=1
for w,ph,mean in obs_words:
    if w in bank: dup_obs+=1
    else: bank[w]={"w":w,"ph":ph,"mean":mean,"cat":2}; obs_add+=1

print(f"新增词: 表内{len(new_words)} 实际加入{new_add} 与大纲重复{dup_new}")
print(f"障碍词: 表内{len(obs_words)} 实际加入{obs_add} 与已有重复{dup_obs}")
print("最终词库总数",len(bank))

# 写出JSON数组，按类别排序
final=sorted(bank.values(), key=lambda x:(x["cat"],x["w"]))
with open(os.path.join(OUT,"wordbank.json"),"w",encoding="utf-8") as f:
    json.dump(final,f,ensure_ascii=False,separators=(',',':'))
print("写入",os.path.join(OUT,"wordbank.json"),os.path.getsize(os.path.join(OUT,"wordbank.json")),"bytes")

# 分类统计
from collections import Counter
c=Counter(x["cat"] for x in final)
print("分类统计 大纲",c[0],"新增",c[1],"障碍",c[2])
