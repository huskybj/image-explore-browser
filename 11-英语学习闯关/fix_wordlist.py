# -*- coding: utf-8 -*-
"""
权威词表质量审查与修正：
1) 修复3行字段损坏(silent/soft/true)
2) 修复释义错位(woman/ambassadress)
3) 修复音标串行错位(约110条)：按英语知识给出正确英式IPA
4) 规范化单词字段(去尾部空格)，保留变形括号写法
输出：wordlist_fixed.json / wordlist_fixed.csv + 修正报告
"""
import json, re, csv, os

BASE = r"F:\workbuddy\2026-11-01-09-22-25\EnglishGameAndroid\.sheet-materials\20261215_073900"
data = json.load(open(os.path.join(BASE, "wordlist_3500.json"), encoding="utf-8"))

# ---------- 1. 字段损坏修复：用索引精确定位 ----------
BROKEN = {
    3086: ("silent", "/ˈsaɪlənt/", "a.无声的，沉默的；无对话的"),
    3170: ("soft", "/sɒft;(US)sɔːft/", "a.软的，柔和的；柔软的"),
    3602: ("true", "/truː/", "a.真的，真实的；忠诚的"),
}

# ---------- 2. 释义错位修复：按单词 ----------
MEAN_FIX = {
    "woman": "n.(复women)妇女，女人",
    "ambassadress": "n.女大使",
}

# ---------- 3. 音标错位修复：按单词给出正确英式音标 ----------
IPA_FIX = {
    "available":"/əˈveɪləbl/", "cloud":"/klaʊd/", "consume":"/kənˈsjuːm/",
    "dozen":"/ˈdʌzn/", "fly":"/flaɪ/", "food":"/fuːd/", "forget":"/fəˈɡet/",
    "fourth":"/fɔːθ/", "he":"/hiː, ɪ/", "honey":"/ˈhʌnɪ/", "lab":"/læb/",
    "menu":"/ˈmenjuː/", "park":"/pɑːk/", "persuade":"/pəˈsweɪd/",
    "pianist":"/ˈpɪənɪst/", "pig":"/pɪɡ/", "pile":"/paɪl/",
    "pleasure":"/ˈpleʒə(r)/", "plenty":"/ˈplentɪ/", "polish":"/ˈpɒlɪʃ/",
    "possess":"/pəˈzes/", "pound":"/paʊnd/", "preserve":"/prɪˈzɜːv/",
    "press":"/pres/", "pretend":"/prɪˈtend/", "respond":"/rɪˈspɒnd/",
    "should":"/ʃʊd, ʃəd/", "shout":"/ʃaʊt/", "side":"/saɪd/",
    "significance":"/sɪɡˈnɪfɪkəns/", "sixteen":"/ˌsɪksˈtiːn/",
    "size":"/saɪz/", "skate":"/skeɪt/", "slice":"/slaɪs/", "slow":"/sləʊ/",
    "smog":"/smɒɡ/", "smoke":"/sməʊk/", "smooth":"/smuːð/",
    "snatch":"/snætʃ/", "sneaker":"/ˈsniːkə(r)/", "sneeze":"/sniːz/",
    "sob":"/sɒb/", "sofa":"/ˈsəʊfə/", "somewhere":"/ˈsʌmweə(r)/",
    "soon":"/suːn/", "south":"/saʊθ/", "speak":"/spiːk/", "spell":"/spel/",
    "spend":"/spend/", "Swiss":"/swɪs/", "symptom":"/ˈsɪmptəm/",
    "technique":"/tekˈniːk/", "telephone":"/ˈtelɪfəʊn/",
    "telescope":"/ˈtelɪskəʊp/", "television":"/ˈtelɪvɪʒn/",
    "theory":"/ˈθɪərɪ/", "these":"/ðiːz/", "thirst":"/θɜːst/",
    "tidy":"/ˈtaɪdɪ/", "title":"/ˈtaɪtl/", "tobacco":"/təˈbækəʊ/",
    "today":"/təˈdeɪ/", "together":"/təˈɡeðə(r)/", "ton":"/tʌn/",
    "too":"/tuː/", "tortoise":"/ˈtɔːtəs/", "try":"/traɪ/", "twist":"/twɪst/",
    "unhappy":"/ʌnˈhæpi/", "unknown":"/ˌʌnˈnəʊn/",
    "vinegar":"/ˈvɪnɪɡə(r)/", "visit":"/ˈvɪzɪt/",
    "volleyball":"/ˈvɒlibɔːl/", "wag":"/wæɡ/", "wash":"/wɒʃ/",
    "weather":"/ˈweðə(r)/", "whistle":"/ˈwɪsl/", "white":"/waɪt/",
    "with":"/wɪð/", "wood":"/wʊd/", "workmate":"/ˈwɜːkmeɪt/",
    "worthy":"/ˈwɜːði/", "your":"/jɔː(r), jʊə(r)/", "zone":"/zəʊn/",
    "zoo":"/zuː/",
    # 不规则动词过去式/分词：给出正确音标（原表抄了原形音标）
    "arose":"/əˈrəʊz/", "arisen":"/əˈrɪzn/", "began":"/bɪˈɡæn/",
    "begun":"/bɪˈɡʌn/", "bent":"/bent/", "blew":"/bluː/", "blown":"/bləʊn/",
    "caught":"/kɔːt/", "drew":"/druː/", "drawn":"/drɔːn/",
    "drank":"/dræŋk/", "drunk":"/drʌŋk/", "drove":"/drəʊv/",
    "driven":"/ˈdrɪvn/", "struck":"/strʌk/", "stricken":"/ˈstrɪkən/",
    "took":"/tʊk/", "taken":"/ˈteɪkən/", "thought":"/θɔːt/",
    "thrown":"/θrəʊn/", "worse":"/wɜːs/", "worst":"/wɜːst/",
    "ambassadress":"/ˌæmbəˈsesdrəs/", "yourselves":"/jɔːˈselvz/",
    "twin":"/twɪn/",
}

