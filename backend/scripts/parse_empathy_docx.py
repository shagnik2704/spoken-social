"""
Parse "Personality and Human Development.docx" (the 28 Oct learner pack, Modules 1-3)
into backend/data/swayam_seed_data.json for the Developing Empathy and Growth Mindset course.

Readings, activities, reflection prompts, quizzes, key terms and read-more lists are taken
word for word from the pack. The course guide carries the pack's front matter, the four
logs and the portfolio. Existing ids in the JSON are kept so reseeding updates rows in place.

Usage: python scripts/parse_empathy_docx.py [path/to/pack.docx]
"""

import json
import math
import os
import re
import sys
import uuid

import docx
from docx.table import Table
from docx.text.paragraph import Paragraph

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DOCX = os.path.expanduser("~/Downloads/Personality and Human Development.docx")
OUTPUT_JSON = os.path.join(BACKEND_DIR, "data", "swayam_seed_data.json")

COURSE_ID = "empathy-growth-mindset"
SPOKEN_TUTORIAL_BASE = "https://spoken-tutorial.org"
SERIES = "Personality and Human Development"
SERIES_FOSS_ID = 197

# tutorial number -> (Spoken Tutorial media id, file name)
VIDEOS = {
    1: (2245, "Origin-of-Emotions"),
    2: (2246, "Understanding-Fear"),
    3: (2247, "Understanding-Anger"),
    4: (2248, "Understanding-Sadness"),
    5: (2249, "Understanding-Happiness"),
    6: (2250, "Understanding-Guilt"),
    7: (2251, "Jealousy-and-admiration"),
    8: (2252, "Reality-and-Interpretations"),
    9: (2253, "Understanding-Beliefs"),
    10: (2254, "How-to-Change-Beliefs"),
    11: (2255, "Judgment-and-Feedback"),
    12: (2256, "Empathy"),
    13: (2257, "How-the-Brain-Learns-New-Things"),
    14: (2258, "The-Magic-of-Failures"),
    15: (2259, "The-Power-of-the-Word-Yet"),
    16: (2260, "What-Happens-in-Our-Brain-When-We-Calm-Down"),
    17: (2261, "Practising-Growth-Mindset"),
}

# The pack's weeks table lists videos, not topics; these name each week in plain words.
WEEK_TOPICS = {
    1: "Origin of Emotions and Fear",
    2: "Anger and Sadness",
    3: "Happiness, Guilt and the Emotion Log",
    4: "Jealousy and Admiration",
    5: "Reality, Interpretations and Beliefs",
    6: "Changing Beliefs and the Belief Journal",
    7: "Judgment, Feedback and Empathy",
    8: "Catch-up Week and Live Session 1",
    9: "How the Brain Learns and Learning from Failure",
    10: "The Word “Yet” and Calming Down",
    11: "Practising a Growth Mindset",
    12: "Portfolio Reflection and Final Exam",
}

MODULE_TUTORIALS = {1: range(1, 8), 2: range(8, 13), 3: range(13, 18)}

# logType -> (start heading, finish heading); the finish heading holds the reflection prompts.
LOG_SECTIONS = {
    "emotion": ("Start your emotion log (5 days)", "Finish your emotion log and write its reflection"),
    "belief": ("Try it: start your belief journal (7 days)", "Finish your belief journal and write its reflection"),
    "empathy": ("Try it: start your empathy log (7 days)", "Empathy log reflection"),
    "breathing": ("Try it: start your breathing log (7 days)", "Finish your breathing log and write its reflection"),
}
LOG_TITLES = {
    "emotion": "Emotion log",
    "belief": "Belief journal",
    "empathy": "Empathy log",
    "breathing": "Breathing log",
    "portfolio": "Personal Growth Portfolio",
}

READING_SECTIONS = ("What is it?", "What does research say?", "An everyday example", "Think about it")
BULLET = re.compile(r"^[•●▪◦\-]\s*")
NUMBERED = re.compile(r"^(\d+)\.\s+")


