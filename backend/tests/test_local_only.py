"""Web pages must not reach the API, and uploads must stay in temp_uploads."""
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend import main

LOCAL = "http://localhost:8000"


@pytest.mark.parametrize("base,origin,status", [
    (LOCAL, None, 200),                        # desktop app
    ("http://127.0.0.1:8000", None, 200),
    (LOCAL, LOCAL, 200),                       # /docs
    (LOCAL, "https://evil.example", 403),
    (LOCAL, "null", 403),                      # sandboxed iframe, file://
    (LOCAL, "http://localhost:3000", 403),
    ("http://evil.example:8000", None, 403),   # DNS rebinding
])
def test_callers(base, origin, status):
    client = TestClient(main.app, base_url=base)
    headers = {"Origin": origin} if origin else {}
    response = client.post("/api/search/content", json={"file_paths": [], "keywords": ["x"]}, headers=headers)
    assert response.status_code == status
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize("url,field", [("/api/analyze", "file"), ("/api/analyze/batch", "files")])
def test_upload_name_cannot_escape(url, field, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ai = MagicMock()
    ai.analyze_document.return_value = {"success": True, "response": "ok"}
    monkeypatch.setattr(main, "ai_service", ai)
    victim = tmp_path / "victim.txt"
    victim.write_text("keep me")
    files = [(field, ("../victim.txt", b"overwritten"))] * (1 if field == "file" else 2)
    response = TestClient(main.app, base_url=LOCAL).post(url, files=files)
    assert response.status_code == 200, response.text
    assert ai.analyze_document.called
    assert victim.read_text() == "keep me"
    assert list((tmp_path / "temp_uploads").iterdir()) == []


def test_ocr_takes_base64_only():
    from backend.ai.ollama_client import OllamaClient

    assert OllamaClient._image_base64("aGk=") == "aGk="
    assert OllamaClient._image_base64("data:image/png;base64,aGk=") == "aGk="
    for bad in ("/etc/passwd.", "C:\\x.png", "http://169.254.169.254/"):
        with pytest.raises(ValueError):
            OllamaClient._image_base64(bad)
