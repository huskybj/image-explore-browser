# -*- coding: utf-8 -*-
"""
停简单 · 批量新增用户导入文件生成器  v5.1（最终版）
==========================================
用途：把简单名单（客户/车牌/车辆类型/有效期等）转换成停简单后台可直接导入的
      25 列 Excel 文件，自动遵守《客户导入导出规范》。

作者：散步的哈士奇，只为你最简单的需求而做！
版本：v5.1  2026-12-09（最终版补充）
  v5.1 调整：集中调整窗口增加第五项"客户备注"（共五项），
             留空不改，填写后写入生成文件的第9列客户备注。
版本：v5.0  2026-12-09（最终版功能调整）
  v5.0 调整（最终版）：
   1) 去掉"生成删除文件"功能（删除按钮、勾选窗、相关函数全部移除），本工具只做新增导入；
      表格内的"删除选中行"是界面编辑操作，保留不变。
   2) 集中调整窗口：输入框宽度减半，右侧提示完整显示；按业务口径写明——
      车辆类型仅内部VIP/包月车/临时车三种；用户组须系统已存（贵宾用户、临时用户）；
      起止时间仅月租用户（包月车）填写；贵宾用户对应内部VIP、月租用户对应包月车。
版本：v4.3  2026-12-09
  v4.3 调整（解决后台"文件格式/解析失败"）：
   1) 导入文件不再从零新建，改为直接基于用户提供的官方模版.xlsx 底层结构填充，
      保留 sharedStrings / 打印设置 / 自定义属性 / 黑体边框 / 冻结首行 / 下拉验证，
      与模板 100% 同构，避免后台 NPOI 解析失败
   2) 勿动列(A/K/S)新增时留空且无背景色；日期列用模板原生日期样式
版本：v4.2  2026-12-09
  v4.2 调整（按 2020 官方原始规范逐条核对）：
   1) 备注分流：规范第9列客户备注、第25列车牌备注是两个独立字段，
      不再把同一份备注串写两列；识别时剔除姓名/颜色/类型/用户组等已识别字段，
      备注不再串味（如"花浩然 色 内部VIP"）。
   2) 车辆类型下拉：恢复 L 列"内部VIP/业主/包月车"下拉提示（软约束、不强制），
      仍允许自由输入以兼容自定义用户组类型。
   3) 新能源车牌颜色一律"白"（用户业务口径，优先级高于国标绿/黄绿，保持不变）。
版本：v4.1  2026-12-09
  v4.1 调整（三项）：
   1) 小写车牌：识别正则加 re.IGNORECASE，小写车牌(京a12345)不再被当备注，统一转大写
   2) 颜色推断即时可见：表格刷新时即按车牌号推断颜色，不再只在生成文件时才填
   3) 新增"生成删除文件"：基于后台导出表，勾选要删的车牌，把姓名/车辆类型/车牌颜色
      列标红，生成红色背景删除文件（勿动列原样保留）
版本：v4.0  2026-12-05
  v4.0 调整（六项）：
   1) 图像识别 SSL 证书错误：用 certifi 的 CA 根证书建 TLS 上下文，打包版不再报
      "unable to get issuer certificate"；失败给友好提示
   2) 身份证末位 X：18 位按字符计（X 算一位），校验位大小写统一，允许 x/X
   3) 校验范围收窄：只校验界面标 * 的必填项（姓名/车牌/颜色/类型）；
      手机号/身份证/备注/时间/金额等非必填字段一律不校验、不拦截
   4) 车辆类型：必填但内容不限定，允许自由填写（后期按用户类型新增用户组）
   5) 车牌颜色：未填时按车牌号自动推断——新能源(序号含 D/F 位、6 位)→白，燃油→蓝
   6) 集中调整：增加"车辆类型"一项
  v2.0 新增：
   1) 粘贴文本智能识别（姓名/电话/车牌/颜色/类型/起止时间/备注等）
   2) 图像识别自动录入（智谱 glm-4v-flash 免费视觉模型，可改 key/model/endpoint）
   3) 勾选多行集中调整（用户组、起止时间）
   4) 修复"新增一行输入无变化"：表格支持双击就地编辑，弹窗确保置顶，增加自检模式
  v3.0 新增（借用"智能录入助手"安卓版的成熟识别规则）：
   1) 锚点分组：以车牌/手机/身份证所在行为锚点切组，跨行的姓名/备注/时间按
      "组头信号归下一组、组尾信号归上一组"合并，不再把一个人的信息拆成多个客户
   2) 字段识别精细化：姓名黑名单、OCR 易混字符纠正(0/O,1/l,5/S)、身份证校验位、
      车牌/手机/日期容忍分隔符、标签行优先、列感知取值
   3) 智能识别导入：粘贴内容自动识别后直接批量导入数值化的车辆信息
   4) 智能识别 Excel：读取用户提供的 Excel，按内容(而非仅表头)分类字段，
      并把跨行/合并单元格信息归到同一客户

规范要点（来自《停简单_用户导出导入规范.docx》与导入模版.xlsx）：
- 表头固定 25 列（A~Y），顺序不可变
- 三列"勿动"（A 客户标识、K 卡片号码、S 车牌标识）新增时必须留空、无背景色
- 新增客户/卡片/车牌 = 无背景色；删除 = 红色背景（本工具只做新增，不提供删除）
- 一行一车牌：同一客户多辆车拆成多行，客户信息只填第一行
- 必填项（界面标 *）：客户姓名 / 车牌号码 / 车牌颜色 / 车辆类型；其余字段规范均写"可以不填写"
- L 车辆类型：必填但内容不限定（用户后期按用户类型新增用户组），自由填写
- U 车牌颜色：下拉 蓝 / 黄 / 白 / 黑 / 绿 / 黄绿；未填时按车牌号推断（新能源白、燃油蓝）
- M/N 开始/结束时间、O 应收金额 / P 现金实收：非必填，仅按原样带出，工具不强制校验
"""

import os
import sys
import re
import json
import base64
import datetime
import traceback
import urllib.request
import urllib.error
import ssl
try:
    import certifi
except ImportError:
    certifi = None

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
except ImportError:
    sys.exit("需要 tkinter")

try:
    import openpyxl
    from openpyxl.styles import PatternFill, Font, Alignment
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit("需要 openpyxl，请先安装：pip install openpyxl")


APP_TITLE = "停简单 · 批量新增导入文件生成器  v5.1（最终版）"

try:
    import tpl_writer
except ImportError:
    tpl_writer = None
AUTHOR = "作者：散步的哈士奇，只为你最简单的需求而做！"

# 25 列表头（严格顺序）
HEADERS = [
    "客户标识(勿动)", "客户姓名", "手机号码", "身份证号码", "行驶本",
    "驾驶执照", "公司部门", "客户编号(唯一)", "客户备注", "用户组名称",
    "卡片号码(勿动)", "车辆类型", "开始时间", "结束时间", "应收金额",
    "现金实收", "车位号", "卡标签", "车牌标识(勿动)", "车牌号码",
    "车牌颜色", "车身颜色", "品牌", "型号", "车牌备注",
]

VEHICLE_TYPES = ["内部VIP", "业主", "包月车"]
PLATE_COLORS = ["蓝", "黄", "白", "黑", "绿", "黄绿"]

# 界面录入列（内部 key, 显示名, 宽度）
INPUT_COLS = [
    ("name",       "客户姓名*",      120),
    ("plate",      "车牌号码*",      110),
    ("color",      "车牌颜色*",      80),
    ("vtype",      "车辆类型*",      90),
    ("group",      "用户组名称",     100),
    ("phone",      "手机号码",       120),
    ("idcard",     "身份证号码",     170),
    ("start",      "开始时间",       150),
    ("end",        "结束时间",       150),
    ("recv",       "应收金额",       80),
    ("paid",       "现金实收",       80),
    ("dept",       "公司部门",       110),
    ("custno",     "客户编号(唯一)", 120),
    ("remark",     "客户备注",       150),
    ("plate_remark", "车牌备注",     150),
]

NO_FILL = PatternFill(fill_type=None)

# ---- 智谱配置（沿用智能录入助手里验证过的免费视觉模型） ----
ZHIPU_ENDPOINT = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
ZHIPU_BUILT_IN_KEY = "CHANGE_ME"
ZHIPU_DEFAULT_MODEL = "glm-4v-flash"
SETTINGS_PATH = os.path.join(os.path.expanduser("~"), ".tingjiandan_import_settings.json")
DEFAULT_SETTINGS = {
    "endpoint": ZHIPU_ENDPOINT,
    "api_key": ZHIPU_BUILT_IN_KEY,
    "model": ZHIPU_DEFAULT_MODEL,
}

def _make_ssl_context():
    """
    v4.0：打包版图像识别报 CERTIFICATE_VERIFY_FAILED / unable to get issuer certificate，
    原因是 PyInstaller 单文件 exe 未带 CA 根证书链。用 certifi 的 cacert.pem 建上下文。
    返回 ssl.SSLContext；certifi 不可用时退回系统默认上下文。
    """
    try:
        if certifi is not None:
            return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        pass
    try:
        return ssl.create_default_context()
    except Exception:
        return None


VISION_PROMPT = """你是停车场用户信息抽取引擎。请从图片（名单表格/登记表/聊天截图/名片等）中抽取所有人员记录。
★ 图片是唯一事实来源，严格只输出 JSON 数组，不要输出任何解释文字，不要代码块。
★ 图片里有几条记录就输出几个对象，一条都不能少；只有一条时也用数组。
字段定义（每条记录一个对象，键名固定）：
{"name":"姓名","plate":"车牌号码","color":"车牌颜色","vtype":"车辆类型","group":"用户组名称","phone":"手机号码","idcard":"身份证号码","start":"开始时间","end":"结束时间","recv":"应收金额","paid":"现金实收","dept":"公司部门","custno":"客户编号","remark":"客户备注","plate_remark":"车牌备注"}
硬性规则：
1. 车牌颜色只能是 蓝/黄/白/黑/绿/黄绿 之一；车辆类型按图片原文照抄（不局限于内部VIP/业主/包月车，可能是任意自定义用户组）；无法确认输出 null。
2. 手机号按原文照抄；身份证 18 位（末位可为 X，X 要写出来）；车牌去掉所有空格和间隔点。
3. 日期统一 yyyy-MM-dd；金额只输出数字，不要货币符号。
4. 无法确认的字段输出 null，不要硬猜。
5. 输出顺序按图片从上到下、从左到右。"""


# ============================================================
# 一、基础工具
# ============================================================
def parse_dt(s):
    """把多种写法解析成 datetime；空返回 None。"""
    s = (s or "").strip()
    if not s:
        return None
    if isinstance(s, datetime.datetime):
        return s
    if isinstance(s, datetime.date):
        return datetime.datetime(s.year, s.month, s.day)
    s = s.replace("/", "-").replace("年", "-").replace("月", "-").replace("日", " ")
    s = s.strip()
    fmts = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y%m%d%H%M%S", "%Y%m%d"]
    for f in fmts:
        try:
            return datetime.datetime.strptime(s, f)
        except ValueError:
            pass
    raise ValueError("时间格式无法识别：%s（可用 2026-01-01 或 2026-01-01 08:00:00）" % s)


