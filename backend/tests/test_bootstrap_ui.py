from pathlib import Path

from fastapi.testclient import TestClient

from app.bootstrap import build_app


def test_serves_frontend_index_when_dist_is_available(tmp_path: Path, monkeypatch) -> None:
    dist = tmp_path / "frontend-dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text("<html><body>Gamerr UI</body></html>", encoding="utf-8")
    (assets / "app.js").write_text("console.log('ok')", encoding="utf-8")

    monkeypatch.setenv("GAMERR_FRONTEND_DIST", str(dist))

    client = TestClient(build_app())

    response = client.get("/")
    assets_response = client.get("/assets/app.js")

    assert response.status_code == 200
    assert "Gamerr UI" in response.text
    assert assets_response.status_code == 200


def test_spa_fallback_does_not_swallow_api_paths(monkeypatch) -> None:
    monkeypatch.delenv("GAMERR_FRONTEND_DIST", raising=False)

    client = TestClient(build_app())

    response = client.get("/api/not-real")

    assert response.status_code == 404
    assert response.json()["detail"] == "Not Found"
