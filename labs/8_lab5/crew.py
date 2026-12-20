"""Classic CrewAI project wired to config/agents.yaml and config/tasks.yaml."""

import os

from crewai import Agent, Crew, LLM, Process, Task
from crewai.project import CrewBase, agent, crew, llm, task, tool

from retrieval import FileSearchTool, VectorSearchTool, WebSearchTool

DEFAULT_OLLAMA_URL = "http://localhost:11434"
OLLAMA_MODEL = "gpt-oss:120b"


@CrewBase
class AgenticRag:
    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    def __init__(self, table):
        self.table = table

    @llm
    def course_model(self) -> LLM:
        server_url = os.getenv("OLLAMA_BASE_URL", "").strip() or DEFAULT_OLLAMA_URL
        server_url = server_url.rstrip("/").removesuffix("/v1")
        return LLM(
            model=f"ollama_chat/{OLLAMA_MODEL}",
            base_url=server_url,
            temperature=0.2,
            timeout=180,
        )

    # Tool names here are referenced in agents.yaml.
    @tool
    def vector_search(self) -> VectorSearchTool:
        return VectorSearchTool(table=self.table)

    @tool
    def file_search(self) -> FileSearchTool:
        return FileSearchTool()

    @tool
    def web_search(self) -> WebSearchTool:
        return WebSearchTool()

    # Each method name matches an agent entry in agents.yaml.
    @agent
    def coordinator(self) -> Agent:
        return Agent(config=self.agents_config["coordinator"])

    @agent
    def vector_researcher(self) -> Agent:
        return Agent(config=self.agents_config["vector_researcher"])

    @agent
    def file_researcher(self) -> Agent:
        return Agent(config=self.agents_config["file_researcher"])

    @agent
    def web_researcher(self) -> Agent:
        return Agent(config=self.agents_config["web_researcher"])

    # CrewAI collects tasks in this order. The YAML specifies parallel work and context.
    @task
    def plan_search(self) -> Task:
        return Task(config=self.tasks_config["plan_search"])

    @task
    def search_vector(self) -> Task:
        return Task(config=self.tasks_config["search_vector"])

    @task
    def search_file(self) -> Task:
        return Task(config=self.tasks_config["search_file"])

    @task
    def search_web(self) -> Task:
        return Task(config=self.tasks_config["search_web"])

    @task
    def answer_question(self) -> Task:
        return Task(config=self.tasks_config["answer_question"])

    @crew
    def crew(self) -> Crew:
        return Crew(agents=self.agents, tasks=self.tasks, process=Process.sequential)
