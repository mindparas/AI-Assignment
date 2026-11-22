"""FastAPI POC: typed request validation and JSON API endpoints."""

from fastapi import FastAPI
from pydantic import BaseModel, Field

from universal_file_engine.text_analysis import analyze_text

app = FastAPI(title="FastAPI Text Analyzer POC", version="1.0.0")


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "FastAPI Text Analyzer POC", "docs": "/docs"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze")
def analyze(payload: AnalyzeRequest) -> dict[str, object]:
    return analyze_text(payload.text)
