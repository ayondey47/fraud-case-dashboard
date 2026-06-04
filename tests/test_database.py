import pytest
from pathlib import Path

from src.database import (
    init_db, create_case, get_case, get_all_cases, delete_case,
    update_case_status, add_note, get_notes, get_history, search_cases,
    get_summary_stats,
)


@pytest.fixture
def tmp_db(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    return db_path


def make_case(db_path, title="Wire Fraud", fraud_type="Wire Fraud", priority="High"):
    return create_case(title, fraud_type, priority, "Alice", 5000.0,
                       "CUST-001", "ACC-001", "Test case", db_path)


class TestInitDb:
    def test_creates_tables(self, tmp_db):
        from src.database import get_conn
        with get_conn(tmp_db) as conn:
            tables = [r["name"] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()]
        assert "cases" in tables
        assert "notes" in tables
        assert "case_history" in tables


class TestCreateCase:
    def test_returns_int(self, tmp_db):
        case_id = make_case(tmp_db)
        assert isinstance(case_id, int)

    def test_case_number_generated(self, tmp_db):
        case_id = make_case(tmp_db)
        case = get_case(case_id, tmp_db)
        assert case["case_number"].startswith("CASE-")

    def test_sequential_case_numbers(self, tmp_db):
        id1 = make_case(tmp_db)
        id2 = make_case(tmp_db, "Second Case")
        c1 = get_case(id1, tmp_db)
        c2 = get_case(id2, tmp_db)
        assert c1["case_number"] != c2["case_number"]

    def test_default_status_open(self, tmp_db):
        case_id = make_case(tmp_db)
        assert get_case(case_id, tmp_db)["status"] == "Open"

    def test_get_nonexistent_returns_none(self, tmp_db):
        assert get_case(9999, tmp_db) is None


class TestGetAllCases:
    def test_returns_all(self, tmp_db):
        make_case(tmp_db, "Case A")
        make_case(tmp_db, "Case B")
        make_case(tmp_db, "Case C")
        assert len(get_all_cases(db_path=tmp_db)) == 3

    def test_filter_by_status(self, tmp_db):
        cid = make_case(tmp_db)
        update_case_status(cid, "Escalated", "Test", tmp_db)
        make_case(tmp_db, "Another")
        results = get_all_cases(status="Open", db_path=tmp_db)
        assert all(c["status"] == "Open" for c in results)

    def test_filter_by_priority(self, tmp_db):
        make_case(tmp_db, "H", priority="High")
        make_case(tmp_db, "M", priority="Medium")
        results = get_all_cases(priority="High", db_path=tmp_db)
        assert all(c["priority"] == "High" for c in results)


class TestUpdateCaseStatus:
    def test_status_changes(self, tmp_db):
        cid = make_case(tmp_db)
        update_case_status(cid, "Under Investigation", "Alice", tmp_db)
        assert get_case(cid, tmp_db)["status"] == "Under Investigation"

    def test_closed_sets_closed_at(self, tmp_db):
        cid = make_case(tmp_db)
        update_case_status(cid, "Closed - Fraud", "Alice", tmp_db)
        assert get_case(cid, tmp_db)["closed_at"] is not None

    def test_history_recorded(self, tmp_db):
        cid = make_case(tmp_db)
        update_case_status(cid, "Escalated", "Alice", tmp_db)
        history = get_history(cid, tmp_db)
        assert len(history) >= 1
        assert history[0]["new_value"] == "Escalated"


class TestDeleteCase:
    def test_deletes_case(self, tmp_db):
        cid = make_case(tmp_db)
        delete_case(cid, tmp_db)
        assert get_case(cid, tmp_db) is None


class TestNotes:
    def test_add_note(self, tmp_db):
        cid = make_case(tmp_db)
        add_note(cid, "Alice", "Initial review complete.", tmp_db)
        notes = get_notes(cid, tmp_db)
        assert len(notes) == 1
        assert notes[0]["analyst"] == "Alice"

    def test_multiple_notes(self, tmp_db):
        cid = make_case(tmp_db)
        add_note(cid, "Alice", "Note 1", tmp_db)
        add_note(cid, "Bob", "Note 2", tmp_db)
        assert len(get_notes(cid, tmp_db)) == 2

    def test_empty_notes(self, tmp_db):
        cid = make_case(tmp_db)
        assert get_notes(cid, tmp_db) == []


class TestSearchCases:
    def test_search_by_title(self, tmp_db):
        make_case(tmp_db, "Wire Transfer Fraud")
        make_case(tmp_db, "Identity Theft Report")
        results = search_cases("Wire", tmp_db)
        assert len(results) == 1

    def test_search_case_insensitive(self, tmp_db):
        make_case(tmp_db, "Phishing Attack")
        results = search_cases("phishing", tmp_db)
        assert len(results) == 1

    def test_no_match(self, tmp_db):
        make_case(tmp_db, "Wire Fraud")
        assert search_cases("notexist", tmp_db) == []


class TestSummaryStats:
    def test_total_count(self, tmp_db):
        make_case(tmp_db)
        make_case(tmp_db)
        stats = get_summary_stats(tmp_db)
        assert stats["total"] == 2

    def test_open_count(self, tmp_db):
        cid1 = make_case(tmp_db)
        cid2 = make_case(tmp_db)
        update_case_status(cid2, "Closed - Fraud", "Alice", tmp_db)
        stats = get_summary_stats(tmp_db)
        assert stats["open"] == 1

    def test_total_amount(self, tmp_db):
        make_case(tmp_db)
        stats = get_summary_stats(tmp_db)
        assert stats["total_amount"] == 5000.0