def _clean(text: str) -> str:
    return re.sub(r"[ \t ]+", " ", text).strip()


def _run_markdown(paragraph: Paragraph) -> str:
    parts: list[str] = []
    for run in paragraph.runs:
        text = run.text
        if not text:
            continue
        if (run.bold or run.italic) and text.strip():
            lead = text[: len(text) - len(text.lstrip())]
            trail = text[len(text.rstrip()):]
            marker = "***" if run.bold and run.italic else ("**" if run.bold else "*")
            text = f"{lead}{marker}{text.strip()}{marker}{trail}"
        parts.append(text)
    md = "".join(parts)
    md = re.sub(r"\*\*\s*\*\*", "", md)
    return _clean(md)


def _strip_marks(text: str) -> str:
    return re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", text)


def load_elements(path: str) -> list[dict]:
    document = docx.Document(path)
    elements: list[dict] = []
    for child in document.element.body.iterchildren():
        tag = child.tag.split("}")[-1]
        if tag == "p":
            paragraph = Paragraph(child, document)
            text = _clean(paragraph.text)
            if not text:
                continue
            style = paragraph.style.name if paragraph.style is not None else "Normal"
            has_numbering = child.pPr is not None and child.pPr.numPr is not None
            md = _run_markdown(paragraph)
            kind = "text"
            if BULLET.match(text):
                kind, text, md = "bullet", BULLET.sub("", text), BULLET.sub("", md)
            elif NUMBERED.match(text):
                kind = "numbered"
            elif has_numbering:
                kind = "bullet"
            elements.append({"kind": "p", "style": style, "text": text, "md": md, "list": kind})
        elif tag == "tbl":
            table = Table(child, document)
            rows = []
            for row in table.rows:
                cells = [_clean(" ".join(_run_markdown(p) for p in cell.paragraphs if p.text.strip())) for cell in row.cells]
                if any(cells):
                    rows.append(cells)
            if rows:
                elements.append({"kind": "tbl", "rows": rows})
    return elements


def _heading_level(el: dict) -> int | None:
    if el["kind"] != "p":
        return None
    match = re.match(r"Heading (\d)", el["style"])
    return int(match.group(1)) if match else None


def _is_heading(el: dict, text: str | None = None, level: int | None = None) -> bool:
    lvl = _heading_level(el)
    if lvl is None:
        return False
    return (text is None or el["text"] == text) and (level is None or lvl == level)


def _section(elements: list[dict], start: int) -> list[dict]:
    """Elements after the heading at `start`, up to the next heading of the same or higher level."""
    level = _heading_level(elements[start])
    out = []
    for el in elements[start + 1:]:
        lvl = _heading_level(el)
        if lvl is not None and lvl <= level:
            break
        out.append(el)
    return out


def _find(elements: list[dict], text: str, level: int | None = None, after: int = 0) -> int:
    for i in range(after, len(elements)):
        if _is_heading(elements[i], text, level):
            return i
    raise ValueError(f"Heading not found: {text!r}")


def _table_md(rows: list[list[str]]) -> str:
    width = max(len(r) for r in rows)
    padded = [[c.replace("|", "\\|") for c in r] + [""] * (width - len(r)) for r in rows]
    header = padded[0] if any(padded[0]) else [" "] * width
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * width) + " |"]
    lines += ["| " + " | ".join(r) + " |" for r in padded[1:]]
    return "\n".join(lines)


def _to_markdown(block: list[dict], heading_prefix: str = "###") -> str:
    out: list[str] = []
    prev_list = None
    for el in block:
        if el["kind"] == "tbl":
            out.append(_table_md(el["rows"]))
            prev_list = None
            continue
        if _heading_level(el) is not None:
            out.append(f"{heading_prefix} {el['text']}")
            prev_list = None
            continue
        if el["list"] == "bullet":
            line = f"- {el['md']}"
        else:
            line = el["md"]
        if el["list"] != "text" and prev_list == el["list"] and out:
            out[-1] += "\n" + line
        else:
            out.append(line)
        prev_list = el["list"] if el["list"] != "text" else None
    return "\n\n".join(out).strip()


