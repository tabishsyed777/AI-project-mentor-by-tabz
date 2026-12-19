# 🧭 AI Project Mentor by Tabz

A local AI learning companion that helps you build projects while understanding your code. Powered by **Ollama + Streamlit + SQLite**, without a third-party AI provider or API key.

## What you can do

- Turn an idea into a validated roadmap of 4–8 practical tasks.
- Learn the concepts needed for each task and check off progress.
- Ask for hints, explanations, or a walkthrough with project-aware chat.
- Submit code for feedback and suggested tests. Code is read, never executed.
- Keep learning notes and saved reviews; export a project as JSON.
- Return to saved projects and conversations after restarting the app.

## Start on your Mac

### 1. Install prerequisites

Install Python **3.10 or newer**, Git, and [Ollama](https://ollama.com/download). Open the Ollama application.

In Terminal, download a small coding model (one-time download):

```bash
ollama pull qwen2.5-coder:3b
```

You can use any installed chat model. Choose a smaller model if memory is limited. Larger models may give better plans but run more slowly. Model quality varies.

### 2. Download this project

```bash
git clone https://github.com/tabishsyed777/AI-project-mentor-by-tabz.git
cd AI-project-mentor-by-tabz
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 3. Launch

```bash
streamlit run app.py
```

Open **http://localhost:8501** if your browser does not open automatically.

### 4. Try your first project

1. Select an installed Ollama model in the sidebar.
2. Expand **Start a new project**.
3. Name it `Expense tracker` and describe: `Build a Python expense tracker that saves expenses and shows monthly totals`.
4. Choose **Beginner**, then generate the roadmap.
5. Attempt the first task. Use **Ask your mentor** when stuck, then paste your attempt into **Code review**.
6. Save what you learned in the journal and check off tasks you have verified.

For later sessions:

```bash
cd AI-project-mentor-by-tabz
source .venv/bin/activate
streamlit run app.py
```

Stop the app with **Control+C** in Terminal.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Cannot reach Ollama | Open the Ollama app, or run `ollama serve` in another Terminal. Click Refresh models. |
| No models listed | Run `ollama list`, download a model with `ollama pull MODEL`, then refresh. |
| Request times out | Use a smaller model or shorten your request. The generation timeout is 240 seconds. |
| Invalid roadmap | Retry; smaller models sometimes return the wrong JSON structure. No incomplete project is saved. |
| Port already used | Run `streamlit run app.py --server.port 8502`. |

## How it works

`app.py` provides the interface. `mentor.py` communicates with Ollama's `/api/tags` and `/api/chat` endpoints and validates roadmaps. `storage.py` saves projects, tasks, chat, and notes using parameterized SQLite queries.

Data is stored in `data/mentor.db` and excluded from Git. Back up that file with the app stopped to preserve all projects. The JSON export is for reading/backup; there is no import feature yet.

Optional environment variables:

```bash
export OLLAMA_HOST=http://localhost:11434
export MENTOR_DB=data/mentor.db
```

The server uses localhost by default and has no login system; use it as a personal local app. It sends prompts to the configured Ollama server. For fully local inference, choose a locally installed model rather than a cloud-backed model. Initial dependency and model downloads require internet; local inference works offline afterward. Avoid putting secrets into prompts or code snippets. AI feedback can be incorrect, so check suggested changes and run your own tests.

## Development checks

```bash
python -m unittest discover -s tests -v
python -m compileall -q app.py mentor.py storage.py
```

Tests mock Ollama; they do not require a running model. GitHub Actions runs the same checks plus a Streamlit UI smoke test on Python 3.10 and 3.12.

## License

MIT — see [LICENSE](LICENSE).

---

## Architecture & Repository Map

```mermaid
flowchart TD
    root["AI-project-mentor-by-tabz"]
    root --> n0["tests/ (2 files): Automated tests"]
    root --> n1[".github/ (1 files): GitHub Actions workflows"]
    root --> n2[".streamlit/ (1 files): Project file"]
    root --> n3["app.py: Application entrypoint"]
    root --> n4["mentor.py: Python source module"]
    root --> n5["requirements.txt: Python dependency manifest"]
    root --> ci[".github Workflows (CI)"]
```
