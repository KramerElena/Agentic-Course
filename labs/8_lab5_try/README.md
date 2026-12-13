# Lab 8 — CrewAI Practice

In [the notebook](8_lab5_try_crewai.ipynb), two agents turn course notes into a study guide. The exercise adds a third agent to review the result.

## 1. Install the Python dependencies

Install `uv`, VS Code, and the Python and Jupyter extensions by following the [course setup guide](../../README.md). From the course root, enter the lab folder and sync:

```powershell
cd labs/8_lab5_try
uv sync
```

`uv sync` downloads Python 3.12 if needed and installs the packages from the lab's `uv.lock`, including CrewAI, LiteLLM, and the Jupyter kernel. It creates `labs/8_lab5_try/.venv` because CrewAI and the course project require different versions of Pydantic.

## 2. Choose an Ollama server

**Course server.** The notebook connects to `http://100.126.157.125:11434` and uses `gpt-oss:120b` by default. The first code cell checks the server and model before starting the crew. To use another server or model for this lab, set `CREWAI_OLLAMA_BASE_URL` or `CREWAI_OLLAMA_MODEL` in the course-root `.env`.

**Local Ollama.** Install and start [Ollama](https://ollama.com/download), then download the model in PowerShell:

```powershell
ollama pull qwen2.5:3b
ollama list
```

To use local Ollama, add these settings to the course-root `.env`:

```dotenv
CREWAI_OLLAMA_BASE_URL=http://localhost:11434
CREWAI_OLLAMA_MODEL=qwen2.5:3b
```

Use the Ollama model tag alone, for example `qwen2.5:3b`. The notebook adds the `ollama/` provider prefix. Ollama setup for this lab requires no OpenAI API key.

## 3. Run the notebook in VS Code

1. Open [8_lab5_try_crewai.ipynb](8_lab5_try_crewai.ipynb).
2. Choose **Select Kernel → Python Environments** and select the interpreter at `labs/8_lab5_try/.venv/Scripts/python.exe` on Windows or `labs/8_lab5_try/.venv/bin/python` on macOS/Linux.
3. Run the cells from top to bottom. You should see the analyst's three bullets and a formatted study guide with a self-check question.

If the import fails, check that the selected kernel is the lab's Python 3.12 environment. If the crew cannot reach Ollama or reports a missing model, check the server address and the exact model tag. For local Ollama, compare it with `ollama list`.
