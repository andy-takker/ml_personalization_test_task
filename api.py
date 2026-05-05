"""
FastAPI scaffold для тестового задания.

Запуск:
    uvicorn api:app --reload

Эндпоинт:
    POST /api/v1/personalization/recommend
    GET  /health

TODO для кандидата:
  - заменить permissive Pydantic-модели на строгие (с валидацией диапазонов,
    обязательными полями, осмысленными типами);
  - подключить вашу логику вместо run_personalization_inline (которая сейчас
    зовёт наивный baseline);
  - добавить осмысленную обработку ошибок: невалидный JSON, неизвестный
    skill_id, пустой lesson_result;
  - добавить контракт для materials: загрузка из дефолтного места или из тела
    запроса;
  - добавить логирование (хотя бы request_id и время выполнения);
  - расширить /health до /ready, если решение зависит от внешних ресурсов.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from main import run_personalization_inline


# ---------- Pydantic models (нарочито разрешающие — кандидату нужно ужесточить) ----------

class StudentProfile(BaseModel):
    student_id: int
    reference_date: Optional[str] = None
    exam_date: Optional[str] = None
    available_minutes_per_day: Optional[float] = 60
    fatigue_level: Optional[float] = 0.3
    # TODO: добавить остальные поля профиля и валидацию (anxiety_level в [0,1] и т.д.)

    model_config = {"extra": "allow"}


class Skill(BaseModel):
    skill_id: str
    title: Optional[str] = None
    mastery: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    last_practiced_at: Optional[str] = None
    importance_for_exam: float = Field(ge=0.0, le=1.0, default=0.5)


class SkillMap(BaseModel):
    student_id: int
    subject: Optional[str] = None
    skills: List[Skill]


class LessonItem(BaseModel):
    task_id: str
    skill_id: str
    is_correct: bool
    points: Optional[float] = 0
    max_points: Optional[float] = 1
    time_spent_seconds: Optional[float] = None
    expected_time_seconds: Optional[float] = None
    hints_used: Optional[int] = 0
    difficulty: Optional[float] = 0.5

    model_config = {"extra": "allow"}


class LessonResult(BaseModel):
    student_id: int
    lesson_id: Optional[str] = None
    completed_at: Optional[str] = None
    items: List[LessonItem] = []

    model_config = {"extra": "allow"}


class Material(BaseModel):
    material_id: str
    type: Optional[str] = "study_action"
    title: Optional[str] = ""
    skill_ids: List[str] = []
    difficulty: Optional[float] = 0.5
    duration_minutes: Optional[float] = 15
    quality_score: Optional[float] = None

    model_config = {"extra": "allow"}


class RecommendRequest(BaseModel):
    student_profile: StudentProfile
    skill_map: SkillMap
    lesson_result: LessonResult
    materials: Optional[List[Material]] = None
    top_k: int = Field(ge=1, le=10, default=3)


# ---------- App ----------

app = FastAPI(
    title="LMS Personalization API",
    version="0.0.1",
    description="Test-task scaffold. Замените заглушки на свою реализацию.",
)


def _load_default_materials() -> List[Dict[str, Any]]:
    """Дефолтная загрузка материалов из data/materials.json.
    TODO для кандидата: подумать, откуда materials должны приходить в проде
    (БД, отдельный сервис, кеш) и описать в README."""
    path = Path("data/materials.json")
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/personalization/recommend")
def recommend_endpoint(req: RecommendRequest) -> Dict[str, Any]:
    """
    TODO для кандидата:
      - подключить вашу логику вместо run_personalization_inline;
      - возвращать соответствие схеме expected_output_example.json (включая agent_trace);
      - корректно обрабатывать пустой lesson_result.items;
      - возвращать 422 / 400 с осмысленным сообщением, если данные невалидны.
    """
    materials = (
        [m.model_dump() for m in req.materials]
        if req.materials is not None
        else _load_default_materials()
    )
    if not materials:
        raise HTTPException(
            status_code=400,
            detail="Materials not provided and default catalog data/materials.json is missing.",
        )

    try:
        result = run_personalization_inline(
            student_profile=req.student_profile.model_dump(),
            skill_map=req.skill_map.model_dump(),
            lesson_result=req.lesson_result.model_dump(),
            materials=materials,
            top_k=req.top_k,
        )
    except Exception as e:
        # TODO: разложить ошибки по типам и кодам
        raise HTTPException(status_code=500, detail=f"Personalization failed: {e!r}")

    return result
