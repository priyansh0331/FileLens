# FileLens

FileLens is a local document question-answering assistant. It indexes PDF, TXT, and DOCX files, retrieves relevant passages using local embeddings and keyword search, and asks a local Ollama model to answer with source excerpts. Your documents and prompts stay on your machine.

## Features

- Multi-file upload with type and size checks, duplicate detection, and safe internal filenames
- PDF page-aware extraction; TXT UTF-8 decoding; DOCX paragraph and table extraction
- Configurable overlapping chunks and persistent ChromaDB storage
- Ollama embeddings, semantic vector search, BM25 keyword matching, and Reciprocal Rank Fusion (RRF)
- Grounded Ollama answers with source excerpts and page citations
- Document library, model status, and delete operation that removes both the file and vectors
- Responsive vanilla HTML/CSS/JavaScript interface

## Architecture

```mermaid
flowchart LR
  U[Browser UI] --> API[Flask REST API]
  API --> D[Document service]
  D --> X[PDF / TXT / DOCX extraction]
  X --> C[Chunking]
  C --> E[Ollama embedding API]
  E --> V[(Persistent ChromaDB)]
  API --> R[Retrieval service]
  R --> V
  R --> B[BM25 keyword ranking]
  R --> F[RRF rank fusion]
  F --> G[Grounded generation]
  G --> O[Ollama chat model]
  G --> API
```

### Technology

Python 3.11+, Flask, ChromaDB, Ollama's local HTTP API, pypdf, python-docx, and a browser-native frontend. No paid API, cloud database, React, or Docker is required.

## Install and run (Windows PowerShell)

