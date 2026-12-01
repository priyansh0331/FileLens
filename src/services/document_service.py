from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from pypdf import PdfReader
from werkzeug.utils import secure_filename

from .chunking_service import chunk_pages
from .errors import FileLensError


class DocumentService:
    def __init__(self, config, embeddings, store):
        self.config, self.embeddings, self.store = config, embeddings, store
        self.upload_dir = Path(config["UPLOAD_FOLDER"])
        self.registry_path = Path(config["REGISTRY_PATH"])

    def _read(self):
        if not self.registry_path.exists(): return {}
        try: return json.loads(self.registry_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            logging.exception("Could not read document registry")
            return {}

    def _write(self, docs):
        tmp = self.registry_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(docs, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.registry_path)

    def list_documents(self):
        docs = list(self._read().values())
        return sorted(docs, key=lambda d: d.get("uploaded_at", ""), reverse=True)

    def ingest(self, uploaded):
        original = (uploaded.filename or "").strip()
        safe = secure_filename(original)
        suffix = Path(safe).suffix.lower().lstrip(".")
        if not safe or suffix not in self.config["ALLOWED_EXTENSIONS"]:
            raise FileLensError("Only PDF, TXT, and DOCX files are supported.", "unsupported_type")
        raw = uploaded.read()
        if not raw: raise FileLensError("This file is empty.", "empty_file")
        digest = hashlib.sha256(raw).hexdigest()
        docs = self._read()
        duplicate = next((d for d in docs.values() if d.get("sha256") == digest), None)
        if duplicate: return {**duplicate, "status": "duplicate"}
        doc_id = str(uuid.uuid4())
        destination = self.upload_dir / f"{doc_id}.{suffix}"
        destination.write_bytes(raw)
        try:
            pages = self._extract(destination, suffix)
            chunks = chunk_pages(pages, self.config["CHUNK_SIZE"], self.config["CHUNK_OVERLAP"])
            if not chunks:
                raise FileLensError("No searchable text was found. Scanned/image-only PDFs need OCR, which FileLens does not include yet.", "no_extractable_text")
            chunk_ids = [f"{doc_id}:{i}" for i in range(len(chunks))]
            records = [{"chunk_id": cid, "text": item["text"], "metadata": {
                "document_id": doc_id, "filename": original[:500], "page": item["page"] or 0,
                "chunk_index": i, "file_type": suffix}} for i, (cid, item) in enumerate(zip(chunk_ids, chunks))]
            vectors = self.embeddings.embed_many([c["text"] for c in chunks])
            self.store.add(records, vectors)
            record = {"document_id": doc_id, "filename": original, "file_type": suffix,
                      "status": "indexed", "chunks": len(chunks), "sha256": digest,
                      "uploaded_at": datetime.now(timezone.utc).isoformat()}
            docs[doc_id] = record
            self._write(docs)
            return record
        except Exception:
            destination.unlink(missing_ok=True)
            raise

    def _extract(self, path: Path, suffix: str):
        try:
            if suffix == "txt":
                data = path.read_bytes()
                text = data.decode("utf-8-sig", errors="replace")
                return [{"text": text, "page": None}]
            if suffix == "pdf":
                reader = PdfReader(str(path))
                return [{"text": page.extract_text() or "", "page": i + 1} for i, page in enumerate(reader.pages)]
            doc = Document(str(path))
            lines = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                lines.extend(" | ".join(cell.text for cell in row.cells) for row in table.rows)
            return [{"text": "\n".join(lines), "page": None}]
        except FileLensError:
            raise
        except Exception as exc:
            logging.exception("Text extraction failed")
            raise FileLensError("File could not be read. Check that it is a valid, unencrypted document.", "extraction_error") from exc

    def delete(self, document_id: str):
        docs = self._read()
        record = docs.get(document_id)
        if not record:
            raise FileLensError("Document not found.", "document_not_found", 404)
        self.store.delete_document(document_id)
        ext = record.get("file_type", "")
        (self.upload_dir / f"{document_id}.{ext}").unlink(missing_ok=True)
        del docs[document_id]
        self._write(docs)
