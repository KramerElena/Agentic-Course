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
from pydantic import BaseModel, ValidationError

from crew import WinterTrip

PREFERENCE_SCOPE = "/travel-preferences"


class TripRequest(BaseModel):
    departure_date: date | None
    return_date: date | None
    one_way: bool | None
    origin: str | None
    destination: str | None
    activity: str | None
    flight_budget: str | None
    request_notes: str | None = None
    destination_needs_detail: bool | None = None

    def missing_details(self, today: date) -> list[str]:
        has_valid_departure = self.departure_date is not None and self.departure_date >= today
        has_valid_return = self.return_date is not None and (
            self.departure_date is None or self.return_date > self.departure_date
        )
        fields = [
            (self.origin, "departure city or airport"),
            (self.destination and not self.destination_needs_detail, "destination city or resort"),
            (has_valid_departure, "departure date"),
            (self.one_way or has_valid_return, "return date (or one-way)"),
        ]
        return [label for value, label in fields if not value]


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


def read_trip_request(
    trip: WinterTrip, message: str, conversation: str, today: date, saved: dict | None
) -> TripRequest | None:
    """Read new details from the message and merge them into the current trip."""
    result = trip.course_model().call([
        {"role": "system", "content": (
            f"Today is {today}. Extract the user's flight origin, chosen destination, trip activity, "
            "flight budget including currency, and travel dates. Resolve relative dates to ISO dates. "
            "When saved details are present, extract only new values or explicit corrections from the latest turn. "
            "Use the last assistant question to interpret a short answer. With no saved details, use earlier user turns too. "
            "A city in the country already specified as the destination may refine that destination. "
            "Do not treat it as the origin unless the user specifies that they are leaving from it. "
            "Set destination_needs_detail to true if the effective destination (new or saved) is only a country, "
            "a broad region, or an ambiguous name that cannot identify one place for flight and weather searches. "
            "Set it to false when the user identifies a specific city, resort, or airport. "
            "A broad period such as 'late December' or 'next week' is not an exact date. "
            "Write all text fields in English, transliterating place names as needed. "
            "In request_notes keep an English summary of extra instructions for this trip, such as "
            "the arrival airport, number of travelers, weather requirements, or an item to find. "
            "Preserve earlier notes unless the user changes them. "
            "Set absent values to null, including one_way unless the user specifies a one-way or round trip."
        )},
        {"role": "user", "content": (
            f"Saved details: {json.dumps(saved, ensure_ascii=False)}\n"
            f"Earlier conversation:\n{conversation}\n\nLatest user turn:\n{message}"
        )},
    ], response_model=TripRequest)
    try:
        update = result if isinstance(result, TripRequest) else TripRequest.model_validate_json(result)
    except (ValidationError, TypeError):
        return None
    if saved is None:
        return update
    return TripRequest.model_validate(saved | update.model_dump(exclude_none=True))


def remember_preference(preference: str) -> str:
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


def recall_preferences(message: str, trip: WinterTrip) -> tuple[str, str]:
    try:
        memory = preference_memory()
        if memory is None:
            return "(none recalled)", ""
        matches = memory.recall(message, scope=PREFERENCE_SCOPE, limit=3, depth="shallow")
        preferences = "\n".join(match.record.content for match in matches)
        if any("\u05d0" <= char <= "\u05ea" for char in preferences):
            preferences = trip.course_model().call([
                {"role": "system", "content": "Translate these saved travel preferences into English. Return only the translation."},
                {"role": "user", "content": preferences},
            ])
        return preferences or "(none recalled)", ""
    except Exception as error:
        return "(none recalled)", f"Travel preferences could not be recalled ({type(error).__name__}).\n\n"


def chat(message: str, history: list[dict]) -> str:
    return chat_with_trip(message, history, None)[0]


def chat_with_trip(message: str, history: list[dict], saved: dict | None) -> tuple[str, dict | None]:
    saved = saved if history else None
    command, _, preference = message.strip().partition(" ")
    if command.lower() == "/remember":
        return remember_preference(preference), saved

    today = date.today()
    user_turns = "\n".join(
        entry["content"] for entry in history
        if entry.get("role") == "user" and isinstance(entry.get("content"), str)
        and not entry["content"].strip().lower().startswith("/remember")
    )
    recent = "\n".join(
        f"{entry['role']}: {entry['content']}"
        for entry in history[-6:] if isinstance(entry.get("content"), str)
    )
    trip = WinterTrip()
    request = read_trip_request(trip, message, recent if saved else user_turns, today, saved)
    if request is None:
        return "I couldn't read the latest details. Please try rephrasing your last reply.", saved
    saved = request.model_dump(mode="json")
    missing = request.missing_details(today)
    if missing:
        confirmed = []
        if request.destination:
            confirmed.append(f"destination: {request.destination}")
        if request.origin:
            confirmed.append(f"departure city: {request.origin}")
        if request.departure_date and "departure date" not in missing:
            confirmed.append(f"departure date: {request.departure_date}")
        if request.return_date and "return date (or one-way)" not in missing:
            confirmed.append(f"return date: {request.return_date}")
        reply = "To start the search, I still need: " + ", ".join(missing) + "."
        if not request.departure_date or "return date (or one-way)" in missing:
            reply += " Please give specific dates, or a start date and the length of the stay."
        if confirmed:
            reply = "Details I have: " + "; ".join(confirmed) + ".\n\n" + reply
        return reply, saved

    preferences, memory_warning = recall_preferences(message, trip)
    inputs = {
        "today": today.isoformat(),
        "trip_request": request.model_dump_json(exclude={"destination_needs_detail"}),
        "preferences": preferences,
    }
    answer = trip.crew().kickoff(inputs=inputs).raw
    return memory_warning + answer, saved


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
        f"Plan a ski trip to Garmisch-Partenkirchen, flying from FRA to MUC, leaving {departure} and returning {home}, "
        "with a flight budget of EUR 600 for one adult. Check the forecast around "
        "Garmisch-Partenkirchen and tell me whether snow is expected. I can travel even "
        "without snow. Suggest what to pack and search the clothing catalog for a wool coat."
    )
    with gr.Blocks() as app:
        trip_state = gr.State(None)
        gr.ChatInterface(
            fn=chat_with_trip,
            title="Lab 9 · Winter Trip Planner",
            description="Find flight prices, weather forecasts, and clothing for your trip.",
            additional_inputs=[trip_state],
            additional_outputs=[trip_state],
            examples=[[example, None]],
        )
    app.launch(inbrowser=True, share=False)


if __name__ == "__main__":
    main()