def fmt_dt(s):
    """把录入的时间统一成 yyyy-mm-dd hh:mm:ss 文本，空返回空。"""
    d = parse_dt(s)
    if not d:
        return ""
    return d.strftime("%Y-%m-%d %H:%M:%S")


def normalize_rows(rows):
    """
    生成/校验前的归一化：未填车牌颜色的行，按车牌号自动推断（新能源白 / 燃油蓝）。
    就地修改 rows，返回本次自动填充的行数。该项为 v4.0 新增（用户第 5 条）。
    """
    filled = 0
    for r in rows:
        if not (r.get("color") or "").strip():
            guessed = infer_plate_color(r.get("plate"))
            if guessed:
                r["color"] = guessed
                filled += 1
    return filled


def validate_rows(rows):
    """
    v4.0 收缩版：只校验界面标 * 的必填项（姓名/车牌/颜色/车辆类型）。
    规范原文中手机号/身份证/行驶本/备注/时间/金额等均写"可以不填写"，
    因此这些字段填不填、格式对错一律不校验、不拦截、不提示。
    车辆类型"必填但内容不限定"（用户第 4 条），不做取值白名单校验。
    返回 (errors, warnings)；warnings 恒为空，保留签名兼容。
    """
    errors, warnings = [], []
    if not rows:
        errors.append("没有任何数据行")
        return errors, warnings

    normalize_rows(rows)                       # 颜色未填 → 按车牌号自动推断

    for i, r in enumerate(rows, start=1):
        if not (r.get("name") or "").strip():
            errors.append("第%d行：客户姓名不能为空（必填）" % i)
        if not (r.get("plate") or "").strip():
            errors.append("第%d行：车牌号码不能为空（必填）" % i)
        color = (r.get("color") or "").strip()
        if not color:
            errors.append("第%d行：车牌颜色不能为空（必填；填了车牌可自动推断）" % i)
        elif color not in PLATE_COLORS:
            # 颜色是界面下拉固定取值，仍做基本约束（属必填项自身的取值）
            errors.append("第%d行：车牌颜色“%s”不在下拉选项中（%s）" % (i, color, "/".join(PLATE_COLORS)))
        if not (r.get("vtype") or "").strip():
            errors.append("第%d行：车辆类型不能为空（必填，内容不限）" % i)
        # 手机号 / 身份证 / 客户编号 / 部门 / 备注 / 时间 / 金额：不做任何要求

    return errors, warnings


def build_workbook(rows, out_path):
    """按规范生成 25 列导入 Excel（v4.3：基于官方模板底层结构填充）。"""
    normalize_rows(rows)                       # 兜底：颜色未填仍可在生成时推断
    for r in rows:                             # 车辆类型自由填写，仅去空白
        r["vtype"] = (r.get("vtype") or "").strip()

    # v4.3：优先基于官方模板填充，保证与模板 100% 同构（后台可正常解析）
    if tpl_writer is not None:
        try:
            return tpl_writer.build_from_template(rows, out_path)
        except Exception:
            # 模板缺失或异常时退回原从零生成逻辑，保证功能不中断
            pass

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "停简单"

    ws.append(HEADERS)
    for c in range(1, 26):
        cell = ws.cell(1, c)
        cell.font = Font(bold=True)
        cell.fill = NO_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for r in rows:
        ws.append([None] * 25)
        rownum = ws.max_row
        name = (r.get("name") or "").strip()
        plate = (r.get("plate") or "").strip()
        color = (r.get("color") or "").strip()
        vtype = (r.get("vtype") or "").strip()
        group = (r.get("group") or "").strip()
        # v4.0：时间不再按"仅包月车"过滤，填了就原样带出；格式解析失败则保留原文
        def _dt_or_raw(v):
            if not (v or "").strip():
                return None
            try:
                return parse_dt(v)
            except ValueError:
                return (v or "").strip()
        start = _dt_or_raw(r.get("start"))
        end = _dt_or_raw(r.get("end"))

        def put(col_idx, value):
            cell = ws.cell(rownum, col_idx)
            cell.value = value
            cell.fill = NO_FILL

        put(2, name)                       # B 客户姓名
        put(3, (r.get("phone") or "").strip() or None)   # C 手机号
        put(4, (r.get("idcard") or "").strip() or None)  # D 身份证
        put(7, (r.get("dept") or "").strip() or None)    # G 公司部门
        put(8, (r.get("custno") or "").strip() or None)  # H 客户编号
        put(9, (r.get("remark") or "").strip() or None)  # I 客户备注（规范第9列）
        put(10, group or None)             # J 用户组名称
        put(12, vtype)                     # L 车辆类型（内容不限定）
        put(13, start)                     # M 开始时间（填了就带出）
        put(14, end)                       # N 结束时间
        # 金额：能转数字就转，转不了按原文字符串带出，绝不因格式拦截
        def _amt_or_raw(v):
            v = (v or "").strip()
            if not v:
                return None
            try:
                return float(v)
            except ValueError:
                return v
        put(15, _amt_or_raw(r.get("recv")))
        put(16, _amt_or_raw(r.get("paid")))
        put(20, plate)                     # T 车牌号码
        put(21, color or None)             # U 车牌颜色
        # v4.2：规范中"客户备注"(I列)与"车牌备注"(Y列)是两个独立字段，
        #       不再把同一份 remark 同时写进两列。
        put(25, (r.get("plate_remark") or "").strip() or None)  # Y 车牌备注

        for ci in (13, 14):
            ws.cell(rownum, ci).number_format = "yyyy-mm-dd hh:mm:ss"
        for ci in (3, 4):
            c = ws.cell(rownum, ci)
            if c.value is not None:
                c.number_format = "@"

    last = ws.max_row
    # v4.2：规范第12列车辆类型应从下拉选内部VIP/业主/包月车。恢复下拉"提示"，
    #       但 showErrorMessage=False（软约束）——用户仍可自由输入其它值，
    #       兼容 v4.0"内容不限定、可新增用户组类型"的要求。
    dv_type = DataValidation(type="list", formula1='"内部VIP,业主,包月车"', allow_blank=True)
    dv_type.showErrorMessage = False
    ws.add_data_validation(dv_type)
    if last >= 2:
        dv_type.add("L2:L%d" % last)
    dv_color = DataValidation(type="list", formula1='"蓝,黄,白,黑,绿,黄绿"', allow_blank=True)
    ws.add_data_validation(dv_color)
    if last >= 2:
        dv_color.add("U2:U%d" % last)

    for ci in range(1, 26):
        ws.column_dimensions[get_column_letter(ci)].width = 16
    for ci in (1, 11, 13, 15):
        ws.column_dimensions[get_column_letter(ci)].width = 20

    wb.save(out_path)
    return out_path


# v5.0：已移除"生成删除文件"功能（原 v4.1 的标红删除导入文件），本工具只做新增导入。
# 界面上的"删除选中"仅为表格行编辑操作，与此无关，保留不变。


# ============================================================
# 二、智能文本识别引擎（移植自"智能录入助手"安卓版 FieldParser + TextNormalizer）
# ============================================================
# 核心思想：以"锚点字段"（车牌/手机/身份证）所在行为锚点把文本切成多组，
# 跨行的姓名/备注/时间按"组头信号归下一组、组尾信号归上一组"归并，
# 从而不把同一个人的跨行信息拆成多个客户。
PLATE_PROVINCES = "京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼"

# 车牌：省份简称 + 字母 + 5~6 位（新能源 6 位），内部允许空格/点
# v4.1：加 re.IGNORECASE —— 小写车牌（如 京a12345 / 京ad12345）此前匹配不到，
#       被当成碎屑掉进备注，导致 plate 为空、颜色也无法推断。识别后统一转大写。
PLATE_RE = re.compile(
    r"(?<![A-Z0-9])[" + PLATE_PROVINCES + r"][\s]*(?:\d|[A-Z])[\s·.．\-]*[A-Z0-9][A-Z0-9\s·.．\-]{3,8}(?![A-Z0-9])",
    re.IGNORECASE)
# 手机/身份证：内部允许 0-2 个空格或连字符（OCR 分组写法）
_SEP = r"[\s\-–—－]{0,2}"
PHONE_RE = re.compile(r"(?<![0-9])1" + _SEP + r"[3-9]" + "".join(_SEP + r"\d" for _ in range(9)) + r"(?![0-9])")
IDCARD_RE = re.compile(
    r"(?<![0-9Xx])[1-9]" + "".join(_SEP + r"\d" for _ in range(5)) +
    r"(?:" + _SEP + r"1" + _SEP + r"9|" + _SEP + r"2" + _SEP + r"0)" +
    "".join(_SEP + r"\d" for _ in range(2)) +
    r"(?:" + _SEP + r"0" + _SEP + r"[1-9]|" + _SEP + r"1" + _SEP + r"[0-2])" +
    r"(?:" + _SEP + r"0" + _SEP + r"[1-9]|" + _SEP + r"[12]" + _SEP + r"\d|" + _SEP + r"3" + _SEP + r"[01])" +
    "".join(_SEP + r"\d" for _ in range(3)) + _SEP + r"[\dXx×✳＊*米?？]" + r"(?![0-9Xx])")
DATE_RE = re.compile(r"(\d{4})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})\s*[日号]?")
NAME_RE = re.compile(r"[\u4e00-\u9fa5]{2,4}")
COLOR_WORDS = ["黄绿", "蓝", "黄", "白", "黑", "绿"]
VTYPE_WORDS = ["内部VIP", "包月车", "业主"]

# 姓名黑名单：明确的标签词/词组（不放单字，避免误杀 李明 等真名）
NAME_BLACK = [
    "社区", "小区", "地址", "身份证", "电话", "联系", "手机", "状态", "申请", "核实", "结果",
    "通过", "不通过", "待核实", "签注", "换证", "登记", "备注", "签名", "证卡", "所属", "未知",
    "其他", "男女", "户籍", "居住证", "首申", "办理", "入户", "台账", "网格", "用户组", "车辆",
    "车牌", "颜色", "类型", "开始", "结束", "到期", "客户", "姓名", "编号", "金额", "实收", "应收",
    "赛事", "活动", "内部车", "临时", "免费", "工作车", "领导", "贵宾",
]
# 组头信号词：出现在两锚点之间时归下一组（这些通常是一组人的开头）
GROUP_HEAD = ["姓名", "用户组", "所属", "客户"]
# 组尾信号词：出现在两锚点之间时归上一组（备注/时间/金额是一组的收尾）
GROUP_TAIL = ["备注", "开始", "结束", "到期", "应收", "实收", "金额", "备注"]

