from io import BytesIO

from werkzeug.datastructures import FileStorage

from src.services.errors import FileLensError
from src.services.document_service import DocumentService


class Dummy:
    pass


class Store:
    def __init__(self): self.deleted = []
    def delete_document(self, document_id): self.deleted.append(document_id)


def service(tmp_path):
    config = {"UPLOAD_FOLDER":tmp_path / "uploads", "REGISTRY_PATH":tmp_path / "registry.json",
              "ALLOWED_EXTENSIONS":{"pdf","txt","docx"}, "CHUNK_SIZE":100, "CHUNK_OVERLAP":10}
    config["UPLOAD_FOLDER"].mkdir()
    return DocumentService(config, Dummy(), Dummy())


def test_rejects_unsupported_file(tmp_path):
    doc = service(tmp_path)
    f = FileStorage(stream=BytesIO(b"hi"), filename="hello.exe")
    try: doc.ingest(f)
    except FileLensError as exc: assert exc.code == "unsupported_type"
    else: assert False, "unsupported file accepted"


def test_empty_file_rejected(tmp_path):
    doc = service(tmp_path)
    f = FileStorage(stream=BytesIO(b""), filename="empty.txt")
    try: doc.ingest(f)
    except FileLensError as exc: assert exc.code == "empty_file"
    else: assert False, "empty file accepted"


def test_text_without_searchable_content_rejected_and_cleaned_up(tmp_path):
    doc = service(tmp_path)
    f = FileStorage(stream=BytesIO(b" \n \t "), filename="blank.txt")
    try: doc.ingest(f)
    except FileLensError as exc: assert exc.code == "no_extractable_text"
    else: assert False, "blank text was indexed"
    assert list(doc.upload_dir.iterdir()) == []


def test_delete_removes_file_registry_and_vectors(tmp_path):
    doc = service(tmp_path)
    store = Store()
    doc.store = store
    document_id = "safe-id"
    internal_file = doc.upload_dir / f"{document_id}.txt"
    internal_file.write_text("private source", encoding="utf-8")
    doc._write({document_id:{"document_id":document_id, "filename":"note.txt", "file_type":"txt"}})
    doc.delete(document_id)
    assert store.deleted == [document_id]
    assert not internal_file.exists()
    assert doc.list_documents() == []
