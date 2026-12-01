"""
Unit test suite verifying database query push-down and batch fetch optimizations.
"""
import pytest
import sqlite3
import database as db
import server


def test_db_wal_mode():
    conn = db.get_connection()
    try:
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert mode.lower() == "wal", f"Expected WAL mode, got {mode}"
    finally:
        conn.close()


def test_get_questions_difficulty_pushdown():
    # Retrieve subjects to get an active subject_id
    subjects = db.get_all_subjects()
    assert len(subjects) > 0, "No subjects found in database"
    sid = subjects[0]["id"]

    # Filter with difficulty pushdown
    qs_hard = db.get_questions_by_subject(sid, difficulty="hard", limit=5)
    assert all(q["difficulty"] == "hard" for q in qs_hard)

    qs_med = db.get_questions_by_subject(sid, difficulty="medium", limit=5)
    assert all(q["difficulty"] == "medium" for q in qs_med)


def test_get_questions_by_ids_batch():
    # Empty case
    assert db.get_questions_by_ids([]) == []
    assert db.get_questions_by_ids(["invalid", None]) == []

    # Valid IDs
    subjects = db.get_all_subjects()
    sid = subjects[0]["id"]
    qs = db.get_questions_by_subject(sid, limit=3)
    if qs:
        target_ids = [q["id"] for q in qs]
        fetched = db.get_questions_by_ids(target_ids)
        assert len(fetched) == len(target_ids)
        assert {q["id"] for q in fetched} == set(target_ids)


def test_json_resp_fast_dumps():
    resp = server.json_resp({"success": True, "count": 100})
    assert resp.status == 200
    assert resp.content_type == "application/json"
    assert b'"success":true' in resp.body
