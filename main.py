"""
НАИВНЫЙ baseline для тестового задания.

Этот файл специально слабый. Он работает, но содержит много очевидных проблем.
Считайте его антипаттерном — переписывайте.

Проблемы, которые здесь видны (и которые мы будем оценивать у вас):

  TODO[1]  Обновление mastery — просто +0.1 / -0.1, без учёта баллов, подсказок,
           времени, частичного кредита, сложности задания, важности для экзамена.
  TODO[2]  Нет forgetting curve / decay для непрактикованных навыков.
  TODO[3]  confidence не обновляется вообще.
  TODO[4]  Адверсариальные кейсы (8 подсказок, ответ за 3 сек, unknown skill_id)
           молча игнорируются как «обычные ответы».
  TODO[5]  Quality score для материалов без него — захардкожено 0.5.
           stats (n_attempts, abandonment_rate, time_ratio) не используется.
  TODO[6]  Ранкер: priority_score = 1 - mastery. Не учитывает качество,
           длительность, усталость, сложность относительно уровня, дату экзамена.
  TODO[7]  Никакого агентного слоя — нет планировщика, нет критика, нет итераций.
  TODO[8]  Объяснения сгенерированы по шаблону и не отвечают на инварианты
           из TASK.md (нет привязки к конкретным числам / факторам).
  TODO[9]  Cold start обрабатывается через try/except — не падает, но и не делает
           ничего разумного.
  TODO[10] Никакой обработки eval-режима кроме «прогнать pipeline по каждому».
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any, Dict, List


JsonDict = Dict[str, Any]


# ---------- IO ----------

def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


# ---------- Skill map update (NAIVE) ----------

def update_skill_map(
    student_profile: JsonDict,
    skill_map: JsonDict,
    lesson_result: JsonDict,
) -> List[JsonDict]:
    """
    TODO[1]: учитывать баллы, подсказки, время, частичный кредит, сложность.
    TODO[2]: добавить decay для навыков, не встречавшихся в уроке.
    TODO[3]: обновлять confidence.
    TODO[4]: разделять обычные ответы и адверсариальные кейсы.
    """
    skill_index = {s["skill_id"]: dict(s) for s in skill_map.get("skills", [])}

    # Naive: для каждого item — просто +0.1 если is_correct, иначе -0.1
    for item in lesson_result.get("items", []):
        skill_id = item.get("skill_id")
        if skill_id not in skill_index:
            # TODO[4]: unknown skill_id — сейчас просто игнорируем
            continue
        delta = 0.1 if item.get("is_correct") else -0.1
        skill_index[skill_id]["mastery"] = clamp01(
            float(skill_index[skill_id]["mastery"]) + delta
        )

    # Готовим выход — без evidence, без reason, без delta
    updated: List[JsonDict] = []
    for original in skill_map.get("skills", []):
        s = skill_index.get(original["skill_id"], dict(original))
        s["old_mastery"] = float(original["mastery"])
        s["delta"] = round(float(s["mastery"]) - float(original["mastery"]), 4)
        s["last_updated_at"] = lesson_result.get("completed_at") or student_profile.get("reference_date")
        s["reason"] = "Mastery обновлён наивно по правилу +0.1/-0.1."  # TODO[1]
        s["evidence"] = {"source": "naive_baseline"}  # TODO[1]
        updated.append(s)
    return updated


# ---------- Material quality (NAIVE) ----------

def material_quality(material: JsonDict) -> float:
    """
    TODO[5]: считать quality_score из stats для материалов без него.
    Сейчас: если поля нет — возвращаем 0.5 (плохо, потому что хорошие материалы
    с большой выборкой и плохие с маленькой получают одинаковый score).
    """
    if "quality_score" in material:
        return float(material["quality_score"])
    return 0.5


# ---------- Ranker (NAIVE) ----------

def recommend(
    student_profile: JsonDict,
    updated_skills: List[JsonDict],
    materials: List[JsonDict],
    top_k: int = 3,
) -> List[JsonDict]:
    """
    TODO[6]: учитывать качество материала, длительность, усталость, сложность,
             дату экзамена, не дублировать target_skills.
    TODO[8]: объяснения должны отвечать на инварианты из TASK.md.
    """
    skill_by_id = {s["skill_id"]: s for s in updated_skills}

    scored = []
    for m in materials:
        skill_ids = m.get("skill_ids") or []
        if not skill_ids:
            # TODO: материал без skill_ids — сейчас просто отбрасываем
            continue
        # Naive: priority_score = средняя «слабость» по target_skills
        weaknesses = [
            1.0 - float(skill_by_id[sid]["mastery"])
            for sid in skill_ids
            if sid in skill_by_id
        ]
        if not weaknesses:
            continue
        priority = sum(weaknesses) / len(weaknesses)
        scored.append((priority, m))

    scored.sort(key=lambda pair: pair[0], reverse=True)

    recs: List[JsonDict] = []
    for rank, (score, m) in enumerate(scored[:top_k], start=1):
        target_skills = m.get("skill_ids") or []
        primary_skill_id = target_skills[0] if target_skills else None
        primary_skill = skill_by_id.get(primary_skill_id, {})
        recs.append({
            "rank": rank,
            "material_id": m["material_id"],
            "action_type": m.get("type", "study_action"),
            "title": m.get("title", ""),
            "target_skills": target_skills,
            "estimated_minutes": m.get("duration_minutes"),
            "priority_score": round(score, 4),
            "student_explanation": (
                f"Рекомендуем '{m.get('title', '')}'. "
                f"Цель: '{primary_skill.get('title', primary_skill_id or 'unknown')}'."
            ),  # TODO[8]: упомянуть mastery, importance, объяснить выбор
            "system_explanation": {
                "intent": "naive_pick_weakest",
                "drivers": ["weakest_skill"],
                "computed_quality_score": material_quality(m),
                "quality_source": "from_input" if "quality_score" in m else "naive_default_0.5",
            },
        })
    return recs


# ---------- Risk flags (NAIVE) ----------

def risk_flags(updated_skills: List[JsonDict]) -> List[JsonDict]:
    flags: List[JsonDict] = []
    for s in updated_skills:
        if float(s["mastery"]) < 0.4 and float(s.get("importance_for_exam", 0.5)) >= 0.85:
            flags.append({
                "type": "skill_gap",
                "skill_id": s["skill_id"],
                "skill_title": s.get("title", s["skill_id"]),
                "severity": "high" if float(s["mastery"]) < 0.3 else "medium",
                "message": "Важный для экзамена навык ниже целевого уровня.",
            })
    return flags


# ---------- Pipeline ----------

def run_personalization(data_dir: Path, top_k: int = 3) -> JsonDict:
    student_profile = load_json(data_dir / "student_profile.json")
    skill_map = load_json(data_dir / "skill_map.json")
    lesson_result = load_json(data_dir / "lesson_result.json")
    materials = load_json(data_dir / "materials.json")

    return run_personalization_inline(
        student_profile=student_profile,
        skill_map=skill_map,
        lesson_result=lesson_result,
        materials=materials,
        top_k=top_k,
    )


def run_personalization_inline(
    student_profile: JsonDict,
    skill_map: JsonDict,
    lesson_result: JsonDict,
    materials: List[JsonDict],
    top_k: int = 3,
) -> JsonDict:
    reference_date = (
        lesson_result.get("completed_at")
        or student_profile.get("reference_date")
        or date.today().isoformat()
    )

    updated_skills = update_skill_map(student_profile, skill_map, lesson_result)
    recs = recommend(student_profile, updated_skills, materials, top_k=top_k)

    return {
        "student_id": student_profile["student_id"],
        "reference_date": reference_date,
        "updated_skill_map": updated_skills,
        "recommendations": recs,
        "risk_flags": risk_flags(updated_skills),
        "agent_trace": {
            "iterations": [],
            "final_intent": "naive_pick_weakest",
            "rejected_invariants": [],
        },  # TODO[7]: реализовать planner + critic
        "meta": {
            "algorithm_version": "naive_baseline_v0",
            "uses_llm": False,
            "deterministic_seed": None,
            "notes": [
                "Этот baseline специально слабый — переписывайте.",
                "Все TODO в коде — точки роста, по ним мы будем оценивать.",
            ],
        },
    }


# ---------- Eval mode ----------

def run_eval(eval_path: Path, materials_path: Path, top_k: int = 3) -> JsonDict:
    eval_data = load_json(eval_path)
    materials = load_json(materials_path)

    cases_in = eval_data.get("cases", [])
    cases_out: List[JsonDict] = []
    for case in cases_in:
        try:
            res = run_personalization_inline(
                student_profile=case["student_profile"],
                skill_map=case["skill_map"],
                lesson_result=case["lesson_result"],
                materials=materials,
                top_k=top_k,
            )
            cases_out.append({"case_id": case.get("case_id"), "result": res})
        except Exception as e:  # TODO[10]: разложить ошибки по типам, не глотать
            cases_out.append({"case_id": case.get("case_id"), "error": repr(e)})

    # TODO[10]: посчитать агрегированные метрики и положить в README
    return {
        "n_cases": len(cases_in),
        "n_succeeded": sum(1 for c in cases_out if "result" in c),
        "n_failed": sum(1 for c in cases_out if "error" in c),
        "cases": cases_out,
    }


# ---------- CLI ----------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Naive baseline AI personalization for LMS")
    p.add_argument("--data-dir", type=Path, default=Path("data"),
                   help="Папка с student_profile.json, skill_map.json, lesson_result.json, materials.json")
    p.add_argument("--output", type=Path, default=Path("output.json"),
                   help="Куда сохранить результат")
    p.add_argument("--top-k", type=int, default=3,
                   help="Сколько рекомендаций возвращать")
    p.add_argument("--eval", type=Path, default=None,
                   help="Путь к eval-файлу (например, data/eval/synthetic_students.json). "
                        "Если задан — отрабатывает eval-режим, --data-dir игнорируется.")
    p.add_argument("--materials", type=Path, default=Path("data/materials.json"),
                   help="Путь к materials.json для eval-режима")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    if args.eval is not None:
        result = run_eval(args.eval, args.materials, top_k=args.top_k)
    else:
        result = run_personalization(args.data_dir, top_k=args.top_k)
    save_json(args.output, result)
    print(f"Saved result to {args.output}")


if __name__ == "__main__":
    main()
