# -*- coding: utf-8 -*-
"""
基于用户提供的《停简单_用户导出导入模版.xlsx》底层结构生成导入文件。
不新建工作簿，而是直接在模板的 zip/XML 上替换数据区，100% 保留：
  - sharedStrings.xml（NPOI 生成，后台按此解析）
  - printerSettings / custom.xml / theme / 样式定义
  - 黑体 10 号、边框、居中、冻结首行、列宽、下拉验证
仅替换 sheet1.xml 的 <sheetData> 数据行，并按需扩展 sharedStrings 与验证范围。
"""
import os
import sys
import re
import zipfile
import datetime
import html as _html
from xml.sax.saxutils import escape as _xesc

import openpyxl
from openpyxl.utils.datetime import to_excel

# 模板内各列的样式 id（来自模板 styles.xml / cellXfs）
S_PLAIN = 1      # 普通数据格：黑体10 + 细边框 + 居中
S_GREEN = 3      # 淡绿勿动列（导出用户用；新增时应改用 S_PLAIN）
S_DATE = 7       # 开始时间（日期格式）
S_DATE2 = 8      # 结束时间（日期格式）

# 25 列中"勿动"列（新增时必须空值 + 无背景色）
NO_TOUCH_COLS = (1, 11, 19)      # A 客户标识 / K 卡片号码 / S 车牌标识

# 日期列
DATE_COLS = (13, 14)             # M 开始时间 / N 结束时间


def template_path():
    """返回内置模板路径（兼容 PyInstaller 单文件）。"""
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(base, "template_import.xlsx")
    if not os.path.exists(p):
        raise FileNotFoundError("找不到内置模板：%s" % p)
    return p


def _col_letter(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _excel_serial(v):
    """把 datetime / 日期字符串转成 Excel 序列号数值文本。失败返回 None。"""
    if v is None or v == "":
        return None
    if isinstance(v, (datetime.datetime, datetime.date)):
        dt = v
    else:
        s = str(v).strip().replace("/", "-")
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
                    "%Y.%m.%d %H:%M:%S", "%Y.%m.%d", "%Y年%m月%d日"):
            try:
                dt = datetime.datetime.strptime(s, fmt)
                break
            except ValueError:
                continue
        else:
            return None
    if isinstance(dt, datetime.date) and not isinstance(dt, datetime.datetime):
        dt = datetime.datetime(dt.year, dt.month, dt.day)
    return repr(to_excel(dt))


def _load_shared(ss_xml):
    """解析 sharedStrings.xml，返回 (字符串列表, 值->索引映射)。"""
    items = re.findall(r"<si>(.*?)</si>", ss_xml, re.S)
    strings = []
    for it in items:
        texts = re.findall(r"<t[^>]*>(.*?)</t>", it, re.S)
        raw = "".join(texts)
        strings.append(_html.unescape(raw))
    idx = {s: i for i, s in enumerate(strings)}
    return strings, idx


def _build_shared(strings, count):
    """重新序列化 sharedStrings.xml。"""
    sis = "".join("<si><t>%s</t></si>" % _xesc(s) for s in strings)
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
            '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'count="%d" uniqueCount="%d">%s</sst>' % (count, len(strings), sis))


def _cell_xml(ref, style, value, strings, idx, is_date=False):
    """生成一个 <c> 单元格。字符串走 sharedStrings，数字/日期直接写 <v>。"""
    if value is None or value == "":
        return '<c r="%s" s="%d"/>' % (ref, style)
    if is_date:
        num = _excel_serial(value)
        if num is None:
            # 解析不了的日期按文本原样写入
            return _cell_xml(ref, style, str(value), strings, idx, False)
        return '<c r="%s" s="%d"><v>%s</v></c>' % (ref, style, num)
    # 数字（含金额）直接写数值，保持数字类型
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return '<c r="%s" s="%d"><v>%s</v></c>' % (ref, style, value)
    text = str(value)
    if text not in idx:
        idx[text] = len(strings)
        strings.append(text)
    return '<c r="%s" s="%d" t="s"><v>%d</v></c>' % (ref, style, idx[text])


