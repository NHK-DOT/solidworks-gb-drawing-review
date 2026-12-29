# SOLIDWORKS 中文工程图审图 Skill

在 Codex 等支持 Agent Skills 的工具中，按零件功能重排剖视与尺寸，保留 SOLIDWORKS 模型引用，复查导出的 PDF。只拿到 PDF 也能单独做版面检查。

[操作流程](SKILL.md) · [选图、标准索引和审图案例](references/plates.md) · [铨洲加工设计 Skill](https://github.com/NHK-DOT/solidworks-quanzhou-dfm)

## 直接请 AI 改图

打开 SOLIDWORKS 工程图并提供原版 PDF。安装后在有权限操作桌面的会话中输入以下指令。

```text
用 $solidworks-gb-drawing-review 重排当前法兰零件图。在新修订目录保存工程图和模型副本。
用轴向剖视表达台阶和孔深，端视表达孔组与相位，把键槽单独放大。
保留材料、配合、公差、表面处理与原模型。先列出冲突，不改尺寸文字去迁就模型。
从交付目录重开并重建，核对实际引用，导出矢量 PDF 和逐项变更记录。
```

只有 PDF 时可以这样问。

```text
用 $solidworks-gb-drawing-review 查这套 PDF。按页码列出剖视代号压字、
标题栏占位、模板默认倒角和公差疑点。放大核实每个候选，区分误报和真实问题。
```

## 安装

在 PowerShell 运行。已有同名技能可跳过克隆，保留本地修改。

```powershell
$skills = Join-Path $HOME ".codex/skills/solidworks-gb-drawing-review"
git clone https://github.com/NHK-DOT/solidworks-gb-drawing-review.git $skills
Set-Location $skills
python -m pip install -r requirements.txt
```

在新会话中输入 `$solidworks-gb-drawing-review`。建议 Python 3.10 以上。原生检查需要 Windows、pywin32 和已启动的 SOLIDWORKS 桌面版，实测版本为 2026。PDF 检查只需 Python 与 PyMuPDF。嘉立创 Ican、大国工匠均为可选模板来源。

## 不连接 AI 也能执行的检查

在仓库根目录运行。把示例 PDF 路径换成要检查的文件，每次使用新的报告路径。

```powershell
python -X utf8 scripts/audit_active.py --summary-only
python -X utf8 scripts/audit_active.py --out ./review/native.json
python -X utf8 scripts/audit_pdf.py ./drawings.pdf --out ./review/pdf --width 2000
```

| 入口 | 能检查什么 | 使用边界 |
|---|---|---|
| [原生工程图](scripts/audit_active.py) | 当前图各页的视图、引用路径、悬空注解、关联尺寸和公差类型 | 只读。不会打开文件、重建或保存。空引用也可能来自草图视图或轻化模型。线性值以米计，角度以弧度计。 |
| [PDF 初筛](scripts/audit_pdf.py) | 纸幅、字体、未解析属性、彩色文字与文本框重叠。输出 audit.json 和预览，宽度 0 可跳过预览 | 转曲的符号、剖面线和箭头仍需放大复核。扫描页会标记 manual_only。 |
| [技能工作流](SKILL.md) | 指导 AI 选择视图、关联标注、重开核查与交付 | 原生改图需要另有可用的 SOLIDWORKS 自动化能力。两份检查脚本均不自动改图。 |

**分享前先检查报告。** 原生详细报告含本机路径和模型尺寸，PDF 报告与预览也可能含图纸信息。原生脚本的 `--summary-only` 模式只输出计数。两个脚本均在本机运行，不主动上传文件。

## 如何判断改图是否有效

例如，管座的剖视标题压住总厚公差时，应同时检查剖切标记与剖视名称，将标题移出最外层尺寸线后重新导出。若只检查文字框，可能漏掉标题压住尺寸线的问题。图签的“共  张”与填入的页码则可能误报。详见[案例](references/plates.md)。

```powershell
python -m unittest discover -s tests -v
```

测试使用代码构造的文字页与模拟视图，不需要客户图纸。项目提供制图和审阅辅助，未覆盖正式国标审签与完整制造尺寸链。王静图集只引用公开样页链接。仓库不含第三方插件、字体、图集扫描件、国家标准全文或项目 CAD 文件。

## 许可

本仓库原创代码和说明采用 [MIT](LICENSE)。SOLIDWORKS、插件、字体、图书以及 PyMuPDF 等依赖按各自的许可使用。
