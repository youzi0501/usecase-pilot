"""Generate the five design diagrams required by member B as high-resolution PNG files."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "图"
OUT.mkdir(parents=True, exist_ok=True)

FONT_PATH = Path("C:/Windows/Fonts/msyh.ttc")
FONT_BOLD_PATH = Path("C:/Windows/Fonts/msyhbd.ttc")

COLORS = {
    "ink": "#172033", "muted": "#667085", "line": "#98A2B3",
    "blue": "#315EFB", "blue_fill": "#EDF2FF", "purple": "#6941C6",
    "purple_fill": "#F4EBFF", "green": "#027A48", "green_fill": "#ECFDF3",
    "orange": "#B54708", "orange_fill": "#FFF4E5", "red": "#B42318",
    "red_fill": "#FEF3F2", "panel": "#FFFFFF", "bg": "#F7F9FC",
}


def font(size, bold=False):
    path = FONT_BOLD_PATH if bold and FONT_BOLD_PATH.exists() else FONT_PATH
    return ImageFont.truetype(str(path), size)


def canvas(title, subtitle="", width=1600, height=1000):
    image = Image.new("RGB", (width, height), COLORS["bg"])
    draw = ImageDraw.Draw(image)
    draw.text((60, 38), title, fill=COLORS["ink"], font=font(36, True))
    if subtitle:
        draw.text((60, 88), subtitle, fill=COLORS["muted"], font=font(20))
    return image, draw


def centered(draw, box, text, text_font, fill=COLORS["ink"]):
    left, top, right, bottom = box
    bounds = draw.multiline_textbbox((0, 0), text, font=text_font, spacing=7, align="center")
    width, height = bounds[2] - bounds[0], bounds[3] - bounds[1]
    draw.multiline_text(((left + right - width) / 2, (top + bottom - height) / 2), text,
                        font=text_font, fill=fill, spacing=7, align="center")


def box(draw, coords, title, lines=(), accent="blue", radius=16):
    left, top, right, bottom = coords
    draw.rounded_rectangle(coords, radius=radius, fill=COLORS["panel"], outline="#D7DEEA", width=2)
    draw.rounded_rectangle((left, top, right, top + 58), radius=radius,
                           fill=COLORS[f"{accent}_fill"], outline=COLORS[f"{accent}_fill"])
    draw.rectangle((left, top + 42, right, top + 58), fill=COLORS[f"{accent}_fill"])
    draw.text((left + 22, top + 14), title, fill=COLORS[f"{accent}"], font=font(23, True))
    y = top + 78
    for line in lines:
        draw.text((left + 22, y), line, fill=COLORS["ink"], font=font(18))
        y += 34


def arrow(draw, start, end, label="", color=COLORS["line"], width=3, dashed=False):
    if dashed:
        x1, y1 = start; x2, y2 = end
        segments = 18
        for index in range(0, segments, 2):
            a, b = index / segments, min((index + 1) / segments, 1)
            draw.line((x1 + (x2 - x1) * a, y1 + (y2 - y1) * a,
                       x1 + (x2 - x1) * b, y1 + (y2 - y1) * b), fill=color, width=width)
    else:
        draw.line((*start, *end), fill=color, width=width)
    x1, y1 = start; x2, y2 = end
    angle = __import__("math").atan2(y2 - y1, x2 - x1)
    length = 15
    for offset in (2.55, -2.55):
        draw.line((x2, y2, x2 + length * __import__("math").cos(angle + offset),
                   y2 + length * __import__("math").sin(angle + offset)), fill=color, width=width)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        bounds = draw.textbbox((0, 0), label, font=font(17))
        pad = 7
        draw.rounded_rectangle((mx - (bounds[2] - bounds[0]) / 2 - pad, my - 24,
                                mx + (bounds[2] - bounds[0]) / 2 + pad, my + 5),
                               radius=6, fill=COLORS["bg"])
        draw.text((mx - (bounds[2] - bounds[0]) / 2, my - 22), label,
                  fill=COLORS["muted"], font=font(17))


def save(image, name):
    image.save(OUT / name, "PNG", optimize=True)


def usecase_diagram():
    image, draw = canvas("图 2-1  UseCase Pilot 系统用例图", "参与者：学生或软件开发者")
    boundary = (360, 145, 1500, 925)
    draw.rounded_rectangle(boundary, radius=18, fill=COLORS["panel"], outline="#B9C3D3", width=3)
    draw.text((390, 168), "UseCase Pilot 系统边界", fill=COLORS["muted"], font=font(21, True))
    actor_x, head_y = 175, 390
    draw.ellipse((actor_x - 28, head_y - 28, actor_x + 28, head_y + 28), outline=COLORS["ink"], width=4)
    draw.line((actor_x, head_y + 28, actor_x, head_y + 130), fill=COLORS["ink"], width=4)
    draw.line((actor_x - 60, head_y + 65, actor_x + 60, head_y + 65), fill=COLORS["ink"], width=4)
    draw.line((actor_x, head_y + 130, actor_x - 50, head_y + 205), fill=COLORS["ink"], width=4)
    draw.line((actor_x, head_y + 130, actor_x + 50, head_y + 205), fill=COLORS["ink"], width=4)
    centered(draw, (70, 620, 280, 690), "用户\n（学生/开发者）", font(22, True))
    cases = ["创建与管理项目", "录入与编辑用户故事", "AI 生成测试用例与用例图",
             "标记测试用例执行状态", "查看统计与导出用例"]
    for index, name in enumerate(cases):
        cy = 275 + index * 130
        ellipse = (650, cy - 44, 1270, cy + 44)
        draw.ellipse(ellipse, fill=COLORS["blue_fill"], outline=COLORS["blue"], width=3)
        centered(draw, ellipse, name, font(22, True), COLORS["ink"])
        arrow(draw, (235, 485), (650, cy), color="#7E8BA3", width=2)
    save(image, "01-系统用例图.png")


def class_diagram():
    image, draw = canvas("图 4-2  UML 类图", "实体类与核心业务关系")
    box(draw, (90, 190, 680, 480), "Project（项目）",
        ["+ id: int", "+ name: string", "+ description: text", "+ created_at: datetime"], "blue")
    box(draw, (920, 190, 1510, 520), "UserStory（用户故事）",
        ["+ id: int", "+ project_id: int", "+ code: string", "+ content: text", "+ created_at: datetime"], "purple")
    box(draw, (90, 630, 680, 950), "TestCase（测试用例）",
        ["+ id / story_id: int", "+ title / category: string", "+ preconditions / steps / expected: text",
         "+ status: todo | passed | failed | blocked", "+ source: ai | manual"], "green")
    box(draw, (920, 630, 1510, 950), "GenerationLog（生成日志）",
        ["+ id / story_id: int", "+ kind / model / prompt_version: string", "+ latency_ms / case_count: int",
         "+ degraded: bool", "+ created_at: datetime"], "orange")
    arrow(draw, (680, 330), (920, 330), "1        包含        N", COLORS["blue"])
    arrow(draw, (1060, 520), (610, 630), "1        生成        N", COLORS["green"])
    arrow(draw, (1260, 520), (1260, 630), "1        留痕        N", COLORS["orange"])
    save(image, "02-UML类图.png")


def sequence_diagram():
    image, draw = canvas("图 4-3  AI 生成测试用例时序图", "展示从页面操作到入库和展示的完整调用链")
    actors = [(135, "用户"), (430, "Vue 前端"), (760, "FastAPI"), (1080, "LLM 服务"), (1410, "SQLite")]
    for x, label in actors:
        draw.rounded_rectangle((x - 105, 145, x + 105, 210), radius=12, fill=COLORS["blue_fill"], outline=COLORS["blue"], width=2)
        centered(draw, (x - 105, 145, x + 105, 210), label, font(20, True))
        for y in range(210, 940, 22):
            draw.line((x, y, x, min(y + 12, 940)), fill="#B8C1D0", width=2)
    messages = [
        (135, 430, 270, "1. 点击“AI 生成用例”", False),
        (430, 760, 355, "2. POST /api/generate/story/{id}", False),
        (760, 1410, 440, "3. 读取用户故事", False),
        (1410, 760, 510, "4. 返回故事内容", True),
        (760, 1080, 585, "5. 提示词 + 用户故事", False),
        (1080, 760, 660, "6. JSON 测试用例", True),
        (760, 1410, 735, "7. 保存用例和生成日志", False),
        (760, 430, 815, "8. 返回结构化用例", True),
        (430, 135, 895, "9. 展示表格与生成结果", True),
    ]
    for x1, x2, y, label, dashed in messages:
        arrow(draw, (x1, y), (x2, y), label, COLORS["purple"] if dashed else COLORS["blue"], 3, dashed)
    save(image, "03-AI生成时序图.png")


def activity_diagram():
    image, draw = canvas("图 4-4  用户故事生成与跟踪活动图", "包含输入校验、降级分支和执行状态更新", height=1320)
    cx = 800
    draw.ellipse((cx - 18, 145, cx + 18, 181), fill=COLORS["ink"])
    nodes = [
        (220, "创建项目并录入用户故事", "blue"),
        (360, "前端校验故事内容", "blue"),
        (620, "调用 LLM 生成测试用例", "purple"),
        (760, "解析 JSON 并校验必填字段", "purple"),
        (900, "测试用例与生成日志入库", "green"),
        (1040, "展示用例表与 UML 用例图", "green"),
        (1180, "执行测试并标记状态", "orange"),
    ]
    for y, label, accent in nodes:
        coords = (540, y, 1060, y + 74)
        draw.rounded_rectangle(coords, radius=20, fill=COLORS[f"{accent}_fill"], outline=COLORS[f"{accent}"], width=3)
        centered(draw, coords, label, font(21, True))
    arrow(draw, (cx, 181), (cx, 220), color=COLORS["line"])
    arrow(draw, (cx, 294), (cx, 360), color=COLORS["line"])
    decision = [(cx, 470), (cx + 82, 520), (cx, 570), (cx - 82, 520)]
    draw.polygon(decision, fill=COLORS["orange_fill"], outline=COLORS["orange"])
    centered(draw, (cx - 75, 482, cx + 75, 557), "输入合法？", font(19, True))
    arrow(draw, (cx, 434), (cx, 470), color=COLORS["line"])
    draw.rounded_rectangle((1130, 475, 1500, 555), radius=18, fill=COLORS["red_fill"], outline=COLORS["red"], width=3)
    centered(draw, (1130, 475, 1500, 555), "提示错误并返回修改", font(20, True))
    arrow(draw, (882, 520), (1130, 515), "否", COLORS["red"])
    arrow(draw, (cx, 570), (cx, 620), "是", COLORS["green"])
    arrow(draw, (cx, 694), (cx, 760), color=COLORS["line"])
    draw.rounded_rectangle((100, 740, 440, 825), radius=18, fill=COLORS["orange_fill"], outline=COLORS["orange"], width=3)
    centered(draw, (100, 740, 440, 825), "调用失败：使用 Mock 降级用例", font(19, True))
    arrow(draw, (540, 797), (440, 783), "失败/无 Key", COLORS["orange"])
    arrow(draw, (270, 825), (540, 937), color=COLORS["orange"])
    arrow(draw, (cx, 834), (cx, 900), "成功", COLORS["green"])
    arrow(draw, (cx, 974), (cx, 1040), color=COLORS["line"])
    arrow(draw, (cx, 1114), (cx, 1180), color=COLORS["line"])
    draw.ellipse((cx - 22, 1270, cx + 22, 1314), fill=COLORS["panel"], outline=COLORS["ink"], width=4)
    draw.ellipse((cx - 14, 1278, cx + 14, 1306), fill=COLORS["ink"])
    arrow(draw, (cx, 1254), (cx, 1270), color=COLORS["line"])
    save(image, "04-核心流程活动图.png")


def er_diagram():
    image, draw = canvas("图 4-5  数据库 ER 图", "关系：Project 1:N UserStory，UserStory 1:N TestCase / GenerationLog")
    box(draw, (80, 180, 680, 490), "projects",
        ["PK  id: INTEGER", "     name: VARCHAR(100)", "     description: TEXT", "     created_at: DATETIME"], "blue")
    box(draw, (920, 180, 1520, 525), "user_stories",
        ["PK  id: INTEGER", "FK  project_id: INTEGER", "     code: VARCHAR(20)", "     content: TEXT", "     created_at: DATETIME"], "purple")
    box(draw, (80, 620, 680, 960), "test_cases",
        ["PK  id: INTEGER", "FK  story_id: INTEGER", "     title / category: VARCHAR", "     preconditions / steps / expected: TEXT", "     status / source: VARCHAR"], "green")
    box(draw, (920, 620, 1520, 960), "generation_logs",
        ["PK  id: INTEGER", "FK  story_id: INTEGER", "     kind / model / prompt_version: VARCHAR", "     latency_ms / case_count: INTEGER", "     degraded: INTEGER"], "orange")
    arrow(draw, (680, 340), (920, 340), "1       拥有       N", COLORS["blue"])
    arrow(draw, (1050, 525), (620, 620), "1       对应       N", COLORS["green"])
    arrow(draw, (1320, 525), (1320, 620), "1       记录       N", COLORS["orange"])
    save(image, "05-数据库ER图.png")


if __name__ == "__main__":
    usecase_diagram()
    class_diagram()
    sequence_diagram()
    activity_diagram()
    er_diagram()
    print(f"Generated diagrams in {OUT}")
