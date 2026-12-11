# 停简单 · 批量新增导入文件生成器（v5.1）

> 作者：散步的哈士奇，只为你最简单的需求而做！

把简单名单（客户 / 车牌 / 车辆类型 / 有效期等）转换成停简单后台可直接导入的 25 列 Excel 文件，自动遵守《客户导入导出规范》。Python + tkinter 桌面工具，绿色免安装。

## 源码说明

- `tj_import_tool.py` —— 主程序（界面、文本智能识别、校验、文件生成）
- `tpl_writer.py` —— 基于官方模板的 Excel 底层写入模块（保留模板同构结构）

源码已脱敏：内置 API Key 已替换为 `CHANGE_ME`，请在软件【模型设置】里填入自己的智图/智谱 API Key 后使用图片识别功能；不填也能正常用文本粘贴录入。

## 运行 / 构建

```bat
pip install openpyxl pillow
python tj_import_tool.py
```

打包 exe（可选）：

```bat
pyinstaller -F -w tj_import_tool.py --collect-data certifi
```

## 关于模板

`tpl_writer.py` 生成文件时以《停简单_用户导出导入模版.xlsx》为底本（保留 NPOI 底层结构，后台按此解析）。**出于数据合规考虑，官方模板未随源码上传**。源码运行时请把单位下发的空白模板放到本目录、命名为 `template_import.xlsx` 即可；打包好的 exe 已内置该模板，无需额外放置。

若后台模板字段有差异，请以单位下发的最新模板为准核对列名。

## 许可证

仅供个人学习研究使用，请遵守所在单位的数据管理制度与相关法律法规。
