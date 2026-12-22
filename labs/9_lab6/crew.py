"""Build a CrewAI team with a manager and three specialists."""

import os

from crewai import Agent, Crew, LLM, Process, Task
from crewai.project import CrewBase, agent, crew, task
from pydantic import model_validator


def prepare_mcp_arguments(tool):
    """Preserve the native tool schema while cleaning its outgoing arguments."""
    class MCPArguments(tool.args_schema):
        @model_validator(mode="before")
        @classmethod
        def omit_empty_options(cls, values):
            if not isinstance(values, dict):
                return values
            return {
                name: value for name, value in values.items()
                if name not in cls.model_fields
                or cls.model_fields[name].is_required()
                or not (value is None or isinstance(value, str) and value in {"None", "null"})
            }

        # Omit unset optional values instead of sending JSON null.
        def model_dump(self, **kwargs):
            kwargs.setdefault("exclude_none", True)
            return super().model_dump(**kwargs)

    if tool.name.endswith("_openmeteo_get_forecast"):
        class ForecastArguments(MCPArguments):
            def model_dump(self, **kwargs):
                arguments = super().model_dump(**kwargs)
                if arguments.get("start_date") or arguments.get("end_date"):
                    arguments.pop("forecast_days", None)
                    arguments.pop("past_days", None)
                return arguments

        tool.args_schema = ForecastArguments
    else:
        tool.args_schema = MCPArguments


class MCPSpecialist(Agent):
    def execute_task(self, task, context=None, tools=None):
        # In CrewAI 1.15.51, manager delegation calls execute_task directly.
        # Resolve the specialist's native MCP configuration on that path.
        if tools is None and self.mcps:
            tools = self.get_mcp_tools(self.mcps)
            for tool in tools:
                prepare_mcp_arguments(tool)
        return super().execute_task(task, context, tools)


@CrewBase
class WinterTrip:
    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    def course_model(self) -> LLM:
        url = os.getenv("OLLAMA_BASE_URL", "").strip() or "http://localhost:11434"
        model = os.getenv("OLLAMA_MODEL", "").strip() or "qwen4:35b-a3b"
        return LLM(
            model=f"ollama_chat/{model}",
            base_url=url.rstrip("/").removesuffix("/v1"),
            temperature=0.2,
            timeout=180,
        )

    @agent
    def flights(self) -> Agent:
        return MCPSpecialist(config=self.agents_config["flights"], llm=self.course_model())

    @agent
    def weather(self) -> Agent:
        return MCPSpecialist(config=self.agents_config["weather"], llm=self.course_model())

    @agent
    def clothing(self) -> Agent:
        return MCPSpecialist(config=self.agents_config["clothing"], llm=self.course_model())

    @task
    def check_flights(self) -> Task:
        return Task(config=self.tasks_config["check_flights"])

    @task
    def check_weather(self) -> Task:
        return Task(config=self.tasks_config["check_weather"])

    @task
    def recommend_clothing(self) -> Task:
        return Task(config=self.tasks_config["recommend_clothing"])

    @task
    def plan_trip(self) -> Task:
        return Task(config=self.tasks_config["plan_trip"])

    @crew
    def crew(self) -> Crew:
        # The manager is passed separately, leaving the three specialists in self.agents.
        manager = Agent(config=self.agents_config["manager"], llm=self.course_model())
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            manager_agent=manager,
            process=Process.hierarchical,
            verbose=True,
        )