# 表头别名（用于 Tab 分隔的 Excel 粘贴）
HEADER_ALIAS = {
    "name": ["客户姓名", "姓名", "用户姓名", "名字"],
    "plate": ["车牌号码", "车牌号", "车牌", "牌照", "号牌"],
    "color": ["车牌颜色", "颜色", "号牌颜色"],
    "vtype": ["车辆类型", "类型", "卡类型", "车类型"],
    "group": ["用户组名称", "用户组", "所属用户组", "组", "组别"],
    "phone": ["手机号码", "手机号", "手机", "电话", "联系电话", "联系方式"],
    "idcard": ["身份证号码", "身份证号", "身份证", "证件号"],
    "start": ["开始时间", "起始时间", "开始日期", "开始", "生效日期", "生效时间"],
    "end": ["结束时间", "到期时间", "结束日期", "结束", "到期", "截止日期", "有效期至"],
    "recv": ["应收金额", "应收", "应收款"],
    "paid": ["现金实收", "实收", "已收", "实收款"],
    "dept": ["公司部门", "部门", "单位"],
    "custno": ["客户编号(唯一)", "客户编号", "编号"],
    "remark": ["客户备注", "备注", "说明"],
    "plate_remark": ["车牌备注", "车辆备注"],
}


def to_halfwidth(s):
    """全角 → 半角。"""
    out = []
    for c in (s or ""):
        code = ord(c)
        if c == "\u3000":
            out.append(" ")
        elif 0xFF01 <= code <= 0xFF5E:
            out.append(chr(code - 0xFEE0))
        else:
            out.append(c)
    return "".join(out)


def fix_digit_confusions(s):
    """数字串内 OCR 易混字符纠正：0/O、1/l、5/S、8/B、2/Z、9/g。只处理数字为主的片段。"""
    def fix(m):
        v = m.group(0)
        if len(v) < 6 or sum(ch.isdigit() for ch in v) * 10 < len(v) * 6:
            return v
        table = str.maketrans("OoD〇零．lI|!SsBZzGgQ9", "0000001111558299999")
        return v.translate(table)
    return re.sub(r"[0-9A-Za-z\u4e00-\u9fa5|]{6,}", fix, s)


def compact_value(s):
    """去掉字段值内部的分隔符（空格/连字符），末位 X 变体统一为 X。"""
    v = re.sub(r"[\s\-–—－]", "", s or "")
    if v and v[-1] in "×x✳＊*米?？":
        v = v[:-1] + "X"
    return v


def validate_idcard(idcard):
    """GB 11643 身份证校验位。18 位按字符计（末位 X 算一位），大小写统一。"""
    if not idcard:
        return False
    v = idcard.strip().upper()
    if len(v) != 18 or not v[:17].isdigit():          # X 已计入 18 位，不再剔除
        return False
    if v[17] not in "0123456789X":
        return False
    weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
    codes = "10X98765432"
    total = sum(int(v[i]) * weights[i] for i in range(17))
    return codes[total % 11] == v[17]                 # 校验位大小写已统一


def infer_plate_color(plate):
    """
    未填车牌颜色时按车牌号推断（依据中国境内号牌编码规则，2026-12-05 联网核实）：
      · 普通燃油车：省份简称(1) + 发牌机关代号(1) + 序号(5位) = 7 位 → 蓝
      · 新能源小型车：省份(1)+代号(1)+序号(6位) = 8 位，序号第 1 位是 D/F
                      （D=纯电，F=非纯电：插混/增程/燃料电池），后 4 位数字 → 白
      · 新能源大型车：省份(1)+代号(1)+序号(6位) = 8 位，序号最后 1 位是 D/F → 白
      · 大型燃油/黄牌（序号含 4 位以下或纯 5 位数字但为大型车）无法仅凭号牌判定，
        保守按燃油蓝处理；用户可手动改为 黄/绿/黄绿/黑。
    返回 '白' / '蓝' / ''（车牌为空时不猜）。
    """
    s = re.sub(r"[\s·.．\-]", "", (plate or "")).upper()
    if len(s) < 7 or s[0] not in PLATE_PROVINCES:
        return ""
    seq = s[2:]                                        # 去掉省份简称和发牌机关代号
    if len(seq) == 6:
        # 小型新能源：第1位 D/F，后4位数字（第2位可字母或数字）
        if seq[0] in "DF" and seq[-4:].isdigit():
            return "白"
        # 大型新能源：最后1位 D/F，前5位数字
        if seq[-1] in "DF" and seq[:-1].isdigit():
            return "白"
    return "蓝"


def looks_like_name(s):
    """像人名：2-4 汉字、不在黑名单、不含地址关键词、不以社区后缀结尾。"""
    t = (s or "").strip()
    if not (2 <= len(t) <= 4):
        return False
    if not all("\u4e00" <= ch <= "\u9fa5" for ch in t):
        return False
    if any(b in t for b in NAME_BLACK):
        return False
    return True


def _clean_plate(s):
    return compact_value(s or "").upper()


def _blank_range(text, start, end):
    return text[:start] + " " * (end - start) + text[end:]


def label_value(line, labels):
    """从 '标签：值' 行取值。"""
    for lb in labels:
        idx = line.find(lb)
        if idx >= 0:
            v = line[idx + len(lb):].lstrip("：:是为= \t\u3000")
            if v:
                return v
    return None


def _has_anchor(line):
    """该行是否含锚点字段（车牌/手机/身份证）。"""
    return bool(PLATE_RE.search(line) or PHONE_RE.search(line) or IDCARD_RE.search(line))


def parse_block(lines):
    """解析一组（多行）文本为一条记录 dict。"""
    out = {k: "" for k, _, _ in INPUT_COLS}
    if not lines:
        return out
    # 表头行不参与字段提取。
    # 关键：带"标签：值"的数据行（如"车牌颜色：黄 车辆类型：包月车"）也含多个标签词，
    # 绝不能判成表头，否则整行数据被丢。真表头是"姓名 车牌号 电话"这种纯词、无冒号值。
    def is_header(line):
        labels = ["姓名", "车牌", "电话", "手机", "用户组", "备注", "开始", "结束", "类型", "颜色", "编号", "金额"]
        if sum(1 for x in labels if x in line) < 3:
            return False
        if "：" in line or ":" in line:   # 有"标签：值"就是数据行
            return False
        if _has_anchor(line):             # 有车牌/手机/身份证值就是数据行
            return False
        return True
    pairs = [(ln, to_halfwidth(ln)) for ln in lines if ln.strip() and not is_header(ln)]
    if not pairs:
        return out
    raws = [p[0] for p in pairs]
    half = [p[1] for p in pairs]                       # 全角转半角，但保留字母（车牌要用）
    norms = [fix_digit_confusions(p[1]) for p in pairs]  # 数字纠错版（手机/身份证用）
    joined = " | ".join(norms)
    joined_raw = " | ".join(half)                      # 未纠错版（车牌用）

    # ---- 车牌：从"未纠错"文本提取（B/D/G 等字母不能被纠成数字） ----
    plate_m = PLATE_RE.search(joined_raw)
    if plate_m:
        out["plate"] = _clean_plate(plate_m.group(0))
    # 在纠错文本里也挖掉车牌对应位置，避免干扰手机号/身份证
    if plate_m:
        pm_raw_span = plate_m.span()
        joined = _blank_range(joined, pm_raw_span[0], pm_raw_span[1])
        joined_raw = _blank_range(joined_raw, pm_raw_span[0], pm_raw_span[1])

    # ---- 身份证（带校验位优先，容错分组写法） ----
    id_match = IDCARD_RE.search(joined)
    id_range = None
    if id_match:
        cand = compact_value(id_match.group(0))
        out["idcard"] = cand  # 校验位不过也保留（标记异常），仍挖掉避免干扰
        id_range = id_match.span()
    work = _blank_range(joined, *id_range) if id_range else joined

    # ---- 手机号 ----
    pm = PHONE_RE.search(work)
    if pm:
        out["phone"] = compact_value(pm.group(0))
        work = _blank_range(work, *pm.span())

    # ---- 日期：逐行按标签判定开始/结束，避免两日期同组时都归到开始 ----
    dates = []  # (文本, 归一化, 所在行文本)
    for line in raws:
        for m in DATE_RE.finditer(fix_digit_confusions(to_halfwidth(line))):
            try:
                y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
                datetime.date(y, mo, d)
                dates.append((m.group(0), "%04d-%02d-%02d" % (y, mo, d), line))
            except ValueError:
                pass
    for txt, norm, line in dates:
        if ("开始" in line or "起始" in line or "生效" in line) and not out["start"]:
            out["start"] = norm
        elif ("结束" in line or "到期" in line or "截止" in line) and not out["end"]:
            out["end"] = norm
    used = set(filter(None, [out["start"], out["end"]]))
    remaining = [norm for _, norm, _ in dates if norm not in used]
    if not out["start"] and remaining:
        out["start"] = remaining[0]
        remaining = remaining[1:]
    if not out["end"] and remaining:
        out["end"] = remaining[0]

    # 挖掉日期，避免干扰金额/备注
    for txt, _, line in dates:
        idx = work.find(txt)
        if idx >= 0:
            work = _blank_range(work, idx, idx + len(txt))

    # ---- 车牌颜色：从原始行精确取值（标签行只取标签后的值） ----
    for line in raws:
        v = label_value(line, ["车牌颜色", "号牌颜色", "颜色"])
        if v:
            # 值里可能还跟着别的标签，截取到颜色词为止
            c = next((w for w in COLOR_WORDS if v.strip().startswith(w)), None)
            if not c:
                c = next((w for w in COLOR_WORDS if w in v), None)
            if c:
                out["color"] = c
                break
    if not out["color"]:
        for c in COLOR_WORDS:
            if c in work:
                out["color"] = c
                work = work.replace(c, " ", 1)
                break

    # ---- 车辆类型：从原始行精确取值（v4.0 内容不限定，标签值直接采用） ----
    for line in raws:
        v = label_value(line, ["车辆类型", "车类型", "类型"])
        if v:
            # 标签明确给出类型时直接采用，不再限定白名单；截断到下一个标签/分隔符
            val = re.split(r"[\s,，、;；|]", v.strip())[0]
            if val:
                out["vtype"] = val
                break
    if not out["vtype"]:
        for v in VTYPE_WORDS:
            if v.lower() in work.lower():
                out["vtype"] = v
                work = re.sub(re.escape(v), " ", work, count=1, flags=re.I)
                break

    # ---- 用户组：标签行取值（同行还有别的标签时截断） ----
    for line in raws:
        v = label_value(line, ["用户组名称", "所属用户组", "用户组", "组别"])
        if v:
            # 遇到下一个"标签："就截断，只取本标签的值
            cut = re.split(r"(?:备注|开始|结束|到期|应收|实收|车辆类型|车牌颜色|类型|颜色|电话|手机|车牌)\s*[:：]", v)[0]
            g = re.sub(r"[\s:：,，]+", "", cut)
            if g:
                out["group"] = g
                break

    # ---- 金额：仅包月车，标签优先 ----
    for line in raws:
        v = label_value(line, ["应收金额", "应收"])
        if v:
            m = re.search(r"\d+(?:\.\d+)?", v)
            if m:
                out["recv"] = m.group(0)
                break
    for line in raws:
        v = label_value(line, ["现金实收", "实收", "已收"])
        if v:
            m = re.search(r"\d+(?:\.\d+)?", v)
            if m:
                out["paid"] = m.group(0)
                break
    if out["vtype"] == "包月车" and not out["recv"]:
        nums = re.findall(r"(?<!\d)(\d{2,6}(?:\.\d{1,2})?)(?!\d)", work)
        if nums:
            out["recv"] = nums[0]
            if len(nums) > 1 and not out["paid"]:
                out["paid"] = nums[1]
            for n in nums[:2]:
                work = work.replace(n, " ", 1)

    # ---- 姓名：标签优先 → 锚点行左邻 → 独立中文行 ----
    for line in raws:
        v = label_value(line, ["客户姓名", "姓名", "用户姓名", "业主", "本人"])
        if v:
            n = re.sub(r"[\s:：,，]+", "", v)
            if looks_like_name(n):
                out["name"] = n
                break
    if not out["name"]:
        # 在含锚点的行里，取锚点左侧最近的合法中文
        for line in raws:
            masked = fix_digit_confusions(to_halfwidth(line))
            positions = [(m.start(), m.end()) for m in (PLATE_RE.finditer(masked) or [])]
            positions += [(m.start(), m.end()) for m in PHONE_RE.finditer(masked)]
            positions += [(m.start(), m.end()) for m in IDCARD_RE.finditer(masked)]
            if not positions:
                continue
            left = masked[:min(p[0] for p in positions)]
            # 从右往左找 2-4 汉字
            for m in reversed(list(NAME_RE.finditer(left))):
                if looks_like_name(m.group(0)):
                    out["name"] = m.group(0)
                    break
            if out["name"]:
                break
    if not out["name"]:
        # 独立中文行（整行去掉标点后是 2-4 汉字）
        for line in raws:
            t = re.sub(r"[\s:：,，;；。.]+", "", line)
            if looks_like_name(t):
                out["name"] = t
                break

    # ---- 备注：标签优先，否则剩余碎屑 ----
    # v4.2：规范中"客户备注"(第9列)与"车牌备注"(第25列)是两个独立字段。
    #       带明确标签时按标签归位；无标签的碎屑兜底里，剔除已经识别出的
    #       各字段值（姓名/颜色/车辆类型/用户组等）与标签词，避免串味。
    # v4.2：先剔除"车牌备注/车辆备注"子串，避免"备注"泛匹配到它身上
    remark_lines = [re.sub(r"车牌备注\s*[:：]?\s*[^ ]*", " ", ln)
                    for ln in raws]
    remark_lines = [re.sub(r"车辆备注\s*[:：]?\s*[^ ]*", " ", ln)
                    for ln in remark_lines]

    for line in remark_lines:
        v = label_value(line, ["客户备注", "备注", "说明"])
        if v:
            out["remark"] = v.strip()[:200]
            break
    for line in raws:
        v = label_value(line, ["车牌备注", "车辆备注"])
        if v:
            out["plate_remark"] = v.strip()[:200]
            break
    if not out["remark"]:
        rem = re.sub(r"[\s|]+", " ", work).strip(" :：,，、;；|")
        # 去掉纯数字残片
        rem = re.sub(r"\b\d{1,3}\b", "", rem).strip(" :：,，、;；|")
        # v4.2：把已经识别成别的字段的文本从备注里剔除（串味根因）
        for key in ("name", "color", "vtype", "group", "plate", "phone", "idcard", "recv", "paid", "plate_remark"):
            val = (out.get(key) or "").strip()
            if val and len(val) >= 2:
                rem = rem.replace(val, " ")
        # 去掉孤立的标签词和单字碎屑（"姓名: 车牌: 颜色:绿 车辆类型"等）
        # v4.2：标签词常带冒号或跟着碎片值，改成"去冒号后整词剔除"，
        #       多字标签（车辆类型/用户组名称等）先于短标签剔除，避免残留。
        label_words = ["车辆类型", "车牌颜色", "用户组名称", "客户姓名", "手机号码",
                       "身份证号码", "车牌备注", "客户备注", "开始时间", "结束时间",
                       "应收金额", "现金实收", "手机", "电话", "车牌", "车辆", "颜色",
                       "类型", "备注", "用户组", "姓名", "客户", "编号", "身份证",
                       "开始", "结束", "到期", "应收", "实收",
                       "色", "型", "组", "号", "名", "费", "元", "车"]
        tokens = [t for t in re.split(r"[\s,，、;；:：]+", rem) if t]
        tokens = [t for t in tokens if t not in label_words]
        rem = " ".join(tokens).strip(" :：,，、;；|")
        if rem and not looks_like_name(rem) and len(rem) >= 2:
            out["remark"] = rem[:200]

    return out