def _plain_lines(block: list[dict]) -> list[str]:
    return [_strip_marks(el["md"]) for el in block if el["kind"] == "p"]


def _bullets(block: list[dict]) -> list[str]:
    return [_strip_marks(el["md"]) for el in block if el["kind"] == "p" and el["list"] == "bullet"]


def _subsections(block: list[dict]) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = {}
    current = None
    for el in block:
        if _heading_level(el) == 4:
            current = el["text"]
            result[current] = []
        elif current is not None:
            result[current].append(el)
    return result


def _try_it(block: list[dict]) -> str:
    intro: list[str] = []
    steps: list[str] = []
    label = None
    for el in block:
        if el["kind"] != "p":
            continue
        text = _strip_marks(el["md"])
        if el["list"] == "numbered":
            step = NUMBERED.sub("", text)
            steps.append(f"{label}: {step}" if label else step)
            label = None
        elif re.fullmatch(r"Activity \d+", text):
            label = text
        elif steps:
            steps[-1] += f" {text}"
        else:
            intro.append(text)
    lines = [" ".join(intro)] if intro else []
    lines += [f"{i}. {s}" for i, s in enumerate(steps, 1)]
    return "\n".join(lines)


def _reflection_prompt(block: list[dict]) -> str:
    lines = [_strip_marks(el["md"]) for el in block if el["kind"] == "p"]
    intro = [l for l, el in zip(lines, [e for e in block if e["kind"] == "p"]) if el["list"] != "bullet"]
    bullets = _bullets(block)
    return "\n".join([" ".join(intro)] + [f"* {b}" for b in bullets]).strip()


def _quiz(block: list[dict], tut_num: int) -> list[dict]:
    questions: list[dict] = []
    for el in block:
        if el["kind"] != "p":
            continue
        text = _strip_marks(el["md"])
        q_match = re.match(r"^(\d+)\.\s+(.*)$", text)
        o_match = re.match(r"^([A-D])\.\s+(.*)$", text)
        a_match = re.match(r"^Answer:\s*([A-D])\.\s*(.*)$", text)
        if a_match and questions:
            questions[-1]["correct_option"] = a_match.group(1)
            questions[-1]["explanation"] = a_match.group(2).strip()
        elif o_match and questions and el["list"] == "bullet":
            questions[-1]["options"].append({"id": o_match.group(1), "text": o_match.group(2).strip()})
        elif q_match and el["list"] != "bullet":
            questions.append({
                "tutorial_number": tut_num,
                "question_number": int(q_match.group(1)),
                "question_text": q_match.group(2).strip(),
                "options": [],
                "correct_option": None,
                "explanation": "",
            })
        elif questions and not questions[-1]["options"]:
            questions[-1]["question_text"] += f"\n\n{text}"
    for q in questions:
        if len(q["options"]) != 4 or not q["correct_option"]:
            raise ValueError(f"Tutorial {tut_num} question {q['question_number']} is incomplete")
    return questions


def _read_more(block: list[dict]) -> list[dict]:
    return [{"text": el["md"]} for el in block if el["kind"] == "p"]


def _reading_minutes(markdown: str) -> int:
    return max(5, math.ceil(len(markdown.split()) / 180))


def _video_meta(tut_num: int) -> dict:
    media_id, name = VIDEOS[tut_num]
    media = f"{SPOKEN_TUTORIAL_BASE}/media/videos/{SERIES_FOSS_ID}/{media_id}/{name}"
    return {
        "video_url": f"{media}-English.webm",
        "video_poster_url": f"{media}-Big.png",
        "video_page_url": f"{SPOKEN_TUTORIAL_BASE}/watch/{SERIES.replace(' ', '+')}/{name.replace('-', '+')}/English/",
    }


