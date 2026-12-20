<p align="center">
  <img src="assets/04_agentic_ai.png" alt="Agentic AI course illustration" width="150">
</p>

# Lab 8 — Multi-Agents Agentic RAG with CrewAI

Build a course chat assistant that searches the syllabus, the assignment brief, and Wikipedia. The coordinator writes a search brief for each specialist and uses the results to answer with citations.

## What you will learn

- Configure CrewAI agents and tasks in YAML.
- Explain how a fixed RAG pipeline differs from retrieval initiated by an agent through a tool.
- Run independent searches in parallel and pass their results to the coordinator.
- Check that each answer cites a source that supports its claims.

## What makes this Multi-Agents Agentic RAG?

Retrieval-augmented generation (RAG) gives a language model evidence retrieved from a source while it answers a question. In a fixed RAG pipeline, application code searches a collection for each incoming question and adds the results to the answer prompt.

In this lab, the coordinator first interprets the question and writes a search brief for each specialist. Each specialist turns its brief into a query and can invoke its own CrewAI tool. The coordinator then receives the specialists' evidence and writes a cited answer. The YAML task definitions determine which searches can run in parallel and when synthesis starts.

1. **At startup**, the application reads the syllabus PDF, splits its text into passages, and stores each passage with its vector and page number in **LanceDB**, a local vector database that finds passages by comparing their vectors with the query vector.
2. **During a chat turn**, the vector researcher calls its search tool with a query it generated. The tool vectorizes that query and returns similar passages. The file and web researchers handle the other sources concurrently.
3. **After retrieval**, the coordinator uses the returned passages as evidence. For facts about this course, such as grading or duration, it relies on the syllabus and cites the relevant page.

## Run the lab

1. Download the entire `8_lab5` folder from GitHub. If you downloaded a ZIP, extract it first.
2. Open the extracted `8_lab5` folder in VS Code with **File → Open Folder**, then choose **Terminal → New Terminal**. Check that the folder contains `main.py`, `pyproject.toml`, and `uv.lock`.
3. Run `uv --version` to check that uv is installed. If the command is unavailable, follow the [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/), then reopen the terminal.
4. Run these commands in the lab folder:

```powershell
uv sync
uv run python main.py
```

`uv sync` installs Python 3.12 if needed and installs the lab packages in `.venv`. The syllabus is included in the lab folder. The app uses `gpt-oss:120b` on an Ollama server. Wikipedia search requires internet access.

### Connect to Ollama

- **Ollama runs on your computer.** Start Ollama and make sure `gpt-oss:120b` is available. The app uses `localhost` by default.
- **Ollama runs on the lab's Spark server.** Ask your instructor for the address reachable from your classroom computer. Set `OLLAMA_BASE_URL` in the same PowerShell terminal before starting the app. Replace the example hostname with the address you received.

```powershell
$env:OLLAMA_BASE_URL = "http://SPARK_HOST:11434"
uv run python main.py
```

Open the local Gradio URL printed in the terminal and try asking **How is the course grade calculated?** Stop the app with **Ctrl+C** in the terminal.

To run one question in the terminal:

```powershell
uv run python main.py --ask "What must I submit, and what is parallel retrieval?"
```

## How the crew works

| Component | What to read |
| --- | --- |
| Agents | [agents.yaml](config/agents.yaml) defines the coordinator and three specialist agents. |
| Tasks and dependencies | [tasks.yaml](config/tasks.yaml) assigns the tasks and defines their order, context, and asynchronous execution. |
| Crew wiring | [crew.py](crew.py) loads both YAML files with `@CrewBase`, binds each specialist to one tool, and creates the crew. |
| Retrieval | [retrieval.py](retrieval.py) contains the LanceDB vector search, the assignment-file keyword search, and the Wikipedia search. |
| Chat | [main.py](main.py) starts Gradio and passes the latest turn and recent chat history to the coordinator. |

The planning task completes first. Each specialist references that task and has `async_execution: true`, so CrewAI starts the three searches concurrently. The final task waits for all three by listing them in `context`. [CrewAI task configuration](https://docs.crewai.com/en/concepts/tasks#asynchronous-execution)

At startup, the app indexes all extractable text from the bundled [course syllabus](data/syllabus.pdf) and [course_reference.txt](data/course_reference.txt) in LanceDB. It uses feature-hashed token vectors and cosine similarity so the exercise runs without downloading an embedding model. Syllabus matches include their page number. The file tool searches [assignment_brief.txt](data/assignment_brief.txt) directly. The web tool searches English Wikipedia for public technical topics. For course facts such as duration and grading, the coordinator cites the syllabus.

## Practice

Complete the required activities in the [student worksheet](WORKSHEET.md).
For a printable set of discussion questions in Hebrew, open the [comprehension questions](COMPREHENSION_QUESTIONS.pdf).

### Optional extension: Put a citation next to every course claim

1. Ask **How is the course grade calculated?** Save the answer as your baseline.
2. Open [`config/tasks.yaml`](config/tasks.yaml). In the `description` of `answer_question`, add this instruction: **Place the syllabus page number immediately after each factual claim about the course. If the syllabus does not support a claim, omit it or say that the syllabus does not specify it.**
3. Restart the app and ask the exact same question. Compare which claims appear in both answers and where each answer puts its citations.
4. Open the cited page and check whether it supports each claim. Write one sentence explaining how the YAML edit affected the answer while the retrieval code stayed the same.