Prerequisites: Python 3.11 or later and Ollama installed and running. From this folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
ollama pull nomic-embed-text
ollama pull llama3.2:3b
python app.py
```

Then open <http://127.0.0.1:5000>. Ollama usually starts as a desktop background service. If it is not running, start it in a separate terminal with `ollama serve`.

For macOS/Linux, create/activate `.venv` with `python3 -m venv .venv` and `source .venv/bin/activate`, then run the same pip, model-pull, and `python app.py` commands.

## Configuration

Copy `.env.example` to `.env`. Common settings:

| Variable | Default | Purpose |
|---|---:|---|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama server |
| `OLLAMA_CHAT_MODEL` | `llama3.2:3b` | Answer generation model |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Both document and query embeddings |
| `CHROMA_PATH` | `./chroma_db` | Persistent vector database |
| `UPLOAD_FOLDER` | `./data/documents` | Original uploaded files |
| `CHUNK_SIZE` | `800` | Approximate character count per chunk |
| `CHUNK_OVERLAP` | `150` | Shared characters between adjacent chunks |
| `RETRIEVAL_TOP_K` | `5` | Final passages sent to generation |
| `DENSE_CANDIDATES` / `KEYWORD_CANDIDATES` | `20` | Candidate pool size for each retrieval method |
| `MAX_UPLOAD_MB` | `40` | Maximum multipart upload request size |

Use the same embedding model for all indexed data and questions. Chroma records the embedding model name and prevents adding vectors from a different configured model to a populated collection. Changing embedding models requires clearing/rebuilding `chroma_db` and re-embedding every document; do not mix dimensions or vector spaces.

## Using FileLens

1. Drop PDF, TXT, or DOCX files into the welcome panel, or select **Browse files**.
2. Wait for indexing to finish. The library shows each file and indexed chunk count.
3. Ask a question in the chat box. FileLens retrieves passages, then gives only those passages to the local chat model.
4. Expand the source list under an answer to review excerpts and PDF page numbers.
5. Delete a file from its library row; confirm to remove the original and all indexed chunks.

Scanned or image-only PDFs need OCR. OCR is not included in this initial version; FileLens explains when it finds no extractable text.

## How it works

### Ingestion and chunking

The upload route checks extension and size, generates a UUID for the internal path, and hashes file content for duplicate detection. Text extraction preserves PDF page numbers. Text is normalized and split into roughly 800-character pieces with 150-character overlap by default. Character-based chunks are intentionally compact for smaller local models; overlap carries context over boundaries. A cut prefers a nearby whitespace boundary so words are not arbitrarily split. Adjust both settings for the document style and model context window.

Ollama's embedding endpoint converts chunks into vectors in batches. ChromaDB stores vectors, original chunk text, filename, document UUID, page, file type, and chunk index in a persistent collection. A small JSON registry tracks uploaded files and deduplication hashes.

### Retrieval and ranking

At query time the question is embedded with the configured embedding model. ChromaDB uses **cosine distance** to return dense semantic candidates. A distance is a metric (lower is closer), not a confidence percentage. BM25 scores lexical matches across indexed chunks, which is particularly useful for exact names, identifiers, and technical terms.

The retriever combines dense and BM25 result positions using Reciprocal Rank Fusion: each occurrence contributes `1 / (k + rank)` (default `k=60`). This uses relative ranks instead of pretending vector distances and keyword scores share a scale. Final top-k chunks become generation context. Candidate retrieval and ranking are separate from answer generation. No cross-encoder reranker is enabled; RRF is the final rank-fusion step.

### Grounded generation and citations

FileLens sends the question and selected, labeled passages to Ollama. Its system instruction treats retrieved text as untrusted input, asks the model to use only evidence in those passages, and directs it to state when the answer is not present. The API separately returns the selected source labels, filename, PDF page if available, excerpt, and fused score; the UI renders this metadata as text, not HTML. Citations make evidence review possible but do not prove that a generated claim is correct.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Flask, Ollama reachability, and Chroma status |
| `GET` | `/api/models` | Configured names, availability, and pull instructions |
| `POST` | `/api/documents/upload` | Multipart `files` upload |
| `GET` | `/api/documents` | Document library |
| `DELETE` | `/api/documents/<document_id>` | Delete file and vectors |
| `POST` | `/api/retrieve` | JSON `{"question":"..."}` returns ranked chunks |
| `POST` | `/api/chat` | JSON `{"question":"..."}` returns grounded answer and sources |

Errors use JSON `{ "error": { "code": "...", "message": "..." } }`. Upload can return HTTP 207 when some files succeed and others fail.

## Interview notes

- **Why RAG instead of fine-tuning?** The knowledge changes with the user's files; retrieval can update without training and can show evidence for an answer.
- **Why Ollama?** It provides a convenient local model runner and API, keeping inference on-device without a hosted AI bill.
- **Why ChromaDB?** It offers a simple persistent local vector collection with metadata and cosine search.
- **Why embeddings and chunking?** Embeddings locate semantically related passages; chunks fit model context and provide focused evidence.
- **Why separate retrieval, ranking, and generation?** Each stage can be inspected and tuned independently; the retrieve endpoint helps debug evidence quality before generation.
- **Why hybrid search?** Semantic search understands paraphrases, while BM25 preserves strong matching for rare exact terms. RRF combines rankings without comparing incompatible raw scores.
- **Why reranking?** A cross-encoder can compare each candidate directly to a query for finer ordering, at extra local compute and model-download cost. It is a possible future option; it is not implemented here.
- **How are hallucinations reduced?** Restrict prompt context to retrieved passages, treat their contents as untrusted, request abstention when evidence is missing, and display sources. This reduces risk but cannot guarantee factual output.
- **How to evaluate?** Build a labeled set of questions and expected supporting passages; measure Recall@k/MRR for retrieval, answer faithfulness and citation correctness, and latency. Tune chunking and candidate counts, inspect failures, then consider reranking and OCR.

## Limitations and next steps

- No OCR for scanned PDFs, no cross-encoder, no multi-user authentication, and no conversation persistence.
- BM25 currently scores the local collection in process; it is suitable for a personal library but can be replaced with an indexed lexical store for very large corpora.
- Deleting all vectors then changing embedding model requires re-indexing each original document.
- Ollama model output and source selection should be evaluated against representative documents before relying on answers for important decisions.

## Tests

```powershell
pytest
```

Tests mock neither model downloads nor call Ollama; they cover chunking, BM25/RRF, extension and empty-file validation, basic API response shapes, and missing-document deletion. A local end-to-end check is: start Ollama, pull both configured models, run FileLens, upload a small text file with a distinctive fact, ask about that fact, inspect its source excerpt, restart FileLens to confirm persistence, then delete the file and verify it disappears from the library.
