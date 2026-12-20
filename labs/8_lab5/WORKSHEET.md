# Lab 8 — Multi-Agents Agentic RAG with CrewAI

**Student worksheet**

Run the course assistant, verify its citations, and compare what happens when its three retrieval tasks run at the same time or one at a time.

## 1. Run the app and verify a citation

Open a terminal in the `8_lab5` folder and run the following commands. See the [README](README.md) for the full setup instructions.

If Ollama runs on the lab's Spark server, first follow the [connection instructions](README.md#connect-to-ollama) in the same terminal.

```powershell
uv sync
uv run python main.py
```

In the chat, ask **“How is the course grade calculated?”** Choose one claim from the answer and open the cited page of the [syllabus](data/syllabus.pdf). Record the claim, the page number, and the line that supports it. If the citation is missing or the page does not support the claim, record what you found.

In one sentence, explain when the app builds the vector database and what it computes again when a new question arrives.

## 2. Follow the task flow

Open [`config/tasks.yaml`](config/tasks.yaml) and answer:

1. Which agent runs `plan_search`, and what does it pass to the three retrieval tasks?
2. Which setting lets the retrieval tasks run at the same time?
3. Which field tells `answer_question` to use the results from all three retrieval tasks?

Use [`config/agents.yaml`](config/agents.yaml) to match each retrieval agent to its tool: vector database search, assignment file search, or Wikipedia search.

## 3. Compare concurrent and sequential retrieval

Both runs use `Process.sequential` in [`crew.py`](crew.py). Change only the scheduling of the three retrieval tasks in `tasks.yaml`.

Use this question in both runs:

> How is the course grade calculated, what must I submit for the Multi-Agents Agentic RAG assignment, and what is retrieval-augmented generation? Cite a source for each part of your answer.

1. **Parallel retrieval.** Check that `search_vector`, `search_file`, and `search_web` each have `async_execution: true`. Start a new chat, submit the question, and save the answer.
2. **Sequential retrieval.** Set `async_execution: false` for those three tasks. Keep their `context` fields as they are. Stop the app with **Ctrl+C** and restart it with `uv run python main.py`. In a new chat, ask the same question and save the answer.
3. Fill in the table. If an answer is missing a source for one of its claims, write **Missing**.

| What did you observe? | Parallel retrieval | Sequential retrieval |
| --- | --- | --- |
| Source for the course grade | | |
| Source for the submission requirements | | |
| Source for the RAG explanation | | |

Explain what changed in the task schedule and what the final task still waits for. Did both answers cite evidence for the same facts?

## 4. Submit your findings

- Submit the two chat transcripts, the completed table, and your answers to the questions above.
- Choose one claim supported by a local source and one claim supported by a web source. For each, give the page, section, or URL and explain in one sentence how it supports the claim.
- Restore `async_execution: true` for all three retrieval tasks.

## 5. Rephrase the question about grading

After restoring parallel retrieval, restart the app. In a new chat, ask the grading question from Section 1 in different words. Check whether the two answers cite the same syllabus page and whether both citations support the answer. Include your rephrased question, the two citations (or note any missing citation), and one sentence explaining how wording might affect retrieval.
