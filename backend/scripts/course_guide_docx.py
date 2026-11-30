"""Builds the "How this course works" guide for every SWAYAM Plus course.

Reads the front section of each learner pack and the learner-facing parts of the
course plan, where one exists, and merges them into course.guide in the seed data.
Run it after any of the parse_*_docx.py scripts, since those rewrite the seed file.

Usage:
    ./venv/bin/python scripts/course_guide_docx.py
"""

import html
import json
import os
import re
from dataclasses import dataclass, field
from itertools import takewhile

import docx
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BACKEND_DIR, "data")
DOWNLOADS = os.path.expanduser("~/Downloads")

CODE_FONTS = {"Consolas", "Courier New", "Courier", "Menlo", "Monaco", "Source Code Pro"}
TEAM_NOTE = re.compile(r"^Note for the course team", re.IGNORECASE)
LIST_PREFIX = re.compile(r"^(?:\d+\.|[•☐▪\-–])\s+")


@dataclass
class Element:
    kind: str
    text: str = ""
    style: str = ""
    is_list: bool = False
    is_code: bool = False
    rows: list[list[str]] = field(default_factory=list)

    @property
    def heading_level(self) -> int | None:
        match = re.match(r"^Heading (\d)", self.style)
        return int(match.group(1)) if match else None

    @property
    def clean(self) -> str:
        return LIST_PREFIX.sub("", self.text).strip()


def _clean_text(text: str) -> str:
    return re.sub(r"[ \t\u00a0]+", " ", text).strip()


def load_elements(path: str) -> list[Element]:
    document = docx.Document(path)
    elements: list[Element] = []
    for child in document.element.body.iterchildren():
        if child.tag == qn("w:p"):
            paragraph = Paragraph(child, document)
            text = _clean_text(paragraph.text)
            if not text:
                continue
            numbered = child.pPr is not None and child.pPr.numPr is not None
            fonts = {run.font.name for run in paragraph.runs if run.text.strip()}
            elements.append(Element(
                kind="p",
                text=text,
                style=paragraph.style.name,
                is_list=numbered or "List" in paragraph.style.name or bool(LIST_PREFIX.match(text)),
                is_code=paragraph.style.name == "Code" or (bool(fonts) and fonts <= CODE_FONTS),
            ))
        elif child.tag == qn("w:tbl"):
            rows = [[_clean_text(cell.text) for cell in row.cells] for row in Table(child, document).rows]
            elements.append(Element(kind="tbl", rows=rows))
    return [el for el in elements if not (el.kind == "p" and TEAM_NOTE.match(el.text))]


def _sections(block: list[Element], level: int) -> dict[str, list[Element]]:
    sections: dict[str, list[Element]] = {}
    current: list[Element] | None = None
    for el in block:
        if el.kind == "p" and el.heading_level == level:
            current = sections.setdefault(el.text.rstrip(":"), [])
        elif current is not None:
            current.append(el)
    return sections


def _pick(sections: dict[str, list[Element]], *prefixes: str) -> list[Element]:
    for title, block in sections.items():
        if any(title.lower().startswith(prefix.lower()) for prefix in prefixes):
            return block
    return []


def _paragraphs(block: list[Element]) -> list[str]:
    return [el.clean for el in block if el.kind == "p"]


def _table(block: list[Element]) -> list[list[str]]:
    return next((el.rows for el in block if el.kind == "tbl"), [])