def _log_reflection(block: list[dict], week: int, min_words: int, max_words: int) -> dict:
    return {
        "week": week,
        "minWords": min_words,
        "maxWords": max_words,
        "prompts": _bullets(block),
        "note": next((t for t in _plain_lines(block) if t.startswith("Your ") and "stays private" in t), ""),
    }


def _week_of(elements: list[dict], idx: int) -> int:
    for el in reversed(elements[:idx]):
        if _heading_level(el) == 2:
            if m := re.match(r"Week (\d+):", el["text"]):
                return int(m.group(1))
            break
    raise ValueError("No week heading")


def parse(docx_path: str) -> dict:
    elements = load_elements(docx_path)

    tutorials: dict[int, dict] = {}
    for i, el in enumerate(elements):
        m = re.match(r"^Tutorial (\d+): (.+)$", el["text"]) if _is_heading(el, level=2) else None
        if not m:
            continue
        num = int(m.group(1))
        block = _section(elements, i)
        week_line = next(e["text"] for e in block if e["kind"] == "p" and e["text"].startswith("Week "))
        week = int(re.match(r"Week (\d+)", week_line).group(1))

        reading_idx = next(j for j, e in enumerate(block) if _heading_level(e) == 3 and e["text"].startswith(f"Reading {num}:"))
        reading_title = block[reading_idx]["text"]
        reading_block = _section(block, reading_idx)
        subs = _subsections(reading_block)

        reading_parts = []
        for name in READING_SECTIONS:
            if name in subs:
                reading_parts.append(f"## {name}\n\n{_to_markdown(subs[name])}")
        try_it_key = next(k for k in subs if k == "Try it" or k.startswith("Try it:"))

        reflection_idx = next(j for j, e in enumerate(block) if _is_heading(e, "Reflection prompt", 3))
        quiz_idx = next(j for j, e in enumerate(block) if _is_heading(e, f"Quiz {num}", 3))

        tutorials[num] = {
            "title": m.group(2).strip(),
            "week": week,
            "reading_title": reading_title,
            "reading_markdown": "\n\n".join(reading_parts),
            "try_it_instructions": _try_it(subs[try_it_key]),
            "read_more": _read_more(subs.get("Read more", [])),
            "reflection_prompt": _reflection_prompt(_section(block, reflection_idx)),
            "quiz": _quiz(_section(block, quiz_idx), num),
            "subsections": subs,
        }

    if sorted(tutorials) != list(range(1, 18)):
        raise ValueError(f"Expected tutorials 1-17, found {sorted(tutorials)}")

    # Module front matter: summary, "how it builds", safety note and key terms
    modules = []
    key_terms: dict[int, list[dict]] = {n: [] for n in tutorials}
    safety_note = None
    for i, el in enumerate(elements):
        m = re.match(r"^Module (\d+): (.+)$", el["text"]) if _is_heading(el, level=2) else None
        if not m:
            continue
        num = int(m.group(1))
        block = _section(elements, i)
        summary = [e["text"] for e in block[:1] if e["kind"] == "p" and _heading_level(e) is None]
        for j, e in enumerate(block):
            if _is_heading(e, f"How Module {num} builds on itself", 3):
                summary += [x["text"] for x in _section(block, j) if x["kind"] == "p"]
            if _is_heading(e, "Before you start", 3):
                safety_note = " ".join(x["text"] for x in _section(block, j) if x["kind"] == "p")
            if _is_heading(e, "Key terms", 3):
                table = next(x for x in _section(block, j) if x["kind"] == "tbl")
                tut_nums = list(MODULE_TUTORIALS[num])
                for term, meaning in (r[:2] for r in table["rows"][1:]):
                    pattern = re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)
                    home = next(
                        (t for t in tut_nums if pattern.search(tutorials[t]["title"])),
                        next((t for t in tut_nums if pattern.search(tutorials[t]["reading_markdown"])), tut_nums[0]),
                    )
                    key_terms[home].append({"term": term, "meaning": meaning})
        tut_nums = list(MODULE_TUTORIALS[num])
        modules.append({
            "number": num,
            "title": m.group(2).strip(),
            "summary": summary,
            "tutorials": tut_nums,
            "weeks": sorted({tutorials[t]["week"] for t in tut_nums} | ({8} if num == 2 else {12} if num == 3 else set())),
        })

    if safety_note and "Before you start" not in tutorials[1]["reading_markdown"]:
        tutorials[1]["reading_markdown"] = f"> **Before you start.** {safety_note}\n\n" + tutorials[1]["reading_markdown"]

    # Front matter: how the course works
    front = _section(elements, _find(elements, "How this course works", 2))
    front_subs: dict[str, list[dict]] = {}
    current = "intro"
    front_subs[current] = []
    for el in front:
        if _heading_level(el) == 3:
            current = el["text"]
            front_subs[current] = []
        else:
            front_subs[current].append(el)

    marks_table = next(e for e in front_subs["What counts towards your marks"] if e["kind"] == "tbl")
    marks = [{"what": r[0], "marks": r[1], "how": r[2]} for r in marks_table["rows"][1:]]
    pass_rule = next(e["text"] for e in front_subs["What counts towards your marks"] if e["kind"] == "p")

    weeks_block = front_subs["The 12 weeks at a glance"]
    weeks_table = next(e for e in weeks_block if e["kind"] == "tbl")
    live_note = next(e["text"] for e in weeks_block if e["kind"] == "p" and "live sessions" in e["text"])

    weeks = []
    live_sessions = []
    for row in weeks_table["rows"][1:]:
        week = int(row[0])
        also = row[2].strip()
        weeks.append({
            "week": week,
            "topic": WEEK_TOPICS[week],
            "modules": sorted(mod["number"] for mod in modules if week in mod["weeks"]),
            "videos": row[1].strip(),
            "alsoThisWeek": also,
        })
        for n in re.findall(r"Live session (\d+)", also):
            live_sessions.append({"number": int(n), "week": week, "text": ""})

    # Week 8 and Week 12 "What to do" lists describe each live session
    for session in live_sessions:
        week_idx = next(i for i, e in enumerate(elements) if _is_heading(e, level=2) and e["text"].startswith(f"Week {session['week']}:"))
        todo = _section(elements, _find(elements, "What to do", 3, after=week_idx))
        join = next(e["text"] for e in todo if f"Join Live session {session['number']}" in e["text"])
        session["text"] = NUMBERED.sub("", join).replace(f"Join Live session {session['number']} ", "Join it ")

    # Logs: instructions from the "start" section, reflection prompts from the "finish" section
    logs = []
    for log_type, (start_heading, finish_heading) in LOG_SECTIONS.items():
        start_idx = _find(elements, start_heading)
        finish_idx = _find(elements, finish_heading)
        start_week = next(t["week"] for t in tutorials.values() if start_heading in t["subsections"])
        finish_tut = next((t for t in tutorials.values() if finish_heading in t["subsections"]), None)
        finish_week = finish_tut["week"] if finish_tut else _week_of(elements, finish_idx)
        days = int(re.search(r"\((\d+) days\)", start_heading).group(1))
        start_block = _section(elements, start_idx)
        logs.append({
            "logType": log_type,
            "title": LOG_TITLES[log_type],
            "startWeek": start_week,
            "endWeek": finish_week,
            "days": days,
            "instructions": _to_markdown(start_block),
            "reflection": _log_reflection(_section(elements, finish_idx), finish_week, 150, 200),
        })

    portfolio_block = _section(elements, _find(elements, "Your Personal Growth Portfolio", 3))
    portfolio_reflection_block = _section(elements, _find(elements, "Portfolio reflection", 3))
    portfolio_weeks = [int(w) for w in re.findall(r"Week (\d+)", next(e["text"] for e in portfolio_block if e["text"].startswith("When:")))]
    logs.append({
        "logType": "portfolio",
        "title": LOG_TITLES["portfolio"],
        "startWeek": portfolio_weeks[0],
        "endWeek": portfolio_weeks[-1],
        "days": None,
        "instructions": _to_markdown(portfolio_block),
        "reflection": _log_reflection(portfolio_reflection_block, portfolio_weeks[-1], 400, 500),
    })

    helpline = [
        _strip_marks(p[p.find("In India"):] if "In India" in p else p)
        for t in tutorials.values()
        for p in t["reading_markdown"].split("\n\n")
        if "Tele-MANAS" in p
    ]
    support = ([safety_note] if safety_note else []) + helpline

    final_exam = " ".join(e["text"] for e in _section(elements, _find(elements, "Final exam", 3)) if e["kind"] == "p")

    guide = {
        "intro": " ".join(e["text"] for e in front_subs["intro"] if e["kind"] == "p"),
        "steps": _plain_lines(front_subs["For each tutorial, follow these steps"]),
        "logsIntro": _plain_lines(front_subs["Logs and portfolio"]),
        "support": support,
        "marks": marks,
        "passRule": pass_rule,
        "safetyRules": [{"title": t, "text": ""} for t in _plain_lines(front_subs["Who sees your writing"])],
        "weeks": weeks,
        "modules": modules,
        "liveSessions": live_sessions,
        "liveSessionNote": live_note,
        "revision": None,
        "finalExam": final_exam,
        "logs": logs,
    }

    for t in tutorials.values():
        t["key_terms"] = key_terms[[n for n, v in tutorials.items() if v is t][0]]
        del t["subsections"]
    return {"tutorials": tutorials, "guide": guide}


