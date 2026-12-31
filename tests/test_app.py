import os, sys, tempfile
from datetime import date, timedelta
from pathlib import Path
os.environ["WW_DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
from backend.main import app
from backend.models import expiry

def user(email):
    c = TestClient(app)
    assert c.post("/api/register", json={"name": "Test", "email": email, "password": "password123"}).status_code == 201
    return c

def product(days_ago=0, months=12):
    return {"name": "Phone <X>", "category": "Mobile", "purchase_date": str(date.today() - timedelta(days_ago)),
            "duration": months, "unit": "months"}

def test_expiry():
    assert expiry(date(2024, 1, 31), 1, "months") == date(2024, 2, 29)
    assert expiry(date(2024, 2, 29), 1, "years") == date(2025, 2, 28)

def test_full_flow():
    a, b = user("a@x.com"), user("b@x.com")
    assert a.post("/api/login", json={"email": "a@x.com", "password": "wrongpass1"}).status_code == 401
    pid = a.post("/api/products", json=product()).json()["id"]
    url = f"/api/products/{pid}"
    assert a.get(url).json()["status"] == "active"
    assert a.put(url, json=product(400)).status_code == 200
    assert a.get(url).json()["status"] == "expired"
    a.put(url, json=product(25, 1))
    assert a.get(url).json()["status"] == "expiring"
    assert a.post(url + "/documents", files={"file": ("x.pdf", b"not a pdf")}).status_code == 400
    assert a.post(url + "/documents", files={"file": ("x.pdf", b"%PDF" + b"0" * 6_000_000)}).status_code == 400
    assert a.post(url + "/documents", files={"file": ("x.pdf", b"%PDF-1.4 ok")}).status_code == 201
    did = a.get(url).json()["documents"][0]["id"]
    assert a.get(f"/api/documents/{did}?download=true").content == b"%PDF-1.4 ok"
    s = {"service_date": str(date.today()), "centre": "C", "description": "Fix", "status": "Pending"}
    assert a.post(url + "/services", json=s).status_code == 201
    sid = a.get(url).json()["services"][0]["id"]
    assert a.put(f"{url}/services/{sid}", json={**s, "status": "Completed"}).status_code == 200
    assert a.get(f"/api/reports?product_id={pid}").content.startswith(b"%PDF")
    assert a.get("/api/reports").status_code == 200
    # another user sees nothing
    for path in (url, f"/api/documents/{did}", f"/api/reports?product_id={pid}"):
        assert b.get(path).status_code == 404
    assert b.delete(url).status_code == 404 and b.get("/api/products").json() == []
    # data survives a new client (database is on disk)
    again = TestClient(app)
    assert again.get("/api/products").status_code == 401
    again.post("/api/login", json={"email": "a@x.com", "password": "password123"})
    assert len(again.get("/api/products").json()) == 1
    assert a.delete(f"{url}/services/{sid}").status_code == 200
    assert a.delete(f"{url}/services/{sid}").status_code == 404
    assert a.delete(f"/api/documents/{did}").status_code == 200
    assert a.delete(url).status_code == 200
    assert a.put("/api/me", json={"name": "New", "current_password": "password123", "new_password": "password456"}).status_code == 200
    a.post("/api/logout")
    assert a.get("/api/me").status_code == 401
