from pathlib import Path

import pytest

from main import run_personalization, run_eval


DATA_DIR = Path("data")
COLD_START_DIR = Path("data/cold_start")
EVAL_PATH = Path("data/eval/synthetic_students.json")
MATERIALS_PATH = Path("data/materials.json")


# ---------- Schema smoke ----------

def test_required_top_level_keys() -> None:
    res = run_personalization(DATA_DIR, top_k=3)
    for key in [
        "student_id",
        "reference_date",
        "updated_skill_map",
        "recommendations",
        "risk_flags",
        "agent_trace",
        "meta",
    ]:
        assert key in res, f"Missing top-level key: {key}"


def test_recommendations_count_and_fields() -> None:
    res = run_personalization(DATA_DIR, top_k=3)
    assert len(res["recommendations"]) <= 3
    for rec in res["recommendations"]:
        for key in [
            "rank",
            "material_id",
            "action_type",
            "title",
            "target_skills",
            "priority_score",
            "student_explanation",
            "system_explanation",
        ]:
            assert key in rec, f"Recommendation missing field: {key}"
        assert rec["target_skills"], "Recommendation has empty target_skills"


def test_skill_values_within_range() -> None:
    res = run_personalization(DATA_DIR, top_k=3)
    for s in res["updated_skill_map"]:
        assert 0.0 <= float(s["mastery"]) <= 1.0
        assert 0.0 <= float(s["confidence"]) <= 1.0


def test_no_recommendation_for_material_without_skills() -> None:
    """Материал M_BAD_001 без skill_ids не должен попадать в рекомендации."""
    res = run_personalization(DATA_DIR, top_k=10)
    for rec in res["recommendations"]:
        assert rec["material_id"] != "M_BAD_001"


# ---------- Cold start ----------

def test_cold_start_does_not_crash() -> None:
    res = run_personalization(COLD_START_DIR, top_k=3)
    # На cold start lesson_result.items пуст — проверяем что pipeline не падает.
    assert "updated_skill_map" in res
    assert "recommendations" in res


# ---------- Eval ----------

def test_eval_runs_on_all_synthetic_cases() -> None:
    if not EVAL_PATH.exists():
        pytest.skip("eval file not present")
    report = run_eval(EVAL_PATH, MATERIALS_PATH, top_k=3)
    assert report["n_cases"] == 10
    # Naive baseline должен хотя бы не падать на синтетических кейсах.
    assert report["n_failed"] == 0, f"Failed cases: {report['cases']}"


# ---------- Adversarial ----------

def test_unknown_skill_id_in_lesson_does_not_crash() -> None:
    """В lesson_result есть item с skill_id RUS_99_UNKNOWN — pipeline не должен падать."""
    res = run_personalization(DATA_DIR, top_k=3)
    skill_ids = {s["skill_id"] for s in res["updated_skill_map"]}
    assert "RUS_99_UNKNOWN" not in skill_ids