def core(w):
    """取单词核心部分(去掉括号变形/等号注释)，用于匹配"""
    s = re.split(r'[\(（“=＝]', w)[0].strip()
    return re.sub(r'[^a-zA-Z]', '', s).lower()

log = []
# 应用损坏行修复
for idx, (w, ph, mean) in BROKEN.items():
    old = dict(data[idx])
    data[idx]["word"] = w; data[idx]["ph"] = ph; data[idx]["mean"] = mean
    log.append(f"[损坏修复] idx{idx}: {old['word']}/{old['ph']}/{old['mean'][:12]} -> {w}/{ph}/{mean[:12]}")

# 逐条应用释义与音标修复
fixed_mean = fixed_ipa = 0
for d in data:
    c = core(d["word"])
    if not c: continue
    if c in MEAN_FIX and d["mean"] != MEAN_FIX[c]:
        old = d["mean"]; d["mean"] = MEAN_FIX[c]; fixed_mean += 1
        log.append(f"[释义修复] {d['word']}: {old[:14]} -> {d['mean'][:14]}")
    if c in IPA_FIX and d["ph"] != IPA_FIX[c]:
        old = d["ph"]; d["ph"] = IPA_FIX[c]; fixed_ipa += 1
        log.append(f"[音标修复] {d['word']}: {old} -> {d['ph']}")

# 规范化：去单词首尾空格（保留内部写法）
for d in data:
    d["word"] = d["word"].strip()

# 写出
with open(os.path.join(BASE, "wordlist_fixed.json"), "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
with open(os.path.join(BASE, "wordlist_fixed.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["序号","单词","音标","中文意思"])
    for d in data: w.writerow([d["seq"], d["word"], d["ph"], d["mean"]])
with open(os.path.join(BASE, "fix_report.txt"), "w", encoding="utf-8") as f:
    f.write(f"总词条: {len(data)}\n损坏行修复: {len(BROKEN)}\n释义修复: {fixed_mean}\n音标修复: {fixed_ipa}\n\n")
    f.write("\n".join(log))

print(f"总词条 {len(data)} | 损坏修复 {len(BROKEN)} | 释义修复 {fixed_mean} | 音标修复 {fixed_ipa}")
print("报告条目", len(log))
for line in log[:8]: print(" ", line)
print("...")
for line in log[-6:]: print(" ", line)
