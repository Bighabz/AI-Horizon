# AI Horizon

AI Horizon helps answer a practical question: **how is AI changing the work people do in cybersecurity?**

It collects research papers, articles, videos, and learning resources, then connects them to cybersecurity job tasks. Researchers can review the evidence, students can explore job roles, and an AI assistant helps explain what the findings mean.

The project is part of NSF-funded research at California State University, San Bernardino, led by Dr. Vincent Nestler. I worked on it as a research assistant and built the data pipeline, this backend, and the public website.

**[Open the live site](https://www.aihorizonproject.com/)** · [Run the backend](#run-it-locally) · [Backend guide](ai-horizon-python/ai-horizon-python/README.md)

## What it does

| Feature | What someone can use it for |
| --- | --- |
| **Explore cybersecurity roles** | Browse work roles and see how much evidence and how many learning resources are linked to each. |
| **Search the evidence** | Find the papers, articles, and other sources instead of relying on an AI answer alone. |
| **Ask the assistant** | Ask about roles, skills, and careers. Answers draw on the project's research collection and link to sources in it. |
| **Add research** | Submit a web page or YouTube link, or upload a PDF or Word document, for text extraction and classification. |
| **Suggest related job tasks** | The model proposes tasks from the Department of Defense Cyber Workforce Framework (DCWF) for each item. A person should check them. |
| **Keep collecting evidence** | Read chosen security news and blog feeds, skip duplicates, and send new articles through the same process. |

For example, a researcher could submit an article about an AI tool that reviews security alerts, see which tasks it relates to, and read why the model says it helps an analyst.

## How the classifications work

| Label | Meaning |
| --- | --- |
| **Replace** | The evidence suggests AI could perform the task. |
| **Augment** | AI helps a person do the task. |
| **Remain Human** | Human judgment, responsibility, or contact stays central. |
| **New Task** | AI creates work that was not part of the role before. |

These labels organize research for review. They do not predict that a whole job will disappear, and a person still needs to check what the model suggests.

## How it is built

| Part | Technology |
| --- | --- |
| API (this repository) | Python and FastAPI |
| AI model and document search | Google Gemini and Gemini File Search |
| Database | PostgreSQL, or a local JSON file for a first try |
| Website | Next.js, in a separate private repository |
| Hosting | A Debian Linux server I run, with Caddy for HTTPS |

Some of the engineering work in this repository:

- **Reading sources:** web pages, PDFs, Word files, and YouTube videos. Video text comes from captions first, with two fallbacks when captions are blocked.
- **Safe link handling:** submitted links are checked so the server cannot be pointed at private network addresses.
- **Protected admin routes:** administration needs a key, and the public health check returns only a status.
- **Tests that run offline:** they cover feeds, duplicates, link checks, video text, library filters, the assistant's search, and API privacy, with no API key needed.

## Run it locally

You need **Git, Python 3.11 or later**, and a Gemini API key for the AI features.

```bash
git clone https://github.com/Bighabz/AI-Horizon.git
cd AI-Horizon/ai-horizon-python/ai-horizon-python
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on macOS or Linux, or `.\.venv\Scripts\Activate.ps1` in Windows PowerShell. Then:

```bash
python -m pip install -r requirements.txt
python -c "from pathlib import Path; import shutil; p=Path('.env'); shutil.copyfile('.env.example',p) if not p.exists() else None"
```

Open `.env` and fill in `GEMINI_API_KEY`. For a first run, leave `DATABASE_URL` empty to use the JSON file, and clear the example File Search store names. To see the interactive API pages, add the line `ENABLE_API_DOCS=1`; they are off by default.

```bash
python -m uvicorn src.api.main:app --reload --port 8005
```

- **http://localhost:8005** opens the included interface, an earlier version of the website.
- **http://localhost:8005/api/health** shows that the server is running.
- **http://localhost:8005/docs** lists every route, if you turned it on.

AI requests use your own Gemini account and may cost money. Search and chat over the full research collection need your own File Search stores; the [backend guide](ai-horizon-python/ai-horizon-python/README.md) explains how to create them.

## Run the tests

From the backend directory:

```bash
python -m pytest tests/ -q
```

## About the wider project

[The AI Horizon at CSUSB](https://theaihorizon.org/) is the research initiative's own website, run by the university team. To report a security problem in this code, see [SECURITY.md](SECURITY.md).