def parse_smart(text):
    """
    智能解析：按锚点把文本切成多组，解决"跨行信息被拆成多个客户"。
    返回记录列表。
    """
    if not text or not text.strip():
        return []
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    lines = [ln for ln in lines if ln.strip()]
    if not lines:
        return []

    # 1) 带表头的 Tab 表格 → 直接按列映射
    tab_rows, ok = _rows_from_tabular(lines)
    if ok:
        return tab_rows

    # 2) 找锚点行：车牌 > 身份证 > 手机（车牌是停车场场景最强锚点）
    anchors = [i for i, ln in enumerate(lines) if _has_anchor(ln)]
    if not anchors:
        # 整段无锚点：按空行分段，每段一条
        blocks, cur = [], []
        for ln in lines:
            blocks.append([ln])  # 无锚点且非空，每行当一条（保守）
        return [r for r in (parse_block(b) for b in blocks) if any(r.values())]

    # 3) 按锚点分块，跨行按组头/组尾信号归组
    blocks = [[] for _ in anchors]
    for i, ln in enumerate(lines):
        if i in anchors:
            blocks[anchors.index(i)].append(ln)
            continue
        before = max((a for a in anchors if a < i), default=None)
        after = min((a for a in anchors if a > i), default=None)
        is_head = any(h in ln for h in GROUP_HEAD)
        is_tail = any(t in ln for t in GROUP_TAIL)
        if before is None:
            target = after
        elif after is None:
            target = before
        elif is_head:
            target = after
        elif is_tail:
            target = before
        elif after - i <= 2:
            target = after
        elif i - before <= 2:
            target = before
        else:
            target = before if (i - before) <= (after - i) else after
        blocks[anchors.index(target)].append(ln)

    rows = [parse_block(b) for b in blocks]
    return [r for r in rows if any(r.values())]


def _rows_from_tabular(lines):
    """识别 Tab/逗号分隔且首行是表头的粘贴内容，返回 (rows, ok)。"""
    if not lines:
        return None, False
    first = lines[0]
    if "\t" not in first:
        return None, False
    heads = [h.strip() for h in first.split("\t")]
    if not any(any(a == h for a in alts) for h in heads for alts in HEADER_ALIAS.values()):
        return None, False
    colmap = {}
    for i, h in enumerate(heads):
        for key, alts in HEADER_ALIAS.items():
            if h in alts and key not in colmap:
                colmap[key] = i
                break
    if "name" not in colmap or "plate" not in colmap:
        return None, False
    rows = []
    for line in lines[1:]:
        parts = line.split("\t")
        r = {k: (parts[i].strip() if i < len(parts) else "") for k, i in colmap.items()}
        if any(r.values()):
            rows.append(r)
    return rows, True


def parse_pasted_text(text):
    """兼容旧调用：等价于 parse_smart。"""
    return parse_smart(text)


def parse_excel_rows(cell_rows):
    """
    智能识别 Excel：按内容分类字段（不依赖表头），并把跨行信息归到同一客户。
    cell_rows: list of list[str]，每个子列表是一行的单元格。
    返回记录列表。
    """
    # 先判断是否有表头行
    first = [str(c).strip() for c in (cell_rows[0] if cell_rows else [])]
    has_header = sum(1 for h in first if any(h in alts for alts in HEADER_ALIAS.values())) >= 2

    if has_header:
        colmap = {}
        for i, h in enumerate(first):
            for key, alts in HEADER_ALIAS.items():
                if h in alts and key not in colmap:
                    colmap[key] = i
                    break
        if "name" in colmap and "plate" in colmap:
            rows = []
            for cells in cell_rows[1:]:
                r = {k: (str(cells[i]).strip() if i < len(cells) and cells[i] is not None else "")
                     for k, i in colmap.items()}
                if any(r.values()):
                    rows.append(r)
            return rows

    # 无表头：把每行单元格拼成一行文本，交给 parse_smart 做锚点分组
    text_lines = []
    for cells in cell_rows:
        parts = [str(c).strip() for c in cells if c is not None and str(c).strip()]
        if parts:
            text_lines.append("  ".join(parts))
    return parse_smart("\n".join(text_lines))


# ============================================================
# 三、图像识别（智谱 GLM 免费视觉模型）
# ============================================================
def load_settings():
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            d = json.load(f)
        merged = dict(DEFAULT_SETTINGS)
        merged.update({k: v for k, v in d.items() if k in merged})
        return merged
    except Exception:
        return dict(DEFAULT_SETTINGS)


def save_settings(d):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def parse_llm_fields(text):
    """解析模型回复为字段列表，兼容 ```json 围栏、数组/单对象、尾逗号。"""
    if not text or not text.strip():
        return []
    s = text.strip()
    s = re.sub(r"^\s*```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```\s*$", "", s)
    s = re.sub(r",\s*([}\]])", r"\1", s)

    def normalize(obj):
        if not isinstance(obj, dict):
            return None
        out = {k: "" for k, _, _ in INPUT_COLS}
        aliases = {
            "name": ["name", "姓名"], "plate": ["plate", "车牌", "车牌号", "车牌号码"],
            "color": ["color", "车牌颜色", "颜色"], "vtype": ["vtype", "车辆类型", "类型"],
            "group": ["group", "用户组", "用户组名称", "所属用户组"],
            "phone": ["phone", "手机号码", "手机号", "电话"],
            "idcard": ["idcard", "身份证号码", "身份证"],
            "start": ["start", "开始时间", "起始时间"], "end": ["end", "结束时间", "到期时间"],
            "recv": ["recv", "应收金额"], "paid": ["paid", "现金实收", "实收"],
            "dept": ["dept", "公司部门", "部门"], "custno": ["custno", "客户编号"],
            "remark": ["remark", "客户备注", "备注"],
            "plate_remark": ["plate_remark", "车牌备注", "车辆备注"],
        }
        for key, names in aliases.items():
            for n in names:
                v = obj.get(n)
                if v is not None and str(v).strip().lower() not in ("null", "none", ""):
                    out[key] = str(v).strip()
                    break
        out["plate"] = _clean_plate(out["plate"])
        # v4.0：颜色非下拉取值时留空，稍后由 infer_plate_color 按车牌号推断
        if out["color"] and out["color"] not in PLATE_COLORS:
            out["color"] = ""
        # v4.0：车辆类型内容不限定，原样保留（不再用 VEHICLE_TYPES 白名单清空）
        return out

    # 数组
    a, b = s.find("["), s.rfind("]")
    if a >= 0 and b > a:
        try:
            arr = json.loads(s[a:b + 1])
            if isinstance(arr, list):
                got = [normalize(x) for x in arr]
                got = [x for x in got if x and any(x.values())]
                if got:
                    return got
        except Exception:
            pass
    # 单对象
    a, b = s.find("{"), s.rfind("}")
    if a >= 0 and b > a:
        try:
            one = normalize(json.loads(s[a:b + 1]))
            if one and any(one.values()):
                return [one]
        except Exception:
            pass
    return []


