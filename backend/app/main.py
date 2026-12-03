from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import generate, projects, stories, testcases

Base.metadata.create_all(bind=engine)

app = FastAPI(title="UseCase Pilot API", version="0.1.0",
              description="基于 LLM 的需求分析与测试用例生成平台后端")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router, prefix="/api", tags=["projects"])
app.include_router(stories.router, prefix="/api", tags=["stories"])
app.include_router(testcases.router, prefix="/api", tags=["testcases"])
app.include_router(generate.router, prefix="/api", tags=["generate"])


@app.get("/api/health")
def health():
    return {"status": "ok"}
