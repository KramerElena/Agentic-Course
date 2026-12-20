# Lab 9 — Hierarchical CrewAI with Remote MCP Tools

Build a winter trip assistant. A manager coordinates three specialists who check flights, weather, and clothing. Follow the manager's delegation and the remote tool calls in the VS Code terminal.

In one chat request, tell the assistant what kind of trip you want, where you are flying from, your travel dates, how many people are flying, and your flight budget. For example, ask for a ski trip from Frankfurt to the Munich area next week for one adult with a flight budget of EUR 600. The assistant brings together available flights and their prices, the forecast for the destination, and a packing list based on the activity and forecast. Catalog links and prices appear when the clothing tool returns them, and clothing costs are listed separately from the flight budget.

## Run the lab

1. Download the entire `9_lab6` folder from GitHub. If you downloaded a ZIP, extract it first.
2. Open the extracted folder in VS Code with **File → Open Folder**, then choose **Terminal → New Terminal**. Check that the folder contains `main.py`, `pyproject.toml`, and `uv.lock`.
3. Run `uv --version`. If the command is unavailable, follow the [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/), then reopen the terminal.
4. Install the dependencies.

```powershell
uv sync
```

`uv sync` prepares the Python 3.12 environment and installs the versions in `uv.lock`.

### Connect to Ollama

- **Ollama runs on your computer.** Start Ollama and make sure `qwen4:35b-a3b` is available. The app uses `localhost` by default.
- **Ollama runs on the lab's Spark server.** Ask your instructor for the address. Replace the example hostname and set the address in the same PowerShell terminal before starting the app.

```powershell
$env:OLLAMA_BASE_URL = "http://SPARK_HOST:11434"
```

The three remote MCP tools require internet access.

### Start the chat

```powershell
uv run python main.py
```

Open the local Gradio address printed in the terminal. Select the sample request for Frankfurt to Munich, which uses upcoming dates. It asks for flights, the forecast around Garmisch-Partenkirchen, and a wool coat from the clothing catalog. Snow is optional in this example so students can explore the clothing tool even when the forecast shows no snowfall. To stop the app, press **Ctrl+C**. You can also run one request from the terminal with `uv run python main.py --ask "What details do you need to plan my winter trip?"`.

## Try CrewAI Memory

On the computer running Ollama for embeddings, install an embedding model with `ollama pull nomic-embed-text`. In the lab's `.env`, add `LAB9_EMBEDDING_MODEL=nomic-embed-text` and restart the chat. Embeddings use local Ollama by default. If the instructor provides an embedding server, also set `LAB9_EMBEDDING_BASE_URL` to its Ollama base URL.

1. Send `/remember I prefer direct flights.` in the chat.
2. Open a fresh chat and select the sample trip without repeating the preference. Compare how the recommendation handles direct flights. If there are no matching direct flights, the crew should explain what it found.
3. Check that the price and forecast still come from the current MCP calls.

The lab uses CrewAI's `Memory.remember()` and `Memory.recall()` in `main.py`. Saved preferences are shared by chats on the same local lab installation and persist in `.travel_memory`. Use classroom examples. Keep `LAB9_EMBEDDING_MODEL` unset to run without memory.

## Which servers provide the tools?

| Specialist | Remote MCP tool | What the tool returns |
| --- | --- | --- |
| Flight Specialist | [WhenToFly](https://github.com/dimabalony/whentofly-mcp), `search_flights` | Offers with prices for a route and travel date window. The manager checks the returned dates and compares prices with the flight budget. |
| Weather Specialist | [Open-Meteo MCP by Cyanheads](https://github.com/cyanheads/open-meteo-mcp-server), `openmeteo_get_forecast` | Daily minimum and maximum temperatures and expected snowfall at the destination. The lab maps candidate airports to nearby winter destinations and sends their coordinates. |
| Clothing Specialist | [within](https://shopwithin.co/agents), `search_pieces` | Clothing examples with prices, currencies, stock details, and product-page links where available. The specialist uses the chosen activity and forecast to decide what to search for. |

The providers document public access without credentials for these searches, with Open-Meteo intended for non-commercial use. The app exposes one read-only search per provider. Flights and clothing are priced separately. Choose near-term travel dates inside the forecast window for the hands-on activity.

### Verify the live MCP calls

Keep the VS Code terminal visible while the sample chat request runs. Look for `delegate_work_to_coworker`, `Agent Started`, and `Tool Execution Started` or `Tool Execution Completed`. Record the tool arguments and returned evidence. If a provider fails, record which result could not be verified.

## Project files

| File | Role |
| --- | --- |
| [main.py](main.py) | Loads configuration and runs the Gradio chat or a terminal request. |
| [crew.py](crew.py) | Loads each specialist and its MCP configuration and configures a custom manager with `Process.hierarchical`. |
| [agents.yaml](config/agents.yaml) and [tasks.yaml](config/tasks.yaml) | Define roles, MCP servers, four trip-planning tasks, and their context dependencies. |
| [pyproject.toml](pyproject.toml) and `uv.lock` | Define dependencies and lock their versions. |

## Class materials

- [Lecture notes](LECTURE.md) for explaining hierarchy, remote tools, and tracing.
- [Student worksheet](WORKSHEET.md) for running the assistant and examining its decisions in the terminal.
- [Printable comprehension questions and short code exercises in Hebrew](COMPREHENSION_QUESTIONS.pdf).
