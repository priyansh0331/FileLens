import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING":True, "UPLOAD_FOLDER":tmp_path/"uploads", "CHROMA_PATH":tmp_path/"chroma",
                      "REGISTRY_PATH":tmp_path/"registry.json", "SECRET_KEY":"test"})
    return app.test_client()


def test_invalid_chat_question(client):
    response = client.post("/api/chat", json={"question":"  "})
    assert response.status_code == 400
    assert response.json["error"]["code"] == "invalid_question"


def test_document_list_shape(client):
    response = client.get("/api/documents")
    assert response.status_code == 200
    assert response.json == {"documents": []}


def test_upload_missing_file(client):
    response = client.post("/api/documents/upload", data={})
    assert response.status_code == 400
    assert "error" in response.json


def test_delete_missing_document(client):
    response = client.delete("/api/documents/not-there")
    assert response.status_code == 404


def test_homepage_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"FileLens" in response.data