def build_seed(docx_path: str, output_path: str = OUTPUT_JSON) -> dict:
    parsed = parse(docx_path)
    with open(output_path, encoding="utf-8") as f:
        data = json.load(f)

    tut_ids = {t["tutorial_number"]: t["id"] for t in data["tutorials"]}
    content_ids = {c["tutorial_number"]: c["id"] for c in data["tutorial_contents"]}
    quiz_ids = {(q["tutorial_number"], q["question_number"]): q["id"] for q in data["quiz_questions"]}

    data["course"]["guide"] = parsed["guide"]
    data["tutorials"] = []
    data["tutorial_contents"] = []
    data["quiz_questions"] = []
    for num, t in sorted(parsed["tutorials"].items()):
        data["tutorials"].append({
            "id": tut_ids.get(num, str(uuid.uuid4())),
            "course_id": COURSE_ID,
            "tutorial_number": num,
            "title": t["title"],
            "xp_reward": 25,
            **_video_meta(num),
        })
        data["tutorial_contents"].append({
            "id": content_ids.get(num, str(uuid.uuid4())),
            "tutorial_number": num,
            "week_number": t["week"],
            "reading_title": t["reading_title"],
            "reading_markdown": t["reading_markdown"],
            "reading_time_minutes": _reading_minutes(t["reading_markdown"]),
            "try_it_instructions": t["try_it_instructions"],
            "reflection_prompt": t["reflection_prompt"],
            "reflection_min_sentences": 3,
            "key_terms": t["key_terms"],
            "read_more": t["read_more"],
        })
        for q in t["quiz"]:
            data["quiz_questions"].append({
                "id": quiz_ids.get((num, q["question_number"]), str(uuid.uuid4())),
                **q,
            })

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return data


if __name__ == "__main__":
    source = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DOCX
    result = build_seed(source)
    print(
        f"Wrote {OUTPUT_JSON}: {len(result['tutorials'])} tutorials, "
        f"{len(result['quiz_questions'])} quiz questions, {len(result['course']['guide']['logs'])} logs"
    )
