# Instructor notes — Hierarchical crews and remote MCP tools

## 1. Compare the crew structures

In Lab 8, three retrieval tasks could overlap, and the answer task depended on their results. Lab 9 declares four tasks in YAML: check flights, check weather, recommend clothing, and combine the results. In the hierarchical process, the manager delegates each specialist task. The `context` lists carry earlier results forward. For example, the clothing task uses the flight and weather results to ground its advice. The weather specialist uses one MCP tool to find coordinates for the place requested by the traveler and another to fetch its forecast.

Open [crew.py](crew.py) and point out `Process.hierarchical`, `manager_agent`, and the three specialists. Open [tasks.yaml](config/tasks.yaml) and identify the requirements the manager checks: travel dates, flight budget and currency, weather preference, and packing advice.

### Why are there four tasks?

The workflow already specifies the order: check flights, check weather, recommend clothing, then combine the results. The `context` lists specify which earlier results each task receives. During the run, the manager turns each specialist task into a concrete request using the traveler's details. For example, it asks the weather specialist for the forecast at the ski area on the requested dates.

A fifth task would make a planning step explicit. Its output could be a plan that guides later decisions. For example, for a traveler with flexible destinations who requires snow, the plan might call for checking snowfall first and then searching for flights only to matching destinations. To use that plan, the workflow would also need to support choosing the order of the searches at runtime.

## 2. Follow a remote tool call

CrewAI asks the selected specialist's model to choose a tool and supply arguments. CrewAI discovers the configured tool over Streamable HTTP, calls it, and returns the result to the specialist. Ollama runs the language model. WhenToFly, Open-Meteo MCP, and within provide the flight, weather, and product data.

Open [agents.yaml](config/agents.yaml) and follow the flight specialist's MCP entry. The fragment after the hash selects one tool. Show which arguments come from the user or the manager. Explain that a product suggestion combines two kinds of information: what the agent thinks is appropriate to pack, and which actual product entries the catalog returned.

The specialist class in `crew.py` calls CrewAI's native MCP discovery when hierarchical delegation invokes a specialist directly. The tool schemas and their implementations come from the MCP servers. The flight, weather, and clothing tasks explain how to use those schemas for this trip.

## 3. Teach the evidence checks

Ask the class whether a flight within budget is enough to satisfy a request for snow. Have them identify the separate evidence needed for snowfall, and the distinction between forecast location and arrival airport. Discuss missing forecasts, sold-out clothing, distinct currencies, and cases where no candidate satisfies all constraints.

## 4. Follow execution in the terminal

Keep the VS Code terminal visible next to Gradio. Find the manager's delegation, the specialist that starts, and the remote tool's arguments and output or error. The provider runs its own implementation behind the MCP endpoint.

Repeat with a lower budget or a different weather preference. Ask what the manager changed and point to the evidence in the terminal. If a run does not delegate as expected, use that result to discuss how task instructions and the model's tool choices affect behavior.

## 5. Demonstrate CrewAI Memory

Follow the memory activity in [README.md](README.md). Show how `/remember` explicitly saves a preference and how a later request recalls preferences before kickoff, even with empty chat history. `tasks.yaml` receives the recalled text as context. Current fares and forecasts still come from MCP. A specific request such as “connections are fine this time” takes priority over the saved preference.

[CrewAI hierarchical process](https://docs.crewai.com/en/learn/hierarchical-process) · [Remote MCP tools in CrewAI](https://docs.crewai.com/en/mcp/overview)
