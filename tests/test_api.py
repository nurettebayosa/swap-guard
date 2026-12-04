from fastapi.testclient import TestClient

from api.index import app


def test_home_and_bad_input():
    c = TestClient(app)
    assert c.get("/").status_code == 200
    assert c.get("/api/check", params={"in": "x", "out": "y", "amount": 1}).status_code == 400
