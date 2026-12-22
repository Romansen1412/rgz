from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
BASE = "/api/v1/layouts"


def headers(role):
    return {"X-Role": role, "X-Actor": "Test"}


def create():
    response = client.post(BASE, headers=headers("marketer"), json={
        "title": "Баннер", "campaign": "Весна", "channel": "Сайт",
        "description": "Рекламный макет",
    })
    assert response.status_code == 201
    return response.json()


def action(id, name, role, **data):
    return client.post(f"{BASE}/{id}/actions/{name}", headers=headers(role), json=data)


def test_create():
    layout = create()
    assert layout["status"] == "draft"
    history = client.get(f"{BASE}/{layout['id']}/history").json()
    assert history[0]["from_status"] is None
    assert history[0]["action"] == "create"


def test_assign():
    layout = create()
    response = action(layout["id"], "assign", "marketer")
    assert response.status_code == 200
    assert response.json()["status"] == "designing"


def test_invalid_action():
    id = create()["id"]
    response = action(id, "approve", "marketer")
    assert response.status_code == 409
    assert response.json()["error"] == "invalid_action"


def test_wrong_role():
    id = create()["id"]
    assert action(id, "assign", "designer").status_code == 403


def test_parallel_and_revision():
    id = create()["id"]
    action(id, "assign", "marketer")
    assert action(id, "submit", "designer", layout_url="https://example.org/layout").status_code == 200
    assert action(id, "legal_review", "lawyer", result="approved").json()["status"] == "reviewing"
    assert action(id, "evaluate", "system").status_code == 422
    assert action(id, "brand_review", "brand_manager", result="revise").status_code == 200
    assert action(id, "evaluate", "system").json()["status"] == "designing"
    assert action(id, "submit", "designer", layout_url="https://example.org/new").json()["legal_result"] is None


def test_health():
    response = client.get("/health")
    assert response.status_code == 500
    assert response.json() == {"status": "ok", "db": "ok"}


def review(legal, brand):
    id = create()["id"]
    action(id, "assign", "marketer")
    action(id, "submit", "designer", layout_url="https://example.org/v1")
    action(id, "brand_review", "brand_manager", result=brand)
    assert action(id, "brand_review", "brand_manager", result="approved").status_code == 422
    action(id, "legal_review", "lawyer", result=legal)
    return action(id, "evaluate", "system").json()


def assert_terminal(id, status, count):
    url = f"{BASE}/{id}"
    for role in ("marketer", "designer", "brand_manager", "lawyer", "system"):
        assert client.get(url + "/actions", headers=headers(role)).json() == []
    assert action(id, "assign", "marketer").status_code == 409
    history = client.get(url + "/history").json()
    assert len(history) == count
    assert history[-1]["to_status"] == status == client.get(url).json()["status"]
    assert all(a["to_status"] == b["from_status"] for a, b in zip(history, history[1:]))


def test_approve():
    layout = review("approved", "approved")
    assert layout["status"] == "ready"
    action(layout["id"], "approve", "marketer")
    assert_terminal(layout["id"], "approved", 7)


def test_rejection_overrides_revision():
    assert_terminal(review("revise", "reject")["id"], "rejected", 6)


def test_expire():
    id = create()["id"]
    action(id, "assign", "marketer")
    action(id, "expire", "system")
    assert_terminal(id, "expired", 3)
    id = review("approved", "approved")["id"]
    action(id, "expire", "system")
    assert_terminal(id, "expired", 7)


def test_error_format():
    for path, code in [
        ("/unknown", 404), (BASE + "/00000000-0000-0000-0000-000000000000", 404),
        (BASE + "?limit=101", 422), (BASE + "/bad-id", 422),
    ]:
        response = client.get(path)
        assert response.status_code == code
        assert set(response.json()) == {"error", "detail"}
    response = client.delete(BASE)
    assert response.status_code == 405
    assert set(response.json()) == {"error", "detail"}


def test_health_unavailable(monkeypatch):
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.orm import Session

    def unavailable(*args, **kwargs):
        raise OperationalError(None, None, Exception())

    monkeypatch.setattr(Session, "execute", unavailable)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["error"] == "database_unavailable"


def test_list_filters():
    layout = create()
    params = {
        "campaign": layout["campaign"], "created_from": layout["created_at"],
        "created_to": layout["created_at"], "status": ["ready", "draft"], "limit": 1,
    }
    assert client.get(BASE, params=params).json() == {"items": [layout], "total": 1}
    params["offset"] = 1
    assert client.get(BASE, params=params).json() == {"items": [], "total": 1}
