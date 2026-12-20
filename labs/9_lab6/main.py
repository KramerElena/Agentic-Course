"""Launch the winter trip planner or send one request from the terminal."""

import argparse
import json
import os
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from urllib.request import Request, urlopen

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

import gradio as gr
from crewai import Memory

from crew import WinterTrip

DESTINATIONS = """\
INN: Innsbruck / Kühtai, latitude 47.211, longitude 11.023
SZG: Salzburg / Flachau, latitude 47.344, longitude 13.392
GVA: Geneva / Chamonix, latitude 45.923, longitude 6.869
MUC: Munich / Garmisch-Partenkirchen, latitude 47.492, longitude 11.095
"""

PREFERENCE_SCOPE = "/travel-preferences"


@lru_cache(maxsize=1)
def preference_memory() -> Memory | None:
    model = os.getenv("LAB9_EMBEDDING_MODEL", "").strip()
    if not model:
        return None
    base_url = os.getenv("LAB9_EMBEDDING_BASE_URL", "http://localhost:11434").rstrip("/")

    def embed(texts: list[str]) -> list[list[float]]:
        request = Request(
            f"{base_url}/api/embed",
            data=json.dumps({"model": model, "input": texts}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=10) as response:
            return json.load(response)["embeddings"]

    return Memory(
        storage=str(Path(__file__).with_name(".travel_memory")),
        embedder=embed,
        consolidation_threshold=1.0,
    )


def chat(message: str, history: list[dict]) -> str:
    command, _, preference = message.strip().partition(" ")
    if command.lower() == "/remember":
        preference = preference.strip()
        if not preference:
            return "Usage: /remember I prefer direct flights."
        try:
            memory = preference_memory()
            if memory is None:
                return "Set LAB9_EMBEDDING_MODEL in .env and restart the app to enable memory."
            memory.remember(preference, scope=PREFERENCE_SCOPE, categories=["preference"], importance=0.8)
        except Exception as error:
            return f"Could not save the preference ({type(error).__name__}). Check the embedding server."
        return f"Saved travel preference: {preference}"

    preferences = []
    memory_warning = ""
    try:
        memory = preference_memory()
        if memory is not None:
            preferences = [match.record.content for match in memory.recall(
                message, scope=PREFERENCE_SCOPE, limit=3, depth="shallow"
            )]
    except Exception as error:
        memory_warning = f"Travel preferences could not be recalled ({type(error).__name__}).\n\n"

    recent = "\n".join(
        f"{entry['role']}: {entry['content']}"
        for entry in history[-6:] if isinstance(entry.get("content"), str)
    )
    inputs = {
        "question": message,
        "history": recent or "(first request)",
        "today": date.today().isoformat(),
        "destinations": DESTINATIONS,
        "preferences": "\n".join(preferences) or "(none recalled)",
    }
    answer = WinterTrip().crew().kickoff(inputs=inputs).raw
    return memory_warning + answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ask", help="Run one request without launching Gradio.")
    args = parser.parse_args()
    if args.ask is not None:
        print(chat(args.ask, []))
        return

    departure = date.today() + timedelta(days=4)
    home = departure + timedelta(days=3)
    example = (
        f"Check a winter trip from FRA to MUC, leaving {departure} and returning {home}, "
        "with a flight budget of EUR 600 for one adult. Check the forecast around "
        "Garmisch-Partenkirchen and tell me whether snow is expected. I can travel even "
        "without snow. Suggest what to pack and search the clothing catalog for a wool coat."
    )
    gr.ChatInterface(
        fn=chat,
        title="Lab 9 · Winter Trip Planner",
        description="Find a destination using flight prices, weather forecasts, and clothing catalogs.",
        examples=[example],
    ).launch(inbrowser=True, share=False)


if __name__ == "__main__":
    main()
