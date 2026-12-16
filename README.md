# DocuQuery

DocuQuery is a FastAPI backend for asking questions about uploaded documents. It accepts text-based PDFs, plain text, and Markdown, and streams answers with citations to the source file and page.

## Getting started

Requires Python 3.13 or newer. From the repository root:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m uvicorn app.main:app --reload
```

Open the [interactive API docs](http://127.0.0.1:8000/docs). Create a session with `POST /sessions`, then pass the returned token in the `X-Session-Token` header when uploading with `POST /documents` and asking a question with `POST /query`.

The defaults work without an API key. Copy [`.env.example`](.env.example) to `.env` to customize settings.

## Current scope

The default embedder matches shared terms, and answers quote passages from the uploaded documents. Sessions and indexed documents are stored in memory and cleared on restart. Scanned PDFs require OCR.

## Semantic search

For semantic search in English, install the optional model and start the server with MiniLM:

```bash
python -m pip install -e ".[semantic]"
EMBEDDER=minilm python -m uvicorn app.main:app
```

The first start downloads [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2). Embeddings are computed locally. The similarity cutoff defaults to 0.30 for MiniLM and can be overridden with `MIN_SIMILARITY`.

## Tests

```bash
python -m pip install -e ".[dev]"
python -m pytest
```
