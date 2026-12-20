"""Run the Lab 8 chat or ask a single question from the terminal."""

import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

import gradio as gr

from crew import AgenticRag
from retrieval import build_index

RECENT_MESSAGE_COUNT = 6
MAX_HISTORY_MESSAGE_LENGTH = 1200


def ask(table, question: str, history: list[dict]):
    messages = []
    for message in history[-RECENT_MESSAGE_COUNT:]:
        content = message.get("content")
        if isinstance(content, str):
            excerpt = content[:MAX_HISTORY_MESSAGE_LENGTH]
            messages.append(f"{message['role']}: {excerpt}")

    inputs = {
        "question": question,
        "history": "\n".join(messages) or "(first question)",
    }
    crew = AgenticRag(table).crew()
    return crew.kickoff(inputs=inputs)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ask", help="Run one question without launching the chat.")
    args = parser.parse_args()

    with TemporaryDirectory(prefix="agentic-rag-") as directory:
        table = build_index(Path(directory))

        def chat(message: str, history: list[dict]) -> str:
            return ask(table, message, history).raw

        if args.ask is not None:
            print(chat(args.ask, []))
            return

        interface = gr.ChatInterface(
            fn=chat,
            title="Lab 8 · Multi-Agents Agentic RAG",
            description="Ask about RAG or the assignment. Technical search terms may be sent to Wikipedia.",
            examples=[
                "How is the course grade calculated?",
                "What must I submit for the Multi-Agents Agentic RAG assignment, and how does vector search work?",
                "What does retrieval-augmented generation add to a language model?",
            ],
        )
        interface.launch(inbrowser=True, share=False)


if __name__ == "__main__":
    main()