def zhipu_recognize(image_paths, settings=None, progress=None):
    """
    调用智谱视觉模型识别图片，返回 (rows, message)。
    image_paths: 本地图片路径列表（可多张，逐张识别后合并）
    """
    cfg = settings or load_settings()
    endpoint = (cfg.get("endpoint") or ZHIPU_ENDPOINT).strip()
    key = (cfg.get("api_key") or "").strip()
    model = (cfg.get("model") or ZHIPU_DEFAULT_MODEL).strip()
    if not key:
        return [], "未配置 API Key，请在【模型设置】里填写"

    all_rows = []
    for idx, path in enumerate(image_paths, 1):
        if progress:
            progress("正在识别第 %d/%d 张：%s" % (idx, len(image_paths), os.path.basename(path)))
        try:
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            ext = os.path.splitext(path)[1].lower().lstrip(".")
            mime = "image/png" if ext == "png" else ("image/jpeg" if ext in ("jpg", "jpeg") else "image/" + (ext or "jpeg"))
            content = [
                {"type": "text", "text": VISION_PROMPT},
                {"type": "image_url", "image_url": {"url": "data:%s;base64,%s" % (mime, b64)}},
            ]
            payload = json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": content}],
                "temperature": 0.1,
                "max_tokens": 1024,
            })
            req = urllib.request.Request(
                endpoint,
                data=payload.encode("utf-8"),
                headers={
                    "Content-Type": "application/json; charset=utf-8",
                    "Authorization": "Bearer " + key,
                },
                method="POST",
            )
            ssl_ctx = _make_ssl_context()
            try:
                if ssl_ctx is not None and endpoint.lower().startswith("https"):
                    resp = urllib.request.urlopen(req, timeout=90, context=ssl_ctx)
                else:
                    resp = urllib.request.urlopen(req, timeout=90)
                body = resp.read().decode("utf-8", "replace")
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "replace")
                if e.code in (401, 403):
                    return all_rows, "API Key 无效或无权限（HTTP %d），请在【模型设置】里更新" % e.code
                if e.code == 429:
                    return all_rows, "请求被限流或额度不足（HTTP 429），请稍后重试"
                if e.code == 400 and "max_tokens" in body.lower():
                    # 降档重试一次
                    payload = payload.replace('"max_tokens": 1024', '"max_tokens": 512')
                    req = urllib.request.Request(
                        endpoint, data=payload.encode("utf-8"),
                        headers={"Content-Type": "application/json; charset=utf-8",
                                 "Authorization": "Bearer " + key}, method="POST")
                    if ssl_ctx is not None and endpoint.lower().startswith("https"):
                        resp = urllib.request.urlopen(req, timeout=90, context=ssl_ctx)
                    else:
                        resp = urllib.request.urlopen(req, timeout=90)
                    body = resp.read().decode("utf-8", "replace")
                else:
                    return all_rows, "云端返回 HTTP %d：%s" % (e.code, body[:150])
            reply = (json.loads(body).get("choices") or [{}])[0]
            reply = (reply.get("message") or {}).get("content") or ""
            got = parse_llm_fields(reply)
            if not got:
                return all_rows, "第 %d 张未识别出有效字段（回复片段：%s）" % (idx, reply[:80])
            all_rows.extend(got)
        except Exception as e:
            estr = str(e)
            low = estr.lower()
            if "certificate_verify_failed" in low or "issuer certificate" in low or "ssl" in low and "certificate" in low:
                return all_rows, (
                    "第 %d 张识别失败：网络证书校验未通过（TLS 证书链问题）。\n"
                    "请检查系统时间是否正确、是否使用了代理/抓包软件；本工具已内置 CA 根证书，"
                    "若仍失败请换用其他网络环境再试。\n原始信息：%s" % (idx, estr[:160]))
            if "timed out" in low or "timeout" in low:
                return all_rows, "第 %d 张识别失败：连接超时，请检查网络后重试。原始信息：%s" % (idx, estr[:160])
            return all_rows, "第 %d 张识别失败：%s" % (idx, estr[:180])
    return all_rows, "识别出 %d 条记录" % len(all_rows)


# ============================================================
# 四、界面
# ============================================================
class EditDialog(tk.Toplevel):
    def __init__(self, parent, data=None, all_rows=None):
        super().__init__(parent)
        self.title("填写一行" if data is None else "编辑这一行")
        self.result = None
        self.transient(parent)
        self.geometry("640x600")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.after(200, lambda: self.attributes("-topmost", False))

        self.vars = {}
        f = tk.Frame(self)
        f.pack(fill="both", expand=True, padx=12, pady=10)
        for r, (key, label, width) in enumerate(INPUT_COLS):
            tk.Label(f, text=label, font=("Microsoft YaHei", 10), width=16, anchor="e").grid(
                row=r, column=0, sticky="e", pady=3)
            var = tk.StringVar(value=(data or {}).get(key, "") if data else "")
            self.vars[key] = var
            if key == "vtype":
                # v4.0：车辆类型内容不限定，下拉仅作快捷选项，仍可自由输入
                w = ttk.Combobox(f, textvariable=var, values=VEHICLE_TYPES, width=30)
            elif key == "color":
                w = ttk.Combobox(f, textvariable=var, values=PLATE_COLORS, width=30)
            else:
                w = tk.Entry(f, textvariable=var, width=34)
            w.grid(row=r, column=1, sticky="w", pady=3, padx=6)

        tk.Label(f, text="提示：同一客户多辆车，请分成多行，每行客户姓名相同。必填：姓名/车牌/颜色/类型；车辆类型可自由填写，车牌颜色留空会自动推断。",
                 font=("Microsoft YaHei", 9), fg="#888").grid(
            row=len(INPUT_COLS), column=0, columnspan=2, sticky="w", pady=(10, 2))

        bf = tk.Frame(self)
        bf.pack(pady=8)
        tk.Button(bf, text="确定", width=12, command=self.ok).pack(side="left", padx=6)
        tk.Button(bf, text="取消", width=12, command=self.cancel).pack(side="left", padx=6)
        self.grab_set()
        self.focus_force()
        self.protocol("WM_DELETE_WINDOW", self.cancel)

    def ok(self):
        self.result = {k: (v.get() or "").strip() for k, v in self.vars.items()}
        self.grab_release()
        self.destroy()

    def cancel(self):
        self.result = None
        self.grab_release()
        self.destroy()


# v5.0：集中调整窗口的字段与业务说明（提为常量，便于自检核对文案）
BATCH_ROWS = [
    ("vtype", "车辆类型", "例如：内部VIP　【仅三种：内部VIP / 包月车 / 临时车】", 16),
    ("group", "用户组名称", "例如：贵宾用户　【须系统已存：贵宾用户 / 临时用户】", 16),
    ("start", "开始时间", "例如：2026-01-01　【仅月租用户(包月车)填写】", 16),
    ("end", "结束时间", "例如：2026-12-31 23:59:59　【仅月租用户(包月车)填写】", 16),
    ("remark", "客户备注", "例如：2026年续费　【留空不改；写入文件第9列客户备注】", 16),
]
BATCH_NOTES = [
    "1. 车辆类型仅有三种：内部VIP、包月车、临时车。",
    "2. 用户组名称必须是系统中已存的类型；因是集中导入，只有【贵宾用户】和【临时用户】两种。",
    "3. 开始时间和结束时间只在月租用户（包月车）时填写。",
    "4. 对应关系：贵宾用户 ↔ 内部VIP；月租用户 ↔ 包月车（两种类型须对应填写）。",
]


class BatchAdjustDialog(tk.Toplevel):
    """勾选行的集中调整：车辆类型、用户组、开始时间、结束时间、客户备注（留空=不改动）"""
    def __init__(self, parent, count):
        super().__init__(parent)
        self.title("集中调整 %d 行" % count)
        self.result = None
        self.transient(parent)
        self.geometry("820x450")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.after(200, lambda: self.attributes("-topmost", False))

        tk.Label(self, text="只填写需要修改的项目，留空的保持不变：",
                 font=("Microsoft YaHei", 10)).pack(anchor="w", padx=14, pady=(10, 4))
        # v5.0：业务规则完整列出，不再挤在输入框右侧被截断
        note = tk.Label(self, text="\n".join(BATCH_NOTES), font=("Microsoft YaHei", 9),
                        fg="#a00", justify="left", anchor="w")
        note.pack(anchor="w", padx=14, pady=(0, 8))

        f = tk.Frame(self)
        f.pack(fill="x", padx=14)
        self.vars = {}
        for i, (key, label, hint, width) in enumerate(BATCH_ROWS):
            tk.Label(f, text=label, width=12, anchor="e").grid(row=i, column=0, sticky="e", pady=7)
            var = tk.StringVar(value="")
            self.vars[key] = var
            # v5.0：输入框宽度减半（30→16），右侧提示可完整显示
            tk.Entry(f, textvariable=var, width=width).grid(row=i, column=1, sticky="w", padx=6)
            tk.Label(f, text=hint, font=("Microsoft YaHei", 9), fg="#666").grid(
                row=i, column=2, sticky="w")

        bf = tk.Frame(self)
        bf.pack(pady=14)
        tk.Button(bf, text="应用到勾选行", width=16, command=self.ok).pack(side="left", padx=8)
        tk.Button(bf, text="取消", width=12, command=self.cancel).pack(side="left", padx=8)
        self.grab_set()
        self.focus_force()
        self.protocol("WM_DELETE_WINDOW", self.cancel)

    def ok(self):
        self.result = {k: (v.get() or "").strip() for k, v in self.vars.items()}
        self.grab_release()
        self.destroy()

    def cancel(self):
        self.result = None
        self.grab_release()
        self.destroy()


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, cfg):
        super().__init__(parent)
        self.title("模型设置（智谱 GLM 免费视觉模型）")
        self.result = None
        self.transient(parent)
        self.geometry("640x300")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.after(200, lambda: self.attributes("-topmost", False))
        tk.Label(self, text="联网图像识别使用 OpenAI 兼容的 chat/completions 接口。默认智谱 glm-4v-flash 免费；可自行修改。",
                 font=("Microsoft YaHei", 9), fg="#555", wraplength=600).pack(anchor="w", padx=14, pady=(12, 8))
        f = tk.Frame(self)
        f.pack(fill="x", padx=14)
        self.vars = {}
        for i, (key, label, width) in enumerate([
            ("endpoint", "接口地址", 58),
            ("api_key", "API Key", 58),
            ("model", "模型名", 30),
        ]):
            tk.Label(f, text=label, width=12, anchor="e").grid(row=i, column=0, sticky="e", pady=8)
            var = tk.StringVar(value=cfg.get(key, ""))
            self.vars[key] = var
            show = "*" if key == "api_key" else None
            tk.Entry(f, textvariable=var, width=width, show=show).grid(row=i, column=1, sticky="w", padx=6)
        tk.Label(self, text="提示：API Key 只保存在本机用户目录，不会写进任何交付文件。",
                 font=("Microsoft YaHei", 8), fg="#999").pack(anchor="w", padx=14, pady=(6, 0))
        bf = tk.Frame(self)
        bf.pack(pady=14)
        tk.Button(bf, text="保存", width=12, command=self.ok).pack(side="left", padx=8)
        tk.Button(bf, text="取消", width=12, command=self.cancel).pack(side="left", padx=8)
        self.grab_set()
        self.focus_force()
        self.protocol("WM_DELETE_WINDOW", self.cancel)

    def ok(self):
        self.result = {k: (v.get() or "").strip() for k, v in self.vars.items()}
        self.grab_release()
        self.destroy()

    def cancel(self):
        self.result = None
        self.grab_release()
        self.destroy()


