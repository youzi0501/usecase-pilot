"""Apply member B's V1.1 updates to the four shared six-piece DOCX files."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "六件套"
SHOTS = ROOT / "docs" / "截图"


def set_cn_font(run, name="Microsoft YaHei", size=None, bold=None, color=None):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def shade(cell, color):
    props = cell._tc.get_or_add_tcPr()
    fill = props.find(qn("w:shd"))
    if fill is None:
        fill = OxmlElement("w:shd")
        props.append(fill)
    fill.set(qn("w:fill"), color)


def style_table(table):
    try:
        table.style = "Table Grid"
    except KeyError:
        # Some older WPS-generated templates do not contain Word's built-in
        # Table Grid style, so add equivalent borders directly.
        properties = table._tbl.tblPr
        borders = properties.find(qn("w:tblBorders"))
        if borders is None:
            borders = OxmlElement("w:tblBorders")
            properties.append(borders)
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            border = borders.find(qn(f"w:{edge}"))
            if border is None:
                border = OxmlElement(f"w:{edge}")
                borders.append(border)
            border.set(qn("w:val"), "single")
            border.set(qn("w:sz"), "4")
            border.set(qn("w:color"), "A6A6A6")
    for row_index, row in enumerate(table.rows):
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if row_index == 0:
                shade(cell, "DCE6F1")
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(2)
                paragraph.paragraph_format.space_before = Pt(2)
                for run in paragraph.runs:
                    set_cn_font(run, size=9.5, bold=(row_index == 0))


def ensure_table_grid(table):
    """Repair legacy WPS/Word tables that omit the required ``w:tblGrid``."""
    tbl = table._tbl
    if tbl.find(qn("w:tblGrid")) is not None:
        return

    column_count = len(table.rows[0].cells)
    grid = OxmlElement("w:tblGrid")
    for _ in range(column_count):
        column = OxmlElement("w:gridCol")
        column.set(qn("w:w"), str(9000 // column_count))
        grid.append(column)

    properties = tbl.tblPr
    properties.addnext(grid)


def add_version(document, description):
    table = document.tables[0]
    ensure_table_grid(table)
    row = table.add_row().cells
    for cell, value in zip(row, ["2026-12-11", "V1.1", description, "成员B"]):
        cell.text = value
    style_table(table)


def heading(document, text, level=1):
    try:
        item = document.add_heading(text, level=level)
    except KeyError:
        # Preserve heading semantics even when a legacy template has no
        # built-in Heading 1/2 styles.
        item = document.add_paragraph()
        run = item.add_run(text)
        set_cn_font(run, size=16 if level == 1 else 13, bold=True, color="000000")
        properties = item._p.get_or_add_pPr()
        outline = OxmlElement("w:outlineLvl")
        outline.set(qn("w:val"), str(max(0, level - 1)))
        properties.append(outline)
        item.paragraph_format.keep_with_next = True
        item.paragraph_format.space_before = Pt(12)
        item.paragraph_format.space_after = Pt(6)
    else:
        for run in item.runs:
            set_cn_font(run, bold=True, color="000000")
    return item


def paragraph(document, text, bold_prefix=None):
    item = document.add_paragraph()
    if bold_prefix and text.startswith(bold_prefix):
        first = item.add_run(bold_prefix)
        set_cn_font(first, size=10.5, bold=True)
        rest = item.add_run(text[len(bold_prefix):])
        set_cn_font(rest, size=10.5)
    else:
        run = item.add_run(text)
        set_cn_font(run, size=10.5)
    item.paragraph_format.line_spacing = 1.35
    item.paragraph_format.space_after = Pt(6)
    return item


def picture(document, filename, caption):
    image_paragraph = document.add_paragraph()
    image_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    image_paragraph.add_run().add_picture(str(SHOTS / filename), width=Inches(6.35))
    cap = document.add_paragraph(caption)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in cap.runs:
        set_cn_font(run, size=9)
    cap.paragraph_format.space_after = Pt(10)


def replace_paragraph(document, contains, new_text):
    for item in document.paragraphs:
        if contains in item.text:
            item.clear()
            run = item.add_run(new_text)
            set_cn_font(run, size=10.5)
            return True
    return False


def update_user_stories():
    path = next(DOCS.glob("1.*.docx"))
    document = Document(path)
    add_version(document, "成员B补充前端验收证据与实现状态")
    heading(document, "4 前端验收结果", 1)
    paragraph(document, "US-01 至 US-08 的前端业务流程已实现。成员B于 2026-12-11 使用 Microsoft Edge 对项目管理、故事录入、AI 生成、用例图渲染、状态保存和 Markdown 导出执行 13 项页面黑盒测试，结果全部通过。")
    picture(document, "03-用户故事列表.png", "图 4-1  用户故事列表与生成入口")
    document.save(path)


def update_function_design():
    path = next(DOCS.glob("2.*.docx"))
    document = Document(path)
    add_version(document, "成员B完成前端三页面并更新功能状态")
    replace_paragraph(document, "项目卡片墙", "项目以表格展示名称、描述和创建时间；“新建项目”打开表单，名称必填、描述选填；每行支持进入与删除，删除前二次确认。接口：GET/POST/DELETE /api/projects。")
    replace_paragraph(document, "左侧项目切换", "页面顶部显示项目名称和描述，中部统计故事数量和用例状态，底部以表格展示故事编号、内容和操作。录入表单自动生成 US 编号，生成按钮提供 loading 状态。")
    replace_paragraph(document, "上部：故事内容", "页面上部显示故事内容和执行状态统计，下部以“测试用例 / UML 用例图”两个页签组织结果。用例表支持状态即时保存与 Markdown 导出；Mermaid 渲染失败时自动使用后端 SVG 备用图。")
    for row in document.tables[1].rows[1:]:
        if row.cells[0].text in {"FR-06", "FR-07"}:
            row.cells[4].text = "已实现"
    style_table(document.tables[1])
    heading(document, "5 前端实现效果", 1)
    paragraph(document, "前端采用 Vue 3 Composition API，将 API 调用集中到 api.js，项目、故事和详情页按路由懒加载。布局在 390 px 移动视口下不产生整页水平溢出。")
    picture(document, "02-项目管理.png", "图 5-1  项目管理页")
    picture(document, "05-测试用例与状态.png", "图 5-2  测试用例与执行状态")
    document.save(path)


def update_test_report():
    path = next(DOCS.glob("5.*.docx"))
    document = Document(path)
    add_version(document, "成员B执行 13 项前端页面黑盒测试")
    replace_paragraph(document, "3.2 页面级", "3.2 页面级（已完成，成员B负责）")
    replace_paragraph(document, "覆盖三页面", "页面级黑盒测试使用无头 Microsoft Edge 执行真实点击、输入、下载、刷新和响应式检查。共 13 项，覆盖项目与故事空值、AI 生成、三类场景、状态持久化、Markdown 导出、Mermaid 渲染、重复生成确认和 390 px 视口。")
    replace_paragraph(document, "白盒 15 项", "本地回归执行共 18 项 pytest 用例，全部通过；前端生产构建通过；页面级黑盒测试 13/13 通过。完整页面测试记录见 docs/09-前端黑盒测试记录.md。")
    heading(document, "5 前端页面黑盒测试结果", 1)
    table = document.add_table(rows=1, cols=4)
    for cell, text in zip(table.rows[0].cells, ["编号范围", "覆盖内容", "用例数", "结果"]):
        cell.text = text
    data = [
        ("UI-01~04", "首页、项目空值、创建和列表", "4", "4 通过"),
        ("UI-05~08", "故事空值、录入、AI 生成和场景覆盖", "4", "4 通过"),
        ("UI-09~12", "状态持久化、导出、UML 图、重复生成保护", "4", "4 通过"),
        ("UI-13", "390 px 移动视口自适应", "1", "1 通过"),
    ]
    for values in data:
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            cell.text = value
    style_table(table)
    picture(document, "05-测试用例与状态.png", "图 5-1  用例状态保存后的详情页")
    document.save(path)


def update_user_guide():
    path = next(DOCS.glob("6.*.docx"))
    document = Document(path)
    add_version(document, "成员B按实际页面更新操作步骤与截图")
    replace_paragraph(document, "① 新建项目", "① 新建项目：打开顶部“项目管理”，点击“新建项目”，填写必填的名称和可选描述，再点击“创建并进入”。")
    replace_paragraph(document, "② 录入用户故事", "② 录入用户故事：进入项目，点击“录入用户故事”，按“作为……，我希望……，以便……”格式填写需求。")
    replace_paragraph(document, "③ 生成", "③ 生成：在故事列表点击“生成测试用例”。生成完成后自动进入详情页，可切换“测试用例”和“UML 用例图”页签。")
    replace_paragraph(document, "④ 执行跟踪", "④ 执行跟踪：在用例表最后一列选择待执行、通过、失败或阻塞，系统即时保存并更新顶部计数。")
    replace_paragraph(document, "⑤ 统计与导出", "⑤ 统计与导出：项目页和故事详情页展示状态计数；在测试用例页签点击“导出 Markdown”下载用例表。")
    heading(document, "5 界面操作图示", 1)
    picture(document, "02-项目管理.png", "图 5-1  项目管理页")
    picture(document, "03-用户故事列表.png", "图 5-2  用户故事列表")
    picture(document, "05-测试用例与状态.png", "图 5-3  测试用例与执行状态")
    picture(document, "04-UML用例图.png", "图 5-4  UML 用例图")
    heading(document, "6 使用建议", 1)
    paragraph(document, "AI 生成结果是测试用例初稿。执行前应结合业务规则检查前置条件、边界值和预期结果，对涉及付款、权限、隐私或删除的功能由人工补充风险用例。")
    document.save(path)


if __name__ == "__main__":
    update_user_stories()
    update_function_design()
    update_test_report()
    update_user_guide()
    print("Updated four member B DOCX deliverables")
