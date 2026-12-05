from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, func

from .database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, default="")
    created_at = Column(DateTime, server_default=func.now())


class UserStory(Base):
    """用户故事，格式建议：作为<角色>，我希望<功能>，以便<价值>"""

    __tablename__ = "user_stories"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    code = Column(String(20), default="US-001")  # 故事编号，如 US-001
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class TestCase(Base):
    """测试用例（可由 AI 生成或人工编写，source 标记来源，论文 6.4 实验依赖此字段）"""

    __tablename__ = "test_cases"

    id = Column(Integer, primary_key=True, index=True)
    story_id = Column(Integer, ForeignKey("user_stories.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(20), default="normal")  # normal / boundary / exception
    preconditions = Column(Text, default="")
    steps = Column(Text, default="")        # 多步骤用换行分隔
    expected = Column(Text, default="")
    status = Column(String(20), default="todo")   # todo / passed / failed / blocked
    source = Column(String(20), default="ai")     # ai / manual
    created_at = Column(DateTime, server_default=func.now())


class GenerationLog(Base):
    """生成日志：每次 AI 生成的模型、提示词版本、耗时、条数全程留痕（论文 6.4 数据来源）"""

    __tablename__ = "generation_logs"

    id = Column(Integer, primary_key=True, index=True)
    story_id = Column(Integer, ForeignKey("user_stories.id"), nullable=False, index=True)
    kind = Column(String(20), default="cases")   # cases / diagram
    model = Column(String(50), default="")
    prompt_version = Column(String(10), default="")
    latency_ms = Column(Integer, default=0)
    case_count = Column(Integer, default=0)
    degraded = Column(Integer, default=0)        # 0 正常 1 降级
    created_at = Column(DateTime, server_default=func.now())
