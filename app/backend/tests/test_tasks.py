def _create(client, **kw):
    data = {"title": "Configurer Trivy", "priority": "high", **kw}
    r = client.post("/api/tasks", json=data)
    assert r.status_code == 201, r.text
    return r.json()


def test_create_and_get(client):
    t = _create(client, description="scan des images")
    assert t["id"] > 0 and t["done"] is False and t["priority"] == "high"
    r = client.get(f"/api/tasks/{t['id']}")
    assert r.status_code == 200
    assert r.json()["title"] == "Configurer Trivy"


def test_list_and_filter(client):
    _create(client, title="A")
    b = _create(client, title="B")
    client.patch(f"/api/tasks/{b['id']}", json={"done": True})
    assert len(client.get("/api/tasks").json()) == 2
    done = client.get("/api/tasks", params={"done": True}).json()
    assert [t["title"] for t in done] == ["B"]


def test_update(client):
    t = _create(client)
    r = client.patch(f"/api/tasks/{t['id']}", json={"done": True, "priority": "low"})
    assert r.status_code == 200
    assert r.json()["done"] is True and r.json()["priority"] == "low"


def test_delete(client):
    t = _create(client)
    assert client.delete(f"/api/tasks/{t['id']}").status_code == 204
    assert client.get(f"/api/tasks/{t['id']}").status_code == 404


def test_not_found(client):
    assert client.get("/api/tasks/9999").status_code == 404
    assert client.patch("/api/tasks/9999", json={"done": True}).status_code == 404


def test_validation_rejects_bad_input(client):
    assert client.post("/api/tasks", json={"title": ""}).status_code == 422
    assert client.post("/api/tasks", json={"title": "x", "priority": "urgent"}).status_code == 422
    # champs inconnus refusés (protection mass-assignment)
    assert client.post("/api/tasks", json={"title": "x", "id": 42}).status_code == 422
    assert client.post("/api/tasks", json={"title": "x" * 201}).status_code == 422


def test_pagination_limits(client):
    assert client.get("/api/tasks", params={"limit": 1000}).status_code == 422
    assert client.get("/api/tasks", params={"skip": -1}).status_code == 422
