# PolicyLens AI

PolicyLens AI answers questions about one policy or contract PDF at a time. It cites the physical PDF page and shows the exact extracted passage, with whitespace normalized. If no passage meets the evidence threshold, it responds with **Not found in document**.

## Run locally

Use Python 3.12 or newer. From the repository directory:

```sh
python -m venv .venv
```

Activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in a POSIX shell. Then run:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Select either public sample to try the app immediately, or upload a searchable PDF. Expand the source below an answer to confirm the page and quote. A chat message is always scoped to the currently selected PDF. Questions are answered independently.

### Strict-prompt local generation

The default mode extracts evidence directly and needs no downloaded model or API key. To exercise the strict answer-generation prompt, install Ollama, leave it running locally, and pull the model:

```powershell
ollama pull qwen2.5:3b
$env:POLICYLENS_OLLAMA_MODEL = "qwen2.5:3b"
python -m streamlit run app.py --server.address 127.0.0.1
```

On a POSIX shell, set the variable with `export POLICYLENS_OLLAMA_MODEL=qwen2.5:3b`. The app submits a strict context-only system prompt and the retrieved passages to the local Ollama API. The only accepted answer is a valid passage ID, or zero to decline. Application code looks up the quote and page itself. The API is pinned to loopback, with redirects and proxies disabled. If the model is unreachable, the UI reports a service error. Use a downloaded local model and keep Ollama cloud features disabled when handling sensitive documents.

## How it works

| Step | Implementation | Reason |
|---|---|---|
| Ingest | pypdf extracts text page by page. Chunks use about 500 regex tokens with 80-token overlap and never cross page boundaries. | A passage retains its physical PDF page even when a page is blank or a clause spans a chunk boundary. |
| Retrieve | Sparse TF-IDF vectors and cosine similarity rank the in-memory chunks. Passage-level term coverage filters weak matches. | Embeddings run locally in Python without credentials or a vector database. |
| Answer | Extractive mode returns the strongest eligible passage. Ollama mode makes a prompted selection from the same eligible passages. | Only indexed evidence can appear in an answer, and the application controls attribution. |
| Display | Streamlit handles uploads, per-session chat and expandable source quotes. | The evaluator can verify an answer directly against the PDF. |

The public PDF samples reproduce the Click BSD 3-Clause and Charset Normalizer MIT license texts. The app generates PDFs from the included text at runtime. Sample texts are sourced from the published Click 8.3.1 and Charset Normalizer 3.4.7 package distributions. [Click source](https://github.com/pallets/click) · [Charset Normalizer source](https://github.com/jawah/charset_normalizer)

## Tests and benchmark

```sh
python -m unittest discover -s tests -v
python evaluate.py --require-pass
python evaluate.py --model qwen2.5:3b
```

The committed [evaluation.json](evaluation.json) records a PDF-to-answer run in extractive mode. It had **10 correctly cited answers**, **5 correct abstentions**, and **0 unsupported answers** across 15 questions. Observed hallucination rates were 0/15 per question and 0/10 per returned answer. The evaluator compares the returned quote and page with reference evidence. It counts incorrect or irrelevant quotes and answers to unanswerable questions as unsupported. It reports missed answerable questions separately. The benchmark covers the two included licenses and does not estimate the rate for arbitrary policies or for the Ollama mode.

## Data handling and limits

- Uploads stay in server memory for the active session. The app does not persist uploaded files, build a shared index, or log question text. Switching documents clears the chat and replaces the index.
- The app requires no credentials. Git ignores environment files, Streamlit secrets, private keys and local PDFs. Streamlit telemetry is disabled and XSRF protection is enabled.
- Uploads are limited to 15 MB, 250 pages and two million extracted characters. Encrypted, unreadable and image-only PDFs receive an actionable message. Use OCR before uploading a scan.
- TF-IDF can miss paraphrases and can surface a related clause that fails to answer a question. Treat the quote as evidence and verify context when interpreting a policy. The app is designed for local evaluation and has no user authentication.

## Two-minute evaluator demo

1. Select the Click sample. Ask **What must source code redistributions retain?** Expand the source and point to PDF page 1.
2. Ask **What is the annual licensing fee in dollars?** Show the abstention.
3. Run `python evaluate.py --require-pass` and explain that the denominator includes all 15 questions. For strict-prompt generation, enable Ollama and repeat the two questions.
