import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app as flask_app
from src.database import init_db
from pathlib import Path


@pytest.fixture
def client(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)

    import src.database as db_module
    original = db_module.DB_PATH
    db_module.DB_PATH = db_path

    flask_app.config["TESTING"] = True
    flask_app.config["SECRET_KEY"] = "test"
    # Prevent seeding during tests
    if hasattr(flask_app, "_seeded"):
        del flask_app._seeded

    with flask_app.test_client() as client:
        yield client

    db_module.DB_PATH = original


class TestDashboard:
    def test_index_returns_200(self, client):
        resp = client.get("/")
        assert resp.status_code == 200

    def test_index_contains_dashboard(self, client):
        resp = client.get("/")
        assert b"Dashboard" in resp.data


class TestCaseList:
    def test_cases_returns_200(self, client):
        resp = client.get("/cases")
        assert resp.status_code == 200

    def test_cases_page_has_table(self, client):
        resp = client.get("/cases")
        assert b"table" in resp.data.lower()


class TestNewCase:
    def test_get_returns_200(self, client):
        resp = client.get("/cases/new")
        assert resp.status_code == 200

    def test_post_creates_case(self, client):
        resp = client.post("/cases/new", data={
            "title": "Test Fraud Case",
            "fraud_type": "Wire Fraud",
            "priority": "High",
            "assigned_to": "Alice",
            "amount_involved": "5000",
            "customer_id": "CUST-001",
            "account_number": "ACC-001",
            "description": "Test case",
        }, follow_redirects=True)
        assert resp.status_code == 200

    def test_post_missing_title_stays_on_form(self, client):
        resp = client.post("/cases/new", data={
            "title": "",
            "fraud_type": "Wire Fraud",
            "priority": "High",
        })
        assert resp.status_code == 200


class TestCaseDetail:
    def test_nonexistent_redirects(self, client):
        resp = client.get("/cases/9999", follow_redirects=True)
        assert resp.status_code == 200

    def test_existing_case_detail(self, client):
        resp = client.post("/cases/new", data={
            "title": "My Case", "fraud_type": "Card Fraud",
            "priority": "Medium", "amount_involved": "1000",
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert b"My Case" in resp.data


class TestApiStats:
    def test_returns_json(self, client):
        resp = client.get("/api/stats")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "total" in data
        assert "open" in data
