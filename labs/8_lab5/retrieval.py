"""Tools for the three independent retrieval tasks."""

import json
import math
import re
from hashlib import blake2b
from html import unescape
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import lancedb
from crewai.tools import BaseTool
from lancedb.pydantic import LanceModel, Vector
from pydantic import Field
from pypdf import PdfReader

DATA_DIR = Path(__file__).resolve().parent / "data"
SYLLABUS = DATA_DIR / "syllabus.pdf"
VECTOR_SIZE = 1024
VECTOR_RESULT_COUNT = 5
MAX_COSINE_DISTANCE = 0.92
FILE_RESULT_COUNT = 2


def terms(text: str) -> list[str]:
    return re.findall(r"[^\W_]{2,}", text.casefold())


def embed(text: str) -> list[float]:
    """Map tokens to a normalized feature-hashing vector."""
    vector = [0.0] * VECTOR_SIZE
    for token in terms(text):
        digest = blake2b(token.encode(), digest_size=4).digest()
        position = int.from_bytes(digest, "big") % VECTOR_SIZE
        vector[position] += 1

    norm = math.hypot(*vector)
    if norm == 0:
        return vector
    return [value / norm for value in vector]


class Passage(LanceModel):
    source: str
    text: str
    vector: Vector(VECTOR_SIZE)


def build_index(directory: Path):
    """Index both the example reference and the full text of the course syllabus."""
    reference = DATA_DIR / "course_reference.txt"
    paragraphs = reference.read_text(encoding="utf-8").strip().split("\n\n")
    passages = [(f"{reference.name} §{number}", text) for number, text in enumerate(paragraphs, 1)]

    for number, page in enumerate(PdfReader(SYLLABUS).pages, 1):
        text = page.extract_text()
        if not text.strip():
            raise ValueError(f"No extractable text in {SYLLABUS.name}, page {number}.")
        source = f"{SYLLABUS.name}, page {number}"
        for section in re.split(r"\n[ \t]*\n", text):
            section = section.strip()
            if section:
                passages.append((source, section))

    database = lancedb.connect(str(directory))
    return database.create_table(
        "course_reference",
        schema=Passage,
        data=[
            {"source": source, "text": text, "vector": embed(text)}
            for source, text in passages
        ],
        mode="overwrite",
    )


class VectorSearchTool(BaseTool):
    name: str = "search_vector_database"
    description: str = "Search the indexed course syllabus and reference using short Hebrew or English terms."
    result_as_answer: bool = True
    table: lancedb.table.Table = Field(exclude=True)

    def _run(self, query: str) -> str:
        vector = embed(query)
        if not any(vector):
            return "Vector database: no searchable terms."
        rows = self.table.search(vector).metric("cosine").limit(VECTOR_RESULT_COUNT).to_list()
        matches = []
        for row in rows:
            if row["_distance"] < MAX_COSINE_DISTANCE:
                matches.append(f"[{row['source']}] {row['text']}")
        return "\n\n".join(matches) or "Vector database: no matching passages."


class FileSearchTool(BaseTool):
    name: str = "search_assignment_file"
    description: str = "Search the bundled assignment brief with English keywords, such as 'submission'."
    result_as_answer: bool = True

    def _run(self, query: str) -> str:
        brief = DATA_DIR / "assignment_brief.txt"
        paragraphs = brief.read_text(encoding="utf-8").strip().split("\n\n")
        keywords = set(terms(query))

        sections = []
        matches = []
        for index, text in enumerate(paragraphs, 1):
            section = f"[{brief.name} §{index}] {text}"
            sections.append(section)
            score = len(keywords.intersection(terms(text)))
            if score:
                matches.append((score, section))

        if matches:
            matches.sort(key=lambda match: match[0], reverse=True)
            return "\n\n".join(section for _, section in matches[:FILE_RESULT_COUNT])

        # The bundled brief is short enough to return in full when exact keywords miss.
        return "No exact keyword match. Full assignment brief:\n\n" + "\n\n".join(sections)


class WebSearchTool(BaseTool):
    name: str = "search_wikipedia"
    description: str = "Search public English Wikipedia for technical keywords and return excerpts and URLs."
    result_as_answer: bool = True

    def _run(self, query: str) -> str:
        params = urlencode({"q": query.strip()[:180], "limit": 3})
        request = Request(
            f"https://en.wikipedia.org/w/rest.php/v1/search/page?{params}",
            headers={"User-Agent": "Braude-AgenticAI-Course/1.0 (classroom lab)"},
        )
        try:
            with urlopen(request, timeout=12) as response:
                pages = json.load(response)["pages"]
        except (URLError, TimeoutError, ValueError, KeyError):
            return "Wikipedia search is unavailable."
        results = []
        for page in pages:
            excerpt = unescape(re.sub(r"<[^>]*>", "", page.get("excerpt") or ""))
            url = "https://en.wikipedia.org/wiki/" + page["key"]
            results.append(f"{page['title']} ({url})\n{excerpt}")
        return "\n\n".join(results) or "Wikipedia: no matching pages."