def build_from_template(rows, out_path, template_file=None):
    """
    rows: list of dict，键与 v4.x 的 INPUT_COLS 内部 key 一致。
    按模板结构生成 out_path。
    """
    tpl = template_file or template_path()
    with zipfile.ZipFile(tpl, "r") as zin:
        parts = {n: zin.read(n) for n in zin.namelist()}
        infos = {n: zin.getinfo(n) for n in zin.namelist()}

    sheet = parts["xl/worksheets/sheet1.xml"].decode("utf-8")
    ss_xml = parts["xl/sharedStrings.xml"].decode("utf-8")
    strings, idx = _load_shared(ss_xml)

    # 保留表头行（row 1）原样
    m = re.search(r'(<row r="1"[^>]*>.*?</row>)', sheet, re.S)
    if not m:
        raise ValueError("模板中未找到表头行")
    header_row = m.group(1)

    # 构造数据行
    data_rows = []
    str_cell_count = 0
    for ri, r in enumerate(rows):
        rn = ri + 2
        cells = []
        for ci in range(1, 26):
            ref = "%s%d" % (_col_letter(ci), rn)
            if ci in NO_TOUCH_COLS:
                cells.append('<c r="%s" s="%d"/>' % (ref, S_PLAIN))
                continue
            val = None
            style = S_PLAIN
            is_date = False
            if ci == 2:   val = r.get("name")
            elif ci == 3: val = r.get("phone")
            elif ci == 4: val = r.get("idcard")
            elif ci == 7: val = r.get("dept")
            elif ci == 8: val = r.get("custno")
            elif ci == 9: val = r.get("remark")       # 客户备注
            elif ci == 10: val = r.get("group")
            elif ci == 12: val = r.get("vtype")
            elif ci == 13: val = r.get("start"); style = S_DATE; is_date = True
            elif ci == 14: val = r.get("end"); style = S_DATE2; is_date = True
            elif ci == 15:
                v = r.get("recv")
                val = _num(v)
            elif ci == 16:
                v = r.get("paid")
                val = _num(v)
            elif ci == 20: val = r.get("plate")
            elif ci == 21: val = r.get("color")
            elif ci == 25: val = r.get("plate_remark")  # 车牌备注
            before = len(strings)
            cell = _cell_xml(ref, style, val, strings, idx, is_date)
            cells.append(cell)
            if 't="s"' in cell:
                str_cell_count += 1
        data_rows.append(
            '<row r="%d" spans="1:25" x14ac:dyDescent="0.15">%s</row>'
            % (rn, "".join(cells))
        )

    last = max(2, len(rows) + 1)

    # 替换 sheetData
    new_sheetdata = "<sheetData>%s%s</sheetData>" % (header_row, "".join(data_rows))
    sheet = re.sub(r"<sheetData>.*?</sheetData>", new_sheetdata, sheet, count=1, flags=re.S)
    # 更新 dimension
    sheet = re.sub(r'<dimension ref="A1:Y\d+"/>', '<dimension ref="A1:Y%d"/>' % last,
                   sheet, count=1)
    # 扩展数据验证范围到实际数据行（不足 19 行时仍沿用模板的 L2:L19/U2:U19）
    dv_last = max(19, last)
    sheet = re.sub(r'sqref="L2:L\d+"', 'sqref="L2:L%d"' % dv_last, sheet)
    sheet = re.sub(r'sqref="U2:U\d+"', 'sqref="U2:U%d"' % dv_last, sheet)
    parts["xl/worksheets/sheet1.xml"] = sheet.encode("utf-8")

    # 重算 sharedStrings count：表头 25 个字符串单元格 + 数据区的字符串单元格
    parts["xl/sharedStrings.xml"] = _build_shared(strings, 25 + str_cell_count).encode("utf-8")

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for n, data in parts.items():
            zi = zipfile.ZipInfo(n, date_time=infos[n].date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = infos[n].external_attr
            zout.writestr(zi, data)
    return out_path


def _num(v):
    """金额：能转数字转数字，否则原样字符串。"""
    if v is None or v == "":
        return None
    s = str(v).strip()
    try:
        f = float(s)
        return int(f) if f.is_integer() else f
    except ValueError:
        return s


if __name__ == "__main__":
    rows = [{
        "name": "测试1", "plate": "京A12345", "color": "蓝", "vtype": "内部VIP",
        "group": "G1", "phone": "13800138000", "idcard": "",
        "start": "2026-01-01 08:00:00", "end": "2026-12-31 08:00:00",
        "recv": "100", "paid": "100", "dept": "", "custno": "",
        "remark": "客户备注", "plate_remark": "车牌备注",
    }]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_tpl_sample.xlsx")
    build_from_template(rows, out)
    import zipfile as zf
    za = zf.ZipFile(template_path()); zb = zf.ZipFile(out)
    print("TEMPLATE only:", sorted(set(za.namelist()) - set(zb.namelist())))
    print("GENERATED only:", sorted(set(zb.namelist()) - set(za.namelist())))
    ws = openpyxl.load_workbook(out).active
    print("freeze", ws.freeze_panes, "dv", [(str(d.sqref), d.formula1) for d in ws.data_validations.dataValidation])
    for addr in ["A1", "B1", "A2", "B2", "I2", "L2", "M2", "S2", "T2", "U2", "Y2"]:
        c = ws[addr]
        print(addr, repr(c.value), c.font.name, c.font.sz, c.border.bottom.style, c.fill.patternType)
