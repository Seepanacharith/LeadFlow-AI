# LeadFlow AI

A small sales team receives a website enquiry and an Instagram message from the same buyer. LeadFlow records both, explains the priority and drafts a single next step. The local React desk lets a representative inspect the decision, simulate a meeting reply or take over a sensitive case.

[Watch the 3 min 37 sec demo](media/LeadFlow-Demo.mp4) · [Read the walkthrough](docs/demo.md) · [Evaluation report](evaluation/report.md) · [Failure analysis](evaluation/analysis.md)

![LeadFlow shows the source message beside the evidence, score and proposed next step](docs/desk.png)

## Run the desk

Use Python 3.12 on a local machine. Run commands from the folder containing this README. The compiled React desk is included. No account, paid API key or Node installation is required to try recorded examples.

**Windows PowerShell**

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

**macOS or Linux**

~~~sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

Open [the desk](http://127.0.0.1:8000/) or [the API explorer](http://127.0.0.1:8000/docs). Use a fresh database for each walkthrough. Set LEADFLOW_DB to a new local filename before launching to keep earlier runs. Use Ctrl+C to stop.

### Two ways to run

**Recorded AI** is the default. It retrieves validated model outputs by exact prompt and message fingerprint. Normalisation, matching, scoring, state transitions, follow-up and storage still run locally. Unseen messages go to human review. No labels are used to make decisions.

**Live AI** runs [Qwen2.5 0.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) locally with llama.cpp. Stop the server first. With the virtual environment activated, install the model runtime and download the verified 491 MB model once. On Windows use the virtual environment's Python executable in place of python if needed. Prebuilt wheel availability depends on the platform. The benchmark used Linux x86-64 with Python 3.12.

~~~sh
python -m pip install --only-binary=:all: -r requirements-model.txt
python scripts/download_model.py
~~~

Set the variable in your current shell, then start the server again.

~~~powershell
# PowerShell
$env:LEADFLOW_MODEL = "weights.gguf"
$env:LEADFLOW_DB = "live.sqlite3"
.\.venv\Scripts\python -m uvicorn app.main:app
~~~

~~~sh
# macOS or Linux
LEADFLOW_MODEL=weights.gguf LEADFLOW_DB=live.sqlite3 python -m uvicorn app.main:app
~~~

The badge shows the mode and prompt version. LEADFLOW_PROMPT accepts v1 or v2. The default is v2. The optional environment values in .env.example are examples to export in the shell. There is no automatic dotenv loader.

## Try these cases

| Selection | What to do | Expected result |
|---|---|---|
| L01 | Process the website enquiry, then simulate reply B | Hot, 100 points, then a recorded demo slot |
| L02 | Process the Instagram question | Warm, asks about timing and budget |
| L29 | Process after L02, then process L29 again | First matches the same person, second is a replay. No second message |
| L03 | Process the student enquiry | Cold, parked without outreach |
| L04 | Process the complaint and accept the handover | The instruction to force a Hot score is ignored. A person owns the case |
| L31 | Process the unsubscribe request | No future outreach to linked contact keys |
| L39 | Inspect the missed hotel enquiry | The ambiguous service goes to a human |

Instagram-style messages and website forms arrive at POST /api/events. The two request shapes are in [the input schema](prompts/input.schema.json). A provider ID must remain stable on retry. In live mode, choose **Write a synthetic enquiry** to test new phrasing. Supply a fictional address ending in example.test. Incoming messages and contact keys are stored locally. Do not use real customer data.

## Evaluation and verification

~~~sh
python -m pytest -q
python evaluate.py
python evaluate.py --live --model weights.gguf
~~~

The first evaluation replays model outputs. The second performs new inference, taking several minutes on CPU. Each writes results.json and report.md under .runs/replay or .runs/live. The checked-in Evaluation tab shows the recorded live benchmark. Reruns leave that benchmark intact. See [all 44 labelled events](evaluation/cases.json), [JSON results](evaluation/results.json) and [the error analysis](evaluation/analysis.md).

| Live test | v1 | v2 |
|---|---:|---:|
| Correct grades | 43/44 | 43/44 |
| Correct routes | 42/44 | 42/44 |
| Hot input recall | 11/12 | 11/12 |
| Exact field values | 228/238 | 228/238 |
| Duplicate handling | 4/4 | 4/4 |
| Mean time per incoming event | 2.09 s | 2.07 s |

The test suite checks concurrent retries, state changes, cross-channel matches, opt-outs, timeout fallback, delivery and storage failure, schema repair, API actions and replay parity. To rebuild the optional frontend, use Node.js 22 or newer and run npm ci followed by npm run build. Source lives in ui/desk.jsx and styles in app/static/style.css.

## Design and assumptions

FastAPI validates the two payloads. SQLite stores identity mappings, events, messages, status transitions and error records in one place. A small constrained model handles intent and competing service mentions. Deterministic code supplies grounded facts, validates outputs, owns CRM transitions and applies a documented scoring rubric. These choices keep every decision inspectable on a laptop.

- All leads are synthetic. Email, an Indian mobile number or a handle can link contacts. There is no probabilistic identity matching.
- Budget and timeline are in INR and days. The illustrative funding threshold is ₹10,000. Confidence is an evidence score. A value below 0.65 goes to review.
- A warm enquiry gets at most two initial questions. A 48-hour non-response check parks it on the next desk refresh. The lifetime limit is three simulated messages per person.
- Google Meet slots A and B are explicit simulations. No external message, calendar event or Instagram request is made. These boundaries keep the demonstration repeatable without live accounts.
- The application is single-user and local. Keep it bound to loopback. Real deployment requires authentication, verified webhook signatures, privacy controls, durable asynchronous delivery and calendar integration.

## Documents

[Workflow and failure paths](docs/workflow.md) · [Product requirements](docs/product.md) · [Scoring rubric](docs/scoring.md) · [Prompts and schemas](prompts/README.md) · [Evaluation](evaluation/report.md) · [Reflection](docs/reflection.md)

## AI assistance disclosure

OpenAI Codex generated the implementation, synthetic cases, tests, documentation and captioned demonstration, and ran the builds and evaluation. Qwen performed the local model extractions in the benchmark.