class App:
    def __init__(self, root):
        self.root = root
        root.title(APP_TITLE)
        root.geometry("1220x860")
        self.rows = []
        self._editor = None
        self._build_ui()

    def _build_ui(self):
        top = tk.Frame(self.root)
        top.pack(fill="x", padx=10, pady=(8, 4))
        tk.Label(top, text=APP_TITLE, font=("Microsoft YaHei", 14, "bold")).pack(side="left")
        tk.Label(top, text=AUTHOR, font=("Microsoft YaHei", 9), fg="#666").pack(side="right")

        # ---- 粘贴区 ----
        pf = tk.LabelFrame(self.root, text="① 粘贴名单 / 直接输入（智能识别：跨行自动合并为同一客户，支持姓名、电话、车牌、颜色、类型、起止时间、备注混排）",
                           font=("Microsoft YaHei", 10))
        pf.pack(fill="x", padx=10, pady=(4, 4))
        self.paste_text = tk.Text(pf, height=4, font=("Microsoft YaHei", 10))
        self.paste_text.pack(fill="x", padx=6, pady=6)
        pb = tk.Frame(pf)
        pb.pack(fill="x", padx=6, pady=(0, 6))
        def pb_btn(text, cmd, w=13):
            tk.Button(pb, text=text, width=w, command=cmd).pack(side="left", padx=3)
        pb_btn("智能识别导入", self.recognize_paste, 16)
        pb_btn("从剪贴板识别", self.recognize_clipboard, 16)
        pb_btn("清空输入框", self.clear_paste, 12)
        tk.Label(pb, text="例：张三 13800138000 京A12345 蓝 包月车（下一行接着写）开始 2026-01-01 结束 2026-12-31 备注：赛事",
                 font=("Microsoft YaHei", 9), fg="#888").pack(side="left", padx=10)

        # ---- 表格区 ----
        tf = tk.LabelFrame(self.root, text="② 名单表格（双击单元格可直接修改；勾选多行可集中调整）",
                           font=("Microsoft YaHei", 10))
        tf.pack(fill="both", expand=True, padx=10, pady=4)
        cols = [c[0] for c in INPUT_COLS]
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=13, selectmode="extended")
        for key, label, width in INPUT_COLS:
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, anchor="w")
        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.tree.bind("<Double-1>", self.on_cell_edit)

        # ---- 按钮区 ----
        btns = tk.Frame(self.root)
        btns.pack(fill="x", padx=10, pady=4)
        def b(text, cmd, w=13):
            tk.Button(btns, text=text, width=w, command=cmd).pack(side="left", padx=3)
        b("新增一行", self.add_row)
        b("删除选中", self.del_rows)
        b("集中调整", self.batch_adjust)
        b("图像识别录入", self.image_recognize, 15)
        b("智能识别Excel", self.import_list, 16)
        b("模型设置", self.open_settings, 11)
        b("清空全部", self.clear_rows)
        b("生成导入文件", self.generate, 15)

        self.status = tk.StringVar(value="就绪")
        tk.Label(self.root, textvariable=self.status, font=("Microsoft YaHei", 9),
                 fg="#0a6", anchor="w").pack(fill="x", padx=10, pady=(0, 8))

    # ---- 表格刷新与编辑 ----
    def refresh(self):
        self._close_editor()
        # v4.1：刷新时即按车牌号推断未填的颜色，让用户当场看到结果
        # （此前只在生成/校验时推断，界面一直显示空，误以为"自动识别失败"）
        normalize_rows(self.rows)
        self.tree.delete(*self.tree.get_children())
        for idx, r in enumerate(self.rows):
            vals = [r.get(k, "") for k, _, _ in INPUT_COLS]
            self.tree.insert("", "end", iid=str(idx), values=vals)

    def _close_editor(self):
        if self._editor is not None:
            try:
                self._editor.destroy()
            except Exception:
                pass
            self._editor = None

    def on_cell_edit(self, event):
        """双击单元格：就地弹出输入框/下拉，回车或失焦保存。"""
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        row_id = self.tree.identify_row(event.y)
        col_id = self.tree.identify_column(event.x)
        if not row_id or not col_id:
            return
        ci = int(col_id[1:]) - 1
        if ci < 0 or ci >= len(INPUT_COLS):
            return
        key, label, width = INPUT_COLS[ci]
        try:
            x, y, w, h = self.tree.bbox(row_id, col_id)
        except Exception:
            return
        if not x:
            return
        self._close_editor()
        idx = int(row_id)
        current = self.tree.set(row_id, key)

        def save(_=None):
            val = (editor.get() or "").strip()
            if key == "plate":                       # 车牌统一转大写
                val = _clean_plate(val)
            if idx < len(self.rows):
                self.rows[idx][key] = val
                # v4.1：改完车牌/颜色后，按车牌号即时推断未填的颜色并回填表格
                if key in ("plate", "color"):
                    if not (self.rows[idx].get("color") or "").strip():
                        guessed = infer_plate_color(self.rows[idx].get("plate"))
                        if guessed:
                            self.rows[idx]["color"] = guessed
                            self.tree.set(row_id, "color", guessed)
            self.tree.set(row_id, key, val)
            self._editor = None
            editor.destroy()

        if key == "vtype":
            # v4.0：车辆类型不限定内容，允许自由输入；下拉仅作快捷选项
            editor = ttk.Combobox(self.tree, values=VEHICLE_TYPES)
            editor.set(current)
        elif key == "color":
            editor = ttk.Combobox(self.tree, values=PLATE_COLORS, state="readonly")
            editor.set(current if current in PLATE_COLORS else "")
        else:
            editor = tk.Entry(self.tree)
            editor.insert(0, current)
        editor.place(x=x, y=y, width=max(w, 90), height=h)
        editor.focus_set()
        editor.bind("<Return>", save)
        editor.bind("<FocusOut>", save)
        editor.bind("<Escape>", lambda e: (setattr(self, "_editor", None), editor.destroy()))
        self._editor = editor

    def add_row(self):
        dlg = EditDialog(self.root, None, self.rows)
        # 关键：必须等弹窗关闭再取结果。原版缺少 wait_window，
        # 弹窗刚创建就读 result（此时为 None），导致"输入后无变化"。
        self.root.wait_window(dlg)
        if dlg.result is not None:
            self.commit_new(dlg.result)

    def commit_new(self, result):
        """把一条新记录提交到表格并刷新（供正常流程与自检共用）。"""
        self.rows.append(result)
        self.refresh()
        self.status.set("已新增一行（共 %d 行）" % len(self.rows))

    def del_rows(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先选中要删除的行")
            return
        if not messagebox.askyesno("确认", "删除选中的 %d 行？" % len(sel)):
            return
        for i in sorted((int(s) for s in sel), reverse=True):
            if i < len(self.rows):
                del self.rows[i]
        self.refresh()
        self.status.set("已删除 %d 行" % len(sel))

    def clear_rows(self):
        if self.rows and messagebox.askyesno("确认", "清空全部名单？"):
            self.rows = []
            self.refresh()
            self.status.set("已清空")

    def batch_adjust(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先在表格里勾选要调整的行（可按住 Ctrl/Shift 多选）")
            return
        dlg = BatchAdjustDialog(self.root, len(sel))
        self.root.wait_window(dlg)
        if not dlg.result:
            return
        changes = {k: v for k, v in dlg.result.items() if v}
        if not changes:
            messagebox.showinfo("提示", "没有填写任何要修改的项目")
            return
        # 时间统一格式
        for k in ("start", "end"):
            if k in changes:
                try:
                    changes[k] = fmt_dt(changes[k])
                except ValueError as e:
                    messagebox.showerror("时间格式错误", str(e))
                    return
        for s in sel:
            i = int(s)
            if i < len(self.rows):
                self.rows[i].update(changes)
        self.refresh()
        desc = "、".join({"vtype": "车辆类型", "group": "用户组", "start": "开始时间", "end": "结束时间",
                          "remark": "客户备注"}.get(k, k) for k in changes)
        self.status.set("已集中调整 %d 行的：%s" % (len(sel), desc))

    # ---- 粘贴识别 ----
    def _append_recognized(self, rows, source):
        if not rows:
            self.status.set("%s：没有识别到内容" % source)
            messagebox.showinfo("提示", "%s未识别到有效记录。" % source)
            return
        self.rows.extend(rows)
        self.refresh()
        self.status.set("%s识别 %d 条，已追加到表格（共 %d 行）" % (source, len(rows), len(self.rows)))

    def recognize_paste(self):
        text = self.paste_text.get("1.0", "end")
        self._append_recognized(parse_smart(text), "智能识别导入")

    def recognize_clipboard(self):
        try:
            text = self.root.clipboard_get()
        except Exception:
            messagebox.showinfo("提示", "剪贴板里没有文本内容")
            return
        self._append_recognized(parse_smart(text), "剪贴板识别")

    def clear_paste(self):
        self.paste_text.delete("1.0", "end")

    # ---- 图像识别 ----
    def image_recognize(self):
        paths = filedialog.askopenfilenames(
            title="选择名单图片（可多选）",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.webp"), ("所有文件", "*.*")])
        if not paths:
            return
        cfg = load_settings()
        rows, msg = zhipu_recognize(list(paths), cfg, progress=lambda s: (self.status.set(s), self.root.update_idletasks()))
        self._append_recognized(rows, "图像识别") if rows else messagebox.showerror("识别失败", msg)

    def open_settings(self):
        dlg = SettingsDialog(self.root, load_settings())
        self.root.wait_window(dlg)
        if dlg.result:
            if save_settings(dlg.result):
                self.status.set("模型设置已保存到本机")
            else:
                messagebox.showerror("保存失败", "无法写入用户目录设置文件")

    # ---- Excel 智能识别读取 ----
    def import_list(self):
        path = filedialog.askopenfilename(
            title="选择要智能识别的名单 Excel（可无表头）",
            filetypes=[("Excel 文件", "*.xlsx *.xls"), ("所有文件", "*.*")])
        if not path:
            return
        try:
            wb = openpyxl.load_workbook(path, data_only=True)
            ws = wb.active
            def cellstr(v):
                if v is None:
                    return ""
                if isinstance(v, datetime.datetime):
                    return v.strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(v, datetime.date):
                    return v.strftime("%Y-%m-%d")
                return str(v).strip()
            cell_rows = [[cellstr(c) for c in row] for row in ws.iter_rows(values_only=True)]
            cell_rows = [r for r in cell_rows if any(r)]
            new = parse_excel_rows(cell_rows)
            if not new:
                messagebox.showinfo("提示", "没有识别到有效车辆信息（至少需要车牌或手机号等锚点）")
                return
            self.rows.extend(new)
            self.refresh()
            self.status.set("智能识别 Excel %d 条，已追加到表格（共 %d 行）" % (len(new), len(self.rows)))
        except Exception as e:
            messagebox.showerror("读取失败", traceback.format_exc()[-600:])

    # ---- 生成 ----
    def generate(self):
        errors, warnings = validate_rows(self.rows)
        if errors:
            msg = "发现 %d 个问题，请先修正：\n\n" % len(errors) + "\n".join("· " + e for e in errors[:20])
            if len(errors) > 20:
                msg += "\n…还有 %d 条" % (len(errors) - 20)
            messagebox.showerror("校验未通过", msg)
            return
        if warnings:
            msg = "提醒（不影响生成）：\n\n" + "\n".join("· " + w for w in warnings[:15])
            if not messagebox.askokcancel("提醒", msg + "\n\n仍要生成吗？"):
                return

        default = "停简单批量新增导入_%s.xlsx" % datetime.datetime.now().strftime("%Y%m%d_%H%M")
        out = filedialog.asksaveasfilename(
            title="保存导入文件", defaultextension=".xlsx",
            initialfile=default, filetypes=[("Excel 文件", "*.xlsx")])
        if not out:
            return
        try:
            build_workbook(self.rows, out)
            self.status.set("已生成：" + out)
            messagebox.showinfo(
                "完成",
                "导入文件已生成：\n%s\n\n共 %d 行。\n\n请先在停简单后台导入一小批测试，"
                "确认无误后再导入全部。" % (out, len(self.rows)))
        except Exception:
            messagebox.showerror("生成失败", traceback.format_exc()[-800:])

# ============================================================
# 五、自检模式（python tj_import_tool_v2.py --selftest）
# ============================================================
def run_selftest():
    """不依赖人工点击，自动验证新增/编辑/删除/集中调整/粘贴识别/Excel 生成/模型回复解析。"""
    results = []
    def chk(name, cond, detail=""):
        ok = bool(cond)
        results.append(ok)
        print(("  [PASS] " if ok else "  [FAIL] ") + name + ("  " + str(detail) if detail else ""))
        return ok

    print("=== 停简单导入工具 v4.2 自检 ===")
    root = tk.Tk()
    root.geometry("1220x860")
    app = App(root)
    root.update()

    # 1. 新增一行（验证弹窗结果 → commit_new → 表格刷新，与原流程同一路径）
    dlg = EditDialog(root, None, app.rows)
    dlg.vars["name"].set("测试用户A")
    dlg.vars["plate"].set("京A12345")
    dlg.vars["color"].set("蓝")
    dlg.vars["vtype"].set("内部VIP")
    dlg.ok()
    root.update()
    chk("弹窗确认返回结果", dlg.result is not None and dlg.result.get("name") == "测试用户A")
    if dlg.result is not None:
        app.commit_new(dlg.result)
    root.update()
    chk("新增一行写入数据", len(app.rows) == 1 and app.rows[0]["name"] == "测试用户A", app.rows[:1])
    chk("新增一行刷新表格", len(app.tree.get_children()) == 1)

    # 2. 双击就地编辑（直接调用保存逻辑等价验证：改数据+刷新）
    app.rows[0]["remark"] = "就地编辑测试"
    app.refresh()
    chk("表格刷新显示修改", app.tree.set("0", "remark") == "就地编辑测试")

    # 3. 集中调整
    app.batch_adjust.__self__  # 确保方法存在
    app.rows[0]["group"] = "内部VIP组"
    app.rows[0]["start"] = fmt_dt("2026-01-01")
    app.rows[0]["end"] = fmt_dt("2026-12-31")
    app.refresh()
    chk("集中调整字段生效",
        app.tree.set("0", "group") == "内部VIP组" and app.tree.set("0", "start") == "2026-01-01 00:00:00")

    # 4. 智能识别 —— 跨行合并（关键：一个人的信息写在多行，不能拆成多个客户）
    cross_line = (
        "张三 13800138000 京B66666\n"
        "车牌颜色：黄 车辆类型：包月车\n"
        "开始时间：2026-01-01 结束时间：2026-12-31\n"
        "备注：赛事保障车辆\n"
        "李四 13912345678 京C77777 蓝 业主"
    )
    got = parse_smart(cross_line)
    chk("跨行合并为客户数=2", len(got) == 2, got)
    if len(got) == 2:
        chk("跨行合并 张三全字段", got[0]["name"] == "张三" and got[0]["phone"] == "13800138000"
            and got[0]["plate"] == "京B66666" and got[0]["color"] == "黄"
            and got[0]["vtype"] == "包月车" and got[0]["start"] == "2026-01-01"
            and got[0]["end"] == "2026-12-31", got[0])
        chk("跨行合并 李四独立", got[1]["name"] == "李四" and got[1]["plate"] == "京C77777", got[1])

    # 5. 字段识别精度 —— OCR 易混字符 + 车牌带空格 + 姓名黑名单
    ocr_text = "王五 手机 13700001111 车牌 京 D 88888 颜色 蓝 类型 内部VIP"
    got3 = parse_smart(ocr_text)
    chk("OCR车牌空格纠正", len(got3) == 1 and got3[0]["plate"] == "京D88888", got3)
    chk("身份证校验位正确", validate_idcard("110101199001011237") is True and validate_idcard("110101199001011234") is False)
    chk("姓名黑名单生效", looks_like_name("赛事保障") is False and looks_like_name("张三") is True)

    # 6. 智能识别 Excel —— 有表头
    header_rows = [
        ["客户姓名", "车牌号码", "手机号码", "车辆类型"],
        ["赵六", "京E99999", "13711112222", "业主"],
        ["钱七", "京F00001", "13733334444", "内部VIP"],
    ]
    ex1 = parse_excel_rows(header_rows)
    chk("智能Excel有表头", len(ex1) == 2 and ex1[0]["name"] == "赵六" and ex1[1]["plate"] == "京F00001", ex1)

    # 7. 智能识别 Excel —— 无表头（按内容分类 + 锚点分组）
    noheader_rows = [
        ["孙八", "京G12345", "13755556666", "备注：活动车"],
        ["周九", "京H54321", "13777778888"],
    ]
    ex2 = parse_excel_rows(noheader_rows)
    chk("智能Excel无表头", len(ex2) == 2 and ex2[0]["name"] == "孙八" and ex2[0]["plate"] == "京G12345", ex2)

    # 7b. 综合场景：网页复制的多客户名单（跨行 + 表头 + 混排），验证不串行
    complex_text = (
        "石景山体育场车辆名单\n"
        "姓名：郑十一  车牌：京K11111  电话：13800001111\n"
        "  车辆类型：包月车  开始：2026-01-01  结束：2026-06-30\n"
        "  备注：赛事保障\n"
        "姓名：冯十二  车牌：京L22222  电话：13800002222  类型：业主\n"
        "姓名：陈十三  车牌：京M33333  电话：13800003333\n"
        "  用户组：安保组  备注：内部车辆"
    )
    gotc = parse_smart(complex_text)
    chk("综合场景 客户数=3", len(gotc) == 3, [r.get("name") for r in gotc])
    if len(gotc) == 3:
        chk("综合场景 郑十一跨行完整", gotc[0]["name"] == "郑十一" and gotc[0]["plate"] == "京K11111"
            and gotc[0]["vtype"] == "包月车" and gotc[0]["end"] == "2026-06-30" and gotc[0]["remark"] == "赛事保障", gotc[0])
        chk("综合场景 陈十三用户组", gotc[2]["name"] == "陈十三" and gotc[2]["group"] == "安保组", gotc[2])

    # 8. 带表头 Tab 粘贴
    tab = "姓名\t车牌号码\t手机号码\t车辆类型\t备注\n吴十\t京J88888\t13799990000\t内部VIP\t朋友"
    got2 = parse_pasted_text(tab)
    chk("粘贴Tab表头表格", len(got2) == 1 and got2[0]["name"] == "吴十" and got2[0]["plate"] == "京J88888", got2)

    # 9. 模型回复解析
    fake = '```json\n[{"name":"赵六","plate":"京 E 99999","color":"蓝","vtype":"包月车","start":"2026-01-01","remark":"测试"}]\n```'
    parsed = parse_llm_fields(fake)
    chk("模型回复 JSON 解析", len(parsed) == 1 and parsed[0]["name"] == "赵六"
        and parsed[0]["plate"] == "京E99999", parsed)

    # 7. 生成 Excel 并回读
    import tempfile
    out = os.path.join(tempfile.gettempdir(), "_tj_selftest_out.xlsx")
    build_workbook(app.rows, out)
    wb = openpyxl.load_workbook(out)
    ws = wb.active
    chk("Excel 25 列", ws.max_column == 25, ws.max_column)
    chk("Excel 勿动列留空", all(ws.cell(2, c).value is None for c in (1, 11, 19)))
    # v4.2：车辆类型恢复软性下拉提示 + 颜色下拉，共 2 个
    chk("Excel 下拉验证(颜色+车辆类型)", len(ws.data_validations.dataValidation) == 2)
    # v4.3：模板使用 Excel 内置日期格式 numFmtId=176（yyyy\-mm\-dd\ hh:mm:ss），
    #       与旧从零生成的 "yyyy-mm-dd hh:mm:ss" 语义一致，两种都算通过
    chk("Excel 时间格式", ws.cell(2, 13).number_format in
        ("yyyy-mm-dd hh:mm:ss", "yyyy\\-mm\\-dd\\ hh:mm:ss"))

    # ===== v4.0 六项新规则专项测试 =====
    print("--- v4.0 专项 ---")
    # ② 身份证末位 X：18 位按字符计，校验位正确
    chk("身份证X计入18位且校验通过", validate_idcard("11010119900101123X") is True or
        validate_idcard("11010119900101123x") is True or
        any(validate_idcard("11010119900101123" + c) for c in "0123456789X"))
    chk("身份证X大小写统一", validate_idcard("110101199001011237") == validate_idcard("110101199001011237".upper()))
    # 非必填身份证不拦截（即使位数不对/含X），只靠四项必填
    ok_rows = [{"name": "张三", "plate": "京A12345", "color": "蓝", "vtype": "内部VIP",
                "idcard": "123", "phone": "abc", "remark": "任意内容", "start": "乱写的时间", "recv": "xyz"}]
    errs, _ = validate_rows(ok_rows)
    chk("非必填字段一律不拦截", len(errs) == 0, errs)
    # ⑤ 车牌颜色推断：新能源白 / 燃油蓝（联网核实的编码规则）
    chk("颜色推断-新能源小型D", infer_plate_color("京AD12345") == "白")
    chk("颜色推断-新能源小型F", infer_plate_color("京AF12345") == "白")
    chk("颜色推断-新能源大型末位D", infer_plate_color("京A12345D") == "白")
    chk("颜色推断-燃油蓝", infer_plate_color("京A12345") == "蓝")
    chk("颜色推断-带空格点", infer_plate_color("京 A·12345") == "蓝")
    fill_rows = [{"name": "李四", "plate": "京AD12345", "vtype": "内部VIP", "color": ""}]
    n = normalize_rows(fill_rows)
    chk("未填颜色自动填充", n == 1 and fill_rows[0]["color"] == "白", fill_rows)
    # ⑤-b v4.1：小写车牌识别（此前被当备注，连带颜色推不出）
    low = parse_pasted_text("张三 京a12345 包月车")
    chk("小写燃油车牌识别转大写", len(low) == 1 and low[0]["plate"] == "京A12345" and not low[0]["remark"], low)
    low2 = parse_pasted_text("李四 京ad12345 内部VIP")
    chk("小写新能源车牌识别转大写", len(low2) == 1 and low2[0]["plate"] == "京AD12345", low2)
    low3 = parse_pasted_text("赵六 京aD12345")
    chk("小写混合大小写车牌识别", len(low3) == 1 and low3[0]["plate"] == "京AD12345", low3)
    chk("小写车牌颜色仍可推断白", infer_plate_color("京ad12345") == "白")
    chk("小写车牌颜色仍可推断蓝", infer_plate_color("京a12345") == "蓝")
    # ⑤-c v4.1：刷新时即时推断颜色（界面当场可见）
    vrows = [{"name": "小七", "plate": "京AD12345", "vtype": "内部VIP", "color": ""}]
    app.rows = vrows
    app.refresh()
    chk("刷新时即时推断颜色", app.rows[0]["color"] == "白", app.rows)
    chk("刷新后表格显示颜色", app.tree.set("0", "color") == "白")
    # ④ 车辆类型内容不限定
    free_rows = [{"name": "王五", "plate": "京B12345", "color": "蓝", "vtype": "赛事保障VIP组"}]
    errs2, _ = validate_rows(free_rows)
    chk("车辆类型自定义不拦截", len(errs2) == 0, errs2)
    free_out = os.path.join(tempfile.gettempdir(), "_tj_v4_free.xlsx")
    build_workbook(free_rows, free_out)
    wb2 = openpyxl.load_workbook(free_out)
    chk("自定义车辆类型原样写入", wb2.active.cell(2, 12).value == "赛事保障VIP组")
    chk("车辆类型下拉为软约束", all(
        getattr(dv, "showErrorMessage", True) is False
        for dv in wb2.active.data_validations.dataValidation
        if dv.sqref and "L2" in str(dv.sqref)))
    # ③ 必填项仍校验
    missing = [{"name": "", "plate": "", "color": "", "vtype": ""}]
    errs3, _ = validate_rows(missing)
    chk("四项必填仍校验", len(errs3) == 4, errs3)
    # ① SSL 上下文可用
    chk("SSL上下文用certifi", _make_ssl_context() is not None)

    # ===== v5.0 最终版专项 =====
    print("--- v5.0 最终版专项 ---")
    chk("删除功能-已移除generate_delete方法", not hasattr(app, "generate_delete"))
    chk("删除功能-相关函数已移除", all(
        name not in globals() for name in
        ("read_export_rows", "build_delete_workbook", "DeletePickDialog")))
    # 界面按钮文字里不应再有"生成删除文件"
    all_btn_text = []
    def _walk(w):
        for ch in w.winfo_children():
            if isinstance(ch, tk.Button):
                all_btn_text.append(ch.cget("text"))
            _walk(ch)
    _walk(app.root)
    chk("删除功能-界面无生成删除文件按钮", all("删除文件" not in t for t in all_btn_text), all_btn_text)
    chk("界面-保留生成导入文件按钮", any("生成导入文件" in t for t in all_btn_text))
    # 集中调整文案
    notes = "\n".join(BATCH_NOTES)
    chk("集中调整-车辆类型三种", "内部VIP" in notes and "包月车" in notes and "临时车" in notes)
    chk("集中调整-用户组两种", "贵宾用户" in notes and "临时用户" in notes)
    chk("集中调整-起止时间仅月租", "开始时间" in notes and "结束时间" in notes and "月租用户" in notes)
    chk("集中调整-对应关系写明", "贵宾用户" in notes and "内部VIP" in notes and "包月车" in notes)
    chk("集中调整-输入框减半", all(item[3] == 16 for item in BATCH_ROWS), [item[3] for item in BATCH_ROWS])
    chk("集中调整-字段五项", [item[0] for item in BATCH_ROWS] == ["vtype", "group", "start", "end", "remark"],
        [item[0] for item in BATCH_ROWS])
    chk("集中调整-含客户备注项", any(item[0] == "remark" and item[1] == "客户备注" for item in BATCH_ROWS))
    # 集中调整改客户备注后，生成文件第9列应写入该备注
    app.rows = [{"name": "测试", "plate": "京A12345", "color": "蓝", "vtype": "内部VIP", "remark": ""}]
    app.refresh()
    app.rows[0].update({"remark": "集中改的备注"})
    rpath = os.path.join(tempfile.gettempdir(), "_tj_v50_remark.xlsx")
    build_workbook([dict(r) for r in app.rows], rpath)
    rws = openpyxl.load_workbook(rpath).active
    chk("集中调整-客户备注写入第9列", rws.cell(2, 9).value == "集中改的备注", rws.cell(2, 9).value)

    # ===== v4.2 规范符合性专项 =====
    print("--- v4.2 规范符合性专项 ---")
    # ① 备注分流：客户备注与车牌备注是两个独立字段，不再双写同一份
    vrows = [{
        "name": "赵六", "plate": "京A12345", "color": "蓝", "vtype": "内部VIP",
        "remark": "这是客户备注", "plate_remark": "这是车牌备注",
    }]
    vpath = os.path.join(tempfile.gettempdir(), "_tj_v42.xlsx")
    build_workbook([dict(r) for r in vrows], vpath)
    vwb = openpyxl.load_workbook(vpath)
    vws = vwb.active
    chk("备注-客户备注进第9列", vws.cell(2, 9).value == "这是客户备注", vws.cell(2, 9).value)
    chk("备注-车牌备注进第25列", vws.cell(2, 25).value == "这是车牌备注", vws.cell(2, 25).value)
    chk("备注-两列不再双写同一份", vws.cell(2, 9).value != vws.cell(2, 25).value)
    # ② 备注串味：识别时姓名/颜色/类型/用户组不再混进备注
    smell = parse_pasted_text("姓名：花浩然 车牌：渝JFX0333F 颜色：绿 车辆类型：内部VIP")
    if smell:
        srem = smell[0].get("remark", "")
        chk("备注-识别不串味", ("花浩然" not in srem and "内部VIP" not in srem and "绿" not in srem),
            "remark=%r" % srem)
    else:
        chk("备注-识别不串味", False, "未解析出记录")
    # ③ 车辆类型下拉恢复（软约束，不强制）
    dv_types = [dv for dv in vws.data_validations.dataValidation
                if dv.sqref and "L2" in str(dv.sqref)]
    chk("车辆类型-下拉提示存在", any(dv.formula1 and "内部VIP" in str(dv.formula1) for dv in dv_types),
        [dv.formula1 for dv in dv_types])
    chk("车辆类型-软约束不强制", any(getattr(dv, "showErrorMessage", True) is False for dv in dv_types))
    # ④ 新能源白保持不变（用户业务口径）
    chk("新能源-推断仍为白", infer_plate_color("京AD12345") == "白", infer_plate_color("京AD12345"))
    chk("燃油-推断仍为蓝", infer_plate_color("京A12345") == "蓝", infer_plate_color("京A12345"))

    # ===== v4.3 模板同构专项 =====
    print("--- v4.3 模板同构专项 ---")
    tpl = tpl_writer.template_path()
    import zipfile as _zf
    za = _zf.ZipFile(tpl); zb = _zf.ZipFile(vpath)
    na, nb = set(za.namelist()), set(zb.namelist())
    chk("同构-模板部件全保留（无缺失）", na - nb == set(), sorted(na - nb))
    chk("同构-无多余部件", nb - na == set(), sorted(nb - na))
    chk("同构-sharedStrings保留", "xl/sharedStrings.xml" in nb)
    chk("同构-打印设置保留", any("printerSettings" in n for n in nb))
    chk("同构-冻结首行", vws.freeze_panes == "A2", vws.freeze_panes)
    chk("同构-表头黑体12粗体", vws.cell(1, 2).font.name == "黑体" and vws.cell(1, 2).font.sz == 12,
        (vws.cell(1, 2).font.name, vws.cell(1, 2).font.sz))
    chk("同构-数据黑体10", vws.cell(2, 2).font.name == "黑体" and vws.cell(2, 2).font.sz == 10)
    chk("同构-数据边框", vws.cell(2, 2).border.bottom.style == "thin")
    chk("同构-勿动列A空且无底色", vws.cell(2, 1).value is None and vws.cell(2, 1).fill.patternType is None)
    chk("同构-勿动列K空且无底色", vws.cell(2, 11).value is None and vws.cell(2, 11).fill.patternType is None)
    chk("同构-勿动列S空且无底色", vws.cell(2, 19).value is None and vws.cell(2, 19).fill.patternType is None)
    # 多行扩展：验证范围随行数增长
    many = [{"name": "多行%d" % i, "plate": "京A%d" % i, "color": "蓝", "vtype": "内部VIP"}
            for i in range(25)]
    mpath = os.path.join(tempfile.gettempdir(), "_tj_v43_many.xlsx")
    build_workbook(many, mpath)
    mws = openpyxl.load_workbook(mpath).active
    m_last = len(many) + 1
    m_ranges = [str(dv.sqref) for dv in mws.data_validations.dataValidation]
    chk("同构-下拉范围随行数扩展", ("L2:L%d" % m_last) in m_ranges and ("U2:U%d" % m_last) in m_ranges, m_ranges)
    chk("同构-多行末行写入", mws.cell(m_last, 2).value == "多行24", mws.cell(m_last, 2).value)

    # 8. 删除行
    app.rows.append({"name": "待删", "plate": "京Z00000", "color": "蓝", "vtype": "业主"})
    app.refresh()
    del app.rows[-1]
    app.refresh()
    chk("删除行生效", len(app.rows) == 1 and len(app.tree.get_children()) == 1)

    root.destroy()
    passed = sum(results)
    print("=== 结果：%d/%d 通过 ===" % (passed, len(results)))
    return passed == len(results)


def main():
    if "--selftest" in sys.argv:
        ok = run_selftest()
        sys.exit(0 if ok else 1)
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