def _md_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _to_markdown(block: list[Element]) -> str:
    parts: list[str] = []
    for el in block:
        if el.kind == "tbl":
            header, *body = el.rows
            lines = ["| " + " | ".join(_md_cell(c) for c in header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
            lines += ["| " + " | ".join(_md_cell(c) for c in row) + " |" for row in body]
            parts.append("\n".join(lines))
        elif el.is_code:
            parts.append(f"```bash\n{el.text}\n```")
        elif el.is_list:
            parts.append(f"* {el.clean}")
        else:
            parts.append(el.text.replace("In this pack, ", "In the readings, "))
    return "\n\n".join(parts)


def _safety_rules(block: list[Element]) -> list[dict[str, str]]:
    rules = []
    for text in _paragraphs(block):
        title, _, detail = text.partition(". ")
        rules.append({"title": f"{title}." if detail else text, "text": detail})
    return rules


def _live_sessions(text: str) -> tuple[list[dict], str]:
    sessions, note = [], []
    for sentence in re.split(r"(?<=\.)\s+", text):
        match = re.match(r"^Live session\s+(\d+)\s+in Week\s+(\d+)\b", sentence, re.IGNORECASE)
        if match:
            sessions.append({"number": int(match.group(1)), "week": int(match.group(2)), "text": sentence})
        elif sentence.strip():
            note.append(sentence.strip())
    return sessions, " ".join(note)


def pack_front(elements: list[Element]) -> list[Element]:
    start = next(i for i, el in enumerate(elements) if el.kind == "p" and el.text == "How this course works")
    end = next(
        i for i, el in enumerate(elements[start + 1:], start + 1)
        if el.kind == "p" and el.heading_level in (1, 2) and el.text.startswith("Module ")
    )
    return elements[start + 1:end]


def pack_guide(elements: list[Element]) -> dict:
    front = pack_front(elements)
    sections = _sections(front, 3)
    intro_block = [el for el in front[: next((i for i, el in enumerate(front) if el.heading_level == 3), len(front))]]

    steps_block = _pick(sections, "For each tutorial")
    labs_block = _pick(sections, "Labs and capstone")
    labs_table = _table(labs_block)
    marks_block = _pick(sections, "What counts towards your marks")
    marks_notes = [text for text in _paragraphs(marks_block) if not text.startswith("To pass")]
    typing_block = _pick(sections, "Typing code", "Typing commands")

    return {
        "intro": " ".join(_paragraphs(intro_block)) or None,
        "needs": _paragraphs(_pick(sections, "What you need")),
        "steps": [el.clean for el in steps_block if el.kind == "p" and el.is_list],
        "stepsNote": " ".join(el.text for el in steps_block if el.kind == "p" and not el.is_list) or None,
        "labs": {
            "text": _paragraphs(labs_block),
            "items": [{"name": r[0], "covers": r[1], "week": r[2]} for r in labs_table[1:] if len(r) >= 3],
        } if labs_block else None,
        "examNote": " ".join(marks_notes) or None,
        "typing": _to_markdown(typing_block) or None,
        "_marks": marks_block,
        "_safety": _pick(sections, "Who sees your", "Keeping your work safe"),
        "_weeks": _pick(sections, "The 12 weeks at a glance"),
    }


def full_pack_guide(elements: list[Element], tutorial_weeks: dict[int, int]) -> dict:
    """The whole guide, for packs whose course parser never built one (Linux)."""
    guide = pack_guide(elements)
    marks_block, safety_block, weeks_block = guide.pop("_marks"), guide.pop("_safety"), guide.pop("_weeks")

    modules: list[dict] = []
    tutorial_module: dict[int, int] = {}
    current: dict | None = None
    for i, el in enumerate(elements):
        if el.kind != "p" or el.heading_level not in (1, 2):
            continue
        module = re.match(r"^Module\s+(\d+)\s*:\s*(.+)$", el.text)
        tutorial = re.match(r"^Tutorial\s+(\d+)\s*:", el.text)
        if module:
            summary = list(takewhile(lambda e: e.kind == "p" and e.heading_level is None, elements[i + 1:]))
            current = {
                "number": int(module.group(1)),
                "title": module.group(2),
                "summary": [e.text for e in summary],
                "tutorials": [],
                "weeks": [],
            }
            modules.append(current)
        elif tutorial and current:
            current["tutorials"].append(int(tutorial.group(1)))
            tutorial_module[int(tutorial.group(1))] = current["number"]
        elif el.heading_level == 1:
            current = None
    for module in modules:
        module["weeks"] = sorted({tutorial_weeks[t] for t in module["tutorials"] if t in tutorial_weeks})

    weeks, live_sessions, live_note = [], [], None
    titles = {m["number"]: m["title"] for m in modules}
    for row in _table(weeks_block)[1:]:
        if not row or not row[0].isdigit():
            continue
        week = int(row[0])
        week_modules = sorted({tutorial_module[t] for t, w in tutorial_weeks.items() if w == week and t in tutorial_module})
        weeks.append({
            "week": week,
            "topic": " & ".join(titles[m] for m in week_modules) or f"Week {week}",
            "modules": week_modules,
            "videos": row[-2],
            "alsoThisWeek": "" if row[-1] in ("—", "-") else row[-1],
        })
    for text in _paragraphs(weeks_block):
        if "live session" in text.lower():
            live_sessions, live_note = _live_sessions(text)

    exam = _sections(elements, 3)
    revision_items = [text for text in _paragraphs(_pick(exam, "Revision checklist"))]

    return {
        **guide,
        "marks": [{"what": r[0], "marks": r[1], "how": r[2]} for r in _table(marks_block)[1:] if len(r) >= 3],
        "passRule": next((t for t in _paragraphs(marks_block) if t.startswith("To pass")), None),
        "safetyRules": _safety_rules(safety_block),
        "weeks": weeks,
        "modules": modules,
        "liveSessions": live_sessions,
        "liveSessionNote": live_note,
        "revision": {"intro": revision_items[0], "items": revision_items[1:]} if len(revision_items) > 1 else None,
        "finalExam": " ".join(_paragraphs(_pick(exam, "About the final exam"))) or None,
    }


GLANCE_FACTS = ("Credits", "Total learning time", "Duration", "Length", "Level", "Prerequisites", "Language", "Parts", "Videos", "Tools needed", "Content provider")
UNCONFIRMED = re.compile(r"[^.]*\b(?:to be confirmed|see the last section)\b[^.]*\.\s*", re.IGNORECASE)


def plan_guide(elements: list[Element]) -> dict:
    sections = _sections(elements, 2)
    glance = next((el.rows for el in elements if el.kind == "tbl" and el.rows and el.rows[0][0] == "Item"), [])
    facts = [
        {"label": label, "value": value}
        for label, value in (row[:2] for row in glance[1:])
        if label in GLANCE_FACTS
    ]

    outcomes_block = _pick(sections, "Learning outcomes", "What learners will be able to do")
    outcome_lines = [el for el in outcomes_block if el.kind == "p"]
    outcomes = [el.clean for el in outcome_lines if el.is_list]
    skills_table = _table(outcomes_block) or _table(_pick(sections, "Who should take it"))

    audience_block = _pick(sections, "Who should take it")
    audience_notes = [UNCONFIRMED.sub("", el.text).strip() for el in audience_block if el.kind == "p" and not el.is_list]

    hours_block = _pick(sections, "How the 3 credits add up", "How the 60 hours add up")
    hours_table = _table(hours_block)
    hours_rows = [
        {"activity": r[0], "hours": r[1], "submit": (r[2] if len(r) > 2 and r[2] not in ("—", "") else None)}
        for r in hours_table[1:] if r[0].lower() != "total"
    ]
    hours_total = next((r[1] for r in hours_table[1:] if r[0].lower() == "total"), None)
    hours_intro = next((el.text for el in hours_block if el.kind == "p"), None)

    about_block = _pick(sections, "About the course")
    certificate = next(
        (s.strip() for text in _paragraphs(_pick(sections, "Assessment and certification"))
         for s in re.split(r"(?<=\.)\s+", text) if "certificate" in s.lower()),
        None,
    )

    return {
        "facts": facts,
        "about": _to_markdown(about_block) or None,
        "outcomesIntro": next((el.text for el in outcome_lines if not el.is_list), None),
        "outcomes": outcomes,
        "outcomesNote": next((el.text for el in outcome_lines[1:] if not el.is_list), None),
        "skillsMap": [{"module": r[0], "lifeSkills": r[1], "workSkills": r[2]} for r in skills_table[1:] if len(r) >= 3],
        "audience": {
            "items": [el.clean for el in audience_block if el.kind == "p" and el.is_list],
            "note": " ".join(n for n in audience_notes if n) or None,
            "roles": [],
        } if audience_block else None,
        "hours": {"total": hours_total, "intro": hours_intro, "rows": hours_rows} if hours_rows else None,
        "certificate": certificate,
    }


def course_page_roles(path: str) -> list[str]:
    with open(path, encoding="utf-8") as f:
        page = f.read()
    section = page.split("Career opportunities", 1)[-1].split("Learner story", 1)[0]
    texts = [html.unescape(t).strip() for t in re.findall(r">([^<>]+)<", section)]
    return [t for t in texts if re.search(r"(Administrator|Engineer|Professional|Developer|Analyst)$", t)]


COURSES = [
    {
        "seed": "swayam_seed_data.json",
        "pack": "Personality and Human Development.docx",
        "plan": "Personality and Human Development – SWAYAM Plus Course Plan.docx",
    },
    {
        "seed": "deep_learning_seed_data.json",
        "pack": "Introduction to Deep Learning Frameworks (Python, PyTorch and TensorFlow) – Learner Pack, Modules 1–5.docx",
        "plan": "SWAYAM Plus Course Plan_ Introduction to Deep Learning Frameworks (Python, PyTorch and TensorFlow).docx",
    },
    {"seed": "interactive_ai_seed_data.json", "pack": "Interactive_Computing_Tools_for_AI_Learner_Pack_Modules_1_4.docx"},
    {"seed": "creative_ai_seed_data.json", "pack": "Being Creative with AI – Learner Packs, Modules 1–7.docx"},
    {
        "seed": "linux_seed_data.json",
        "pack": "Linux – Learner Pack, Modules 1–5.docx",
        "page": "Linux _ SWAYAM Plus Course by EduPyramids.html",
        "full": True,
    },
]

PACK_KEYS = ("needs", "steps", "stepsNote", "labs", "examNote", "typing")


def _tutorial_weeks(data: dict) -> dict[int, int]:
    numbers = [int(t["tutorial_number"]) for t in data["tutorials"]]
    return {n: c["week_number"] for n, c in zip(numbers, data["tutorial_contents"]) if c.get("week_number")}


def build(course: dict, source_dir: str = DOWNLOADS) -> dict:
    seed_path = os.path.join(DATA_DIR, course["seed"])
    with open(seed_path, encoding="utf-8") as f:
        original = f.read()
    data = json.loads(original)

    elements = load_elements(os.path.join(source_dir, course["pack"]))
    if course.get("full"):
        guide = full_pack_guide(elements, _tutorial_weeks(data))
    else:
        guide = dict(data["course"].get("guide") or {})
        fresh = pack_guide(elements)
        guide.update({key: fresh[key] for key in PACK_KEYS if fresh.get(key) or key not in guide})

    if course.get("plan"):
        guide.update(plan_guide(load_elements(os.path.join(source_dir, course["plan"]))))
    if course.get("page"):
        roles = course_page_roles(os.path.join(source_dir, course["page"]))
        if roles:
            guide["audience"] = {**(guide.get("audience") or {"items": [], "note": None}), "roles": roles}

    data["course"]["guide"] = guide
    with open(seed_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii="\\u" in original)
        if original.endswith("\n"):
            f.write("\n")
    return guide


if __name__ == "__main__":
    for course in COURSES:
        built = build(course)
        filled = sorted(key for key, value in built.items() if value)
        print(f"✓ {course['seed']}: {', '.join(filled)}")
