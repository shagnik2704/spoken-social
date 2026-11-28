"""
Parse "Introduction to Deep Learning Frameworks (Python, PyTorch and TensorFlow) – Learner Pack, Modules 1–5.docx"
into backend/data/deep_learning_seed_data.json.

Extracts:
- Course (id="deep-learning-frameworks", title="Introduction to Deep Learning Frameworks"), programme, and active batch
- 63 Tutorials with week assignments, Spoken Tutorial videos, posters, watch pages, and instruction/installation sheets
- 63 TutorialContents with structured reading markdown (preserving multi-line Code blocks & tables),
  try-it practice tasks, per-module key terms (Modules 1-5), and read-more links
- 315 QuizQuestions (5 per tutorial) with multi-line code preservation, options, and explanations
- 5 CourseAssessments: Labs 1-4 + Week 12 Capstone project ("Study Hours and Marks, Three Ways")
"""

import argparse
import json
import os
import re
import uuid
import zipfile
import xml.etree.ElementTree as ET

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DOCX = os.path.expanduser(
    "~/Downloads/Introduction to Deep Learning Frameworks (Python, PyTorch and TensorFlow) – Learner Pack, Modules 1–5.docx"
)
OUTPUT_JSON = os.path.join(BACKEND_DIR, "data", "deep_learning_seed_data.json")

COURSE_ID = "deep-learning-frameworks"

# Module assignments: Module 1 (T1-11), Module 2 (T12-18), Module 3 (T19-39), Module 4 (T40-54), Module 5 (T55-63)
TUT_TO_MODULE = {
    **{t: 1 for t in range(1, 12)},
    **{t: 2 for t in range(12, 19)},
    **{t: 3 for t in range(19, 40)},
    **{t: 4 for t in range(40, 55)},
    **{t: 5 for t in range(55, 64)},
}

SUBHEADINGS = {
    "What is it?",
    "Code at a glance",
    "Commands at a glance",
    "Operators at a glance",
    "A real-world example",
    "Common mistakes",
    "Step by step:",
}

SPOKEN_TUTORIAL_BASE = "https://spoken-tutorial.org"

# Verified Spoken Tutorial series mapping:
# tutorial number -> (series, foss_id, media_id, file_name)
SPOKEN_TUTORIAL_VIDEOS = {
    # Module 1-3: Python 3.4.3 (39 tutorials)
    1: ("Python 3.4.3", "89", "863", "Getting-started-with-IPython"),
    2: ("Python 3.4.3", "89", "1084", "Basic-datatypes-and-operators"),
    3: ("Python 3.4.3", "89", "1086", "Input-output"),
    4: ("Python 3.4.3", "89", "987", "Getting-started-with-strings"),
    5: ("Python 3.4.3", "89", "976", "Getting-started-with-Lists"),
    6: ("Python 3.4.3", "89", "1085", "Sequence-datatypes"),
    7: ("Python 3.4.3", "89", "1090", "Manipulating-strings"),
    8: ("Python 3.4.3", "89", "1089", "Manipulating-lists"),
    9: ("Python 3.4.3", "89", "1091", "Getting-started-with-tuples"),
    10: ("Python 3.4.3", "89", "1092", "Dictionaries"),
    11: ("Python 3.4.3", "89", "1171", "Sets-in-Python"),
    12: ("Python 3.4.3", "89", "1087", "Conditional-Statements"),
    13: ("Python 3.4.3", "89", "1088", "Loops"),
    14: ("Python 3.4.3", "89", "986", "Getting-started-with-for"),
    15: ("Python 3.4.3", "89", "1172", "Getting-Started-with-Functions"),
    16: ("Python 3.4.3", "89", "1173", "Advanced-Features-of-Functions"),
    17: ("Python 3.4.3", "89", "1176", "Testing-and-Debugging"),
    18: ("Python 3.4.3", "89", "1177", "Handling-Errors-and-Exceptions"),
    19: ("Python 3.4.3", "89", "864", "Using-plot-command-interactively"),
    20: ("Python 3.4.3", "89", "865", "Embellishing-a-plot"),
    21: ("Python 3.4.3", "89", "866", "Saving-plots"),
    22: ("Python 3.4.3", "89", "867", "Multiple-plots"),
    23: ("Python 3.4.3", "89", "868", "Subplots"),
    24: ("Python 3.4.3", "89", "869", "Additional-features-of-IPython"),
    25: ("Python 3.4.3", "89", "1174", "Using-Python-Modules"),
    26: ("Python 3.4.3", "89", "1175", "Writing-Python-Scripts"),
    27: ("Python 3.4.3", "89", "1077", "Getting-started-with-arrays"),
    28: ("Python 3.4.3", "89", "1078", "Accessing-parts-of-arrays"),
    29: ("Python 3.4.3", "89", "1081", "Basic-Matrix-Operations"),
    30: ("Python 3.4.3", "89", "1082", "Advanced-Matrix-Operations"),
    31: ("Python 3.4.3", "89", "1080", "Image-manipulation-using-Arrays"),
    32: ("Python 3.4.3", "89", "988", "Getting-started-with-files"),
    33: ("Python 3.4.3", "89", "943", "Loading-Data-From-Files"),
    34: ("Python 3.4.3", "89", "1075", "Parsing-data"),
    35: ("Python 3.4.3", "89", "944", "Plotting-Data"),
    36: ("Python 3.4.3", "89", "946", "Plotting-Charts"),
    37: ("Python 3.4.3", "89", "945", "Other-Types-Of-Plots"),
    38: ("Python 3.4.3", "89", "1076", "Statistics"),
    39: ("Python 3.4.3", "89", "1083", "Least-square-fit"),
    # Module 4: PyTorch (15 tutorials)
    40: ("PyTorch", "206", "2433", "Introduction-to-PyTorch"),
    41: ("PyTorch", "206", "2434", "Working-with-Tables-of-Data"),
    42: ("PyTorch", "206", "2435", "Understanding-Size-and-Structure"),
    43: ("PyTorch", "206", "2436", "Performing-Calculations"),
    44: ("PyTorch", "206", "2437", "Generating-Data-Automatically"),
    45: ("PyTorch", "206", "2438", "Accessing-Information-from-PyTorch-Tensors"),
    46: ("PyTorch", "206", "2447", "Rearranging-Data"),
    47: ("PyTorch", "206", "2449", "Datasets-and-DataLoaders"),
    48: ("PyTorch", "206", "2448", "Introduction-to-Optimizers"),
    49: ("PyTorch", "206", "2450", "Building-the-Complete-Training-Loop"),
    50: ("PyTorch", "206", "2451", "Evaluating-Neural-Network-Performance"),
    51: ("PyTorch", "206", "2452", "Visualizing-Learning-Behaviour-In-PyTorch"),
    52: ("PyTorch", "206", "2453", "Debugging-PyTorch-Models"),
    53: ("PyTorch", "206", "2454", "Saving-and-Loading-Models"),
    54: ("PyTorch", "206", "2455", "GPU-Acceleration-and-Performance-Optimization"),
    # Module 5: TensorFlow (9 tutorials)
    55: ("TensorFlow", "204", "2424", "Introduction-to-TensorFlow"),
    56: ("TensorFlow", "204", "2425", "Creating-Tensors"),
    57: ("TensorFlow", "204", "2427", "Constant-and-Random-Tensors"),
    58: ("TensorFlow", "204", "2439", "Datasets-in-TensorFlow"),
    59: ("TensorFlow", "204", "2440", "Building-a-Model"),
    60: ("TensorFlow", "204", "2441", "Training-a-Model"),
    61: ("TensorFlow", "204", "2442", "Saving-and-Loading-a-Model"),
    62: ("TensorFlow", "204", "2443", "Image-Basics-in-TensorFlow"),
    63: ("TensorFlow", "204", "2444", "Digit-Recognition-Model"),
}

# Spoken Tutorial keeps code files behind its login, so copies are served from frontend/public.
# Tutorial -> tutorial whose zip it uses (T39 fits a line to T32's pendulum.txt).
# T34's student_record.txt is synthetic; see generate_student_record.py.
CODE_FILES_BASE = "/downloads/courses/deep-learning-frameworks"
CODE_FILE_SOURCES = {17: 17, 18: 18, 25: 25, 26: 26, 31: 31, 32: 32, 33: 33, 34: 34, 39: 32}


def code_files_url(tut_num: int) -> str | None:
    source = CODE_FILE_SOURCES.get(tut_num)
    if source is None:
        return None
    return f"{CODE_FILES_BASE}/tutorial-{source}-{SPOKEN_TUTORIAL_VIDEOS[source][3].lower()}.zip"


SHEET_URLS = {
    "Python 3.4.3": (
        f"{SPOKEN_TUTORIAL_BASE}/media/videos/89/Python-3.4.3-Instruction-Sheet-English.pdf",
        f"{SPOKEN_TUTORIAL_BASE}/media/videos/89/Python-3.4.3-Installation-Sheet-English.pdf",
    ),
    "PyTorch": (
        f"{SPOKEN_TUTORIAL_BASE}/media/videos/206/PyTorch-Instruction-Sheet-English.pdf",
        None,
    ),
    "TensorFlow": (
        f"{SPOKEN_TUTORIAL_BASE}/media/videos/204/TensorFlow-Instruction-Sheet-English.pdf",
        f"{SPOKEN_TUTORIAL_BASE}/media/videos/204/TensorFlow-Installation-Sheet-English.pdf",
    ),
}

# Inline code highlighting for calls, magic commands, and filenames inside prose
INLINE_CODE = re.compile(
    r"(?<![`\w])("
    r"(?:def\s+)?[\w.]+\([^()\n]*(?:\([^()\n]*\)[^()\n]*)*\)(?:\.\w+\([^()\n]*(?:\([^()\n]*\)[^()\n]*)*\))*(?:\[[^\]\n]*\])?"
    r"|%[\w-]+"
    r"|[\w-]+\.(?:py|txt|csv|png|eps|pdf|ps|svg|pth|keras|weights\.h5|ipynb)"
    r")(?![`\w(])"
)


def _outside_code(text: str, transform) -> str:
    parts = re.split(r"(```.*?```|`[^`\n]+`)", text, flags=re.DOTALL)
    return "".join(p if p.startswith("`") else transform(p) for p in parts)


def _mark_inline_code(text: str, phrases: list[str] | None = None) -> str:
    text = _outside_code(text, lambda s: INLINE_CODE.sub(r"`\1`", s))
    for phrase in sorted(phrases or [], key=len, reverse=True):
        pattern = re.compile(rf"(?<![`\w]){re.escape(phrase)}(?![`\w])")
        text = _outside_code(text, lambda s: pattern.sub(f"`{phrase}`", s))
    return text


def _video_meta(tut_num: int) -> dict:
    info = SPOKEN_TUTORIAL_VIDEOS.get(tut_num)
    if not info:
        return {
            "video_url": None,
            "video_poster_url": None,
            "video_page_url": None,
            "instruction_sheet_url": None,
            "installation_sheet_url": None,
        }
    series, foss_id, media_id, name = info
    media = f"{SPOKEN_TUTORIAL_BASE}/media/videos/{foss_id}/{media_id}/{name}"
    inst_sheet, install_sheet = SHEET_URLS.get(series, (None, None))
    return {
        "video_url": f"{media}-English.webm",
        "video_poster_url": f"{media}-Big.png",
        "video_page_url": f"{SPOKEN_TUTORIAL_BASE}/watch/{series.replace(' ', '+')}/{name.replace('-', '+')}/English",
        "instruction_sheet_url": inst_sheet,
        "installation_sheet_url": install_sheet,
    }


def _code_lang(code: str) -> str:
    first_line = code.lstrip().splitlines()[0].strip() if code.strip() else ""
    if first_line.startswith(("sudo ", "python3 ", "ipython3")):
        return "bash"
    if re.fullmatch(r"\d+(?:\.\d+)?\s+\d+(?:\.\d+)?", first_line):
        return "text"
    return "python"


def _format_table(rows: list[list[str]], first_col_code: bool = False, code_cols: set[int] | None = None) -> str:
    if not rows:
        return ""
    col_count = max(len(r) for r in rows)
    padded = [r + [""] * (col_count - len(r)) for r in rows]
    target_cols = set(code_cols or ())
    if first_col_code:
        target_cols.add(0)
    for r_idx, r in enumerate(padded):
        for c_idx in range(len(r)):
            val = r[c_idx].replace("|", "\\|").strip()
            if r_idx > 0 and c_idx in target_cols and val and "`" not in val:
                if not any(val.startswith(p) for p in ("Ctrl", "Alt", "Shift", "Enter", "Up ", "+ ", "colab.research", "Your own loop:")):
                    val = f"`{val}`"
            r[c_idx] = val
    header = "| " + " | ".join(padded[0]) + " |"
    separator = "| " + " | ".join(["---"] * col_count) + " |"
    body_lines = ["| " + " | ".join(r) + " |" for r in padded[1:]]
    return "\n" + "\n".join([header, separator] + body_lines) + "\n"


def _load_numbering_map(z: zipfile.ZipFile, ns: dict[str, str], ns_w: str) -> dict[str, str]:
    if "word/numbering.xml" not in z.namelist():
        return {}
    num_tree = ET.fromstring(z.read("word/numbering.xml"))
    abstract_fmt: dict[str, str] = {}
    for ab in num_tree.findall("w:abstractNum", ns):
        ab_id = ab.attrib.get(f"{{{ns_w}}}abstractNumId")
        lvl = ab.find("w:lvl", ns)
        if ab_id and lvl is not None:
            nf = lvl.find("w:numFmt", ns)
            if nf is not None:
                abstract_fmt[ab_id] = nf.attrib.get(f"{{{ns_w}}}val", "bullet")
    num_fmt_map: dict[str, str] = {}
    for num in num_tree.findall("w:num", ns):
        nid = num.attrib.get(f"{{{ns_w}}}numId")
        ab_ref = num.find("w:abstractNumId", ns)
        if nid and ab_ref is not None:
            ab_id = ab_ref.attrib.get(f"{{{ns_w}}}val")
            num_fmt_map[nid] = abstract_fmt.get(ab_id, "bullet")
    return num_fmt_map


WORDS_PER_MINUTE = 200
MODULE_SUMMARY_STOP = re.compile(
    r"^(Module\s+\d+\s+week by week|Before you start|How Module\s+\d+\s+builds|PyTorch and TensorFlow|Key terms|Tutorial\s+\d+\s*:)",
    re.IGNORECASE,
)


def _extract_course_guide(elements: list[dict], tutorial_weeks: dict[int, int]) -> dict:
    p_els = [e for e in elements if e["kind"] == "p"]
    texts = [e["raw"] for e in p_els]

    def _para_after(heading: str) -> str | None:
        for i, el in enumerate(elements[:-1]):
            if el["kind"] == "p" and el["raw"].lower() == heading.lower() and elements[i + 1]["kind"] == "p":
                return elements[i + 1]["raw"]
        return None

    def _table_after(heading: str) -> list[list[str]]:
        for i, el in enumerate(elements[:-1]):
            if el["kind"] == "p" and el["raw"].lower() == heading.lower() and elements[i + 1]["kind"] == "tbl":
                return elements[i + 1]["rows"]
        return []

    marks = [
        {"what": r[0], "marks": r[1], "how": r[2]}
        for r in _table_after("What counts towards your marks")[1:]
        if len(r) >= 3
    ]
    pass_rule = next((t for t in texts if t.startswith("To pass, you need")), None)

    safety_rules: list[dict[str, str]] = []
    if "Who sees your work" in texts:
        idx_s = texts.index("Who sees your work") + 1
        for txt in texts[idx_s:]:
            if txt in ("The 12 weeks at a glance", "Typing code in this pack") or txt.startswith("Module "):
                break
            title, _, detail = txt.partition(". ")
            if detail:
                safety_rules.append({"title": f"{title}.", "text": detail})
            else:
                safety_rules.append({"title": txt, "text": ""})

    modules: dict[int, dict] = {}
    for i, el in enumerate(elements):
        if el["kind"] != "p":
            continue
        m = re.match(r"^Module\s+(\d+)\s*:\s*(.+)$", el["raw"])
        if not m or int(m.group(1)) in modules:
            continue
        num = int(m.group(1))
        summary: list[str] = []
        for nxt in elements[i + 1 :]:
            if nxt["kind"] != "p" or MODULE_SUMMARY_STOP.match(nxt["raw"]):
                break
            summary.append(nxt["raw"])
        tutorials = sorted(t for t, mod in TUT_TO_MODULE.items() if mod == num)
        modules[num] = {
            "number": num,
            "title": m.group(2).strip(),
            "summary": summary,
            "tutorials": tutorials,
            "weeks": sorted({tutorial_weeks[t] for t in tutorials if t in tutorial_weeks}),
        }

    # Parse Live Sessions 1, 2, and 3 from the front-matter paragraph
    live_session_note = None
    live_sessions = []
    for txt in texts:
        if txt.startswith("All three live sessions are"):
            sentences = [s.strip() for s in re.split(r"(?<=\.)\s+", txt) if s.strip()]
            note_parts = []
            for s in sentences:
                m_ls = re.match(r"^Live session\s+(\d+)\s+in Week\s+(\d+)\s+(.+)$", s, re.IGNORECASE)
                if m_ls:
                    live_sessions.append({
                        "number": int(m_ls.group(1)),
                        "week": int(m_ls.group(2)),
                        "text": s,
                    })
                else:
                    note_parts.append(s)
            live_session_note = " ".join(note_parts) if note_parts else txt
            break

    weeks = []
    for row in _table_after("The 12 weeks at a glance")[1:]:
        if len(row) < 4 or not row[0].strip().isdigit():
            continue
        week = int(row[0].strip())
        week_mods = sorted({TUT_TO_MODULE[t] for t, w in tutorial_weeks.items() if w == week})
        mod_titles = [modules[m]["title"] for m in week_mods if m in modules]
        also = "" if row[3].strip() in ("—", "-", "") else row[3].strip()
        weeks.append({
            "week": week,
            "topic": " & ".join(mod_titles) or f"Week {week}",
            "modules": week_mods,
            "videos": row[2].strip(),
            "alsoThisWeek": also,
        })

    revision = None
    if "Revision checklist" in texts:
        r_idx = texts.index("Revision checklist")
        r_intro = texts[r_idx + 1] if r_idx + 1 < len(texts) else ""
        r_items: list[str] = []
        for txt in texts[r_idx + 2 :]:
            if txt.startswith("Sample exam questions"):
                break
            r_items.append(re.sub(r"^[☐•\-\*]\s*", "", txt).strip())
        if r_items:
            revision = {"intro": r_intro, "items": r_items}

    return {
        "intro": _para_after("How this course works"),
        "marks": marks,
        "passRule": pass_rule,
        "safetyRules": safety_rules,
        "weeks": weeks,
        "modules": list(modules.values()),
        "liveSessions": live_sessions,
        "liveSessionNote": live_session_note,
        "revision": revision,
        "finalExam": _para_after("About the final exam"),
    }


def parse_docx(docx_path: str = DEFAULT_DOCX, output_path: str = OUTPUT_JSON) -> dict:
    if not os.path.exists(docx_path):
        raise FileNotFoundError(f"Source docx file not found at: {docx_path}")

    ns_w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    ns = {"w": ns_w}

    with zipfile.ZipFile(docx_path) as z:
        doc_tree = ET.fromstring(z.read("word/document.xml"))
        num_fmt_map = _load_numbering_map(z, ns, ns_w)

    body = doc_tree.find("w:body", ns)

    def parse_paragraph(p, in_table: bool = False) -> dict:
        pPr = p.find("w:pPr", ns)
        pStyle = pPr.find("w:pStyle", ns) if pPr is not None else None
        style = pStyle.attrib.get(f"{{{ns_w}}}val") if pStyle is not None else "Normal"

        numPr = pPr.find("w:numPr", ns) if pPr is not None else None
        num_id = None
        ilvl = 0
        if numPr is not None:
            nid_el = numPr.find("w:numId", ns)
            ilvl_el = numPr.find("w:ilvl", ns)
            if nid_el is not None:
                num_id = nid_el.attrib.get(f"{{{ns_w}}}val")
            if ilvl_el is not None:
                ilvl = int(ilvl_el.attrib.get(f"{{{ns_w}}}val", "0"))
        num_fmt = num_fmt_map.get(num_id) if num_id else None

        runs: list[tuple[bool, bool, str]] = []
        raw_parts: list[str] = []

        for r in p.findall("w:r", ns):
            rPr = r.find("w:rPr", ns)
            is_bold = rPr is not None and (
                (rPr.find("w:b", ns) is not None and rPr.find("w:b", ns).attrib.get(f"{{{ns_w}}}val", "1") != "0")
                or (rPr.find("w:bCs", ns) is not None and rPr.find("w:bCs", ns).attrib.get(f"{{{ns_w}}}val", "1") != "0")
            )
            is_italic = rPr is not None and (
                (rPr.find("w:i", ns) is not None and rPr.find("w:i", ns).attrib.get(f"{{{ns_w}}}val", "1") != "0")
                or (rPr.find("w:iCs", ns) is not None and rPr.find("w:iCs", ns).attrib.get(f"{{{ns_w}}}val", "1") != "0")
            )

            buf: list[str] = []
            for node in r:
                tag = node.tag.split("}")[-1]
                if tag == "t" and node.text:
                    buf.append(node.text)
                    raw_parts.append(node.text)
                elif tag in ("br", "cr"):
                    buf.append("\n")
                    raw_parts.append("\n")

            text = "".join(buf)
            if not text:
                continue
            if text == "\n":
                runs.append((False, False, text))
                continue

            if runs and runs[-1][0] == is_bold and runs[-1][1] == is_italic:
                b0, i0, t0 = runs[-1]
                runs[-1] = (b0, i0, t0 + text)
            else:
                runs.append((is_bold, is_italic, text))

        raw_text = "".join(raw_parts).strip()
        is_code_block = style == "Code" and not in_table

        if is_code_block:
            md_text = f"```{_code_lang(raw_text)}\n{raw_text}\n```"
        else:
            md_parts: list[str] = []
            for is_bold, is_italic, text in runs:
                if not is_bold and not is_italic:
                    md_parts.append(text)
                    continue
                m = re.match(r"^(\s*)(.*?)(\s*)$", text, re.DOTALL)
                lead, core, trail = m.groups() if m else ("", text, "")
                if not core:
                    md_parts.append(text)
                    continue
                marker = "***" if (is_bold and is_italic) else ("**" if is_bold else "*")
                md_parts.append(f"{lead}{marker}{core}{marker}{trail}")
            md_text = "".join(md_parts).strip()

        return {
            "kind": "p",
            "raw": raw_text,
            "md": md_text,
            "style": style,
            "num_id": num_id,
            "ilvl": ilvl,
            "num_fmt": num_fmt,
            "is_code_block": is_code_block,
        }

    def parse_table(tbl) -> list[list[str]]:
        rows = []
        for tr in tbl.iter(f"{{{ns_w}}}tr"):
            row = []
            for tc in tr.iter(f"{{{ns_w}}}tc"):
                cell_parts = []
                for p in tc.iter(f"{{{ns_w}}}p"):
                    parsed = parse_paragraph(p, in_table=True)
                    if parsed["raw"]:
                        cell_parts.append(parsed["md"])
                row.append(" ".join(cell_parts).strip())
            if any(row):
                rows.append(row)
        return rows

    elements = []
    for child in body:
        tag = child.tag.split("}")[-1]
        if tag == "p":
            p_info = parse_paragraph(child)
            if p_info["raw"]:
                elements.append(p_info)
        elif tag == "tbl":
            rows = parse_table(child)
            if rows:
                header0 = rows[0][0].strip().lower() if rows and rows[0] else ""
                is_code_tbl = header0 in ("type this",)
                is_compare_tbl = len(rows[0]) >= 3 and "pytorch" in rows[0][1].lower() and "tensorflow" in rows[0][2].lower()
                elements.append({
                    "kind": "tbl",
                    "rows": rows,
                    "is_code_tbl": is_code_tbl,
                    "md": _format_table(
                        rows,
                        first_col_code=is_code_tbl,
                        code_cols={1, 2} if is_compare_tbl else None,
                    ),
                })

    # Extract module key terms (Modules 1-5) and Module 5's PyTorch/TensorFlow side-by-side table
    module_key_terms: dict[int, list[dict]] = {}
    side_by_side_md: str | None = None
    curr_mod = 1
    for i, el in enumerate(elements):
        if el["kind"] == "p":
            m_mod = re.match(r"^Module\s+(\d+)\s*:", el["raw"])
            if m_mod:
                curr_mod = int(m_mod.group(1))
            elif el["raw"].lower() == "key terms" and i + 1 < len(elements) and elements[i + 1]["kind"] == "tbl":
                tbl_rows = elements[i + 1]["rows"]
                terms = []
                for r in tbl_rows[1:]:
                    if len(r) >= 2 and r[0].strip():
                        terms.append({"term": r[0].strip().strip("`"), "meaning": r[1].strip()})
                module_key_terms[curr_mod] = terms
            elif el["raw"] == "PyTorch and TensorFlow side by side" and i + 1 < len(elements) and elements[i + 1]["kind"] == "tbl":
                side_by_side_md = elements[i + 1]["md"]

    # Slice tutorials 1..63
    tut_slices = []
    for idx, el in enumerate(elements):
        if el["kind"] == "p":
            m = re.match(r"^Tutorial\s+(\d+)\s*:\s*(.+)$", el["raw"])
            if m:
                tut_slices.append((int(m.group(1)), m.group(2).strip(), idx))

    tutorials_data = []
    tutorial_contents_data = []
    quiz_questions_data = []
    assessments_data = []
    tutorial_weeks: dict[int, int] = {}

    for idx in range(len(tut_slices)):
        tut_num, title, start_idx = tut_slices[idx]
        end_idx = tut_slices[idx + 1][2] if idx + 1 < len(tut_slices) else len(elements)
        tut_els = elements[start_idx:end_idx]

        # Week number
        week = 1
        for el in tut_els[:10]:
            if el["kind"] == "p":
                m_w = re.search(r"Week\s+(\d+)", el["raw"])
                if m_w:
                    week = int(m_w.group(1))
                    break

        cur_sec = "header"
        sec_map: dict[str, list] = {
            "header": [], "reading": [], "try_it": [], "read_more": [], "quiz": [], "lab": [], "footer": []
        }
        for el in tut_els:
            if el["kind"] == "p":
                raw = el["raw"]
                if re.match(r"^Reading\s+\d+\s*:", raw, re.IGNORECASE):
                    cur_sec = "reading"
                elif raw.lower() == "try it":
                    cur_sec = "try_it"
                elif raw.lower() == "read more":
                    cur_sec = "read_more"
                elif re.match(r"^Quiz\s+\d+\b", raw, re.IGNORECASE):
                    cur_sec = "quiz"
                elif re.match(r"^(Lab\s+\d+\s*:|Capstone project\s*:)", raw, re.IGNORECASE):
                    cur_sec = "lab"
                elif re.match(
                    r"^(Module\s+\d+\s*:|Week\s+\d+:\s*Lab|Weeks\s+11–12:|Week\s+12:|About the final exam|Revision checklist|Sample exam questions)",
                    raw,
                    re.IGNORECASE,
                ):
                    cur_sec = "footer"
            sec_map[cur_sec].append(el)

        # Build reading markdown
        reading_title = f"Reading {tut_num}: {title}"
        md_parts: list[str] = []
        decimal_count = 0
        for el in sec_map["reading"]:
            if el["kind"] == "tbl":
                md_parts.append(el["md"])
                continue
            raw, md, nid, nfmt, ilvl = el["raw"], el["md"], el["num_id"], el["num_fmt"], el["ilvl"]
            if re.match(r"^Reading\s+\d+\s*:\s*(.+)$", raw):
                reading_title = raw
                md_parts.append(f"# {raw}\n")
            elif raw in SUBHEADINGS or el["style"] == "Heading3":
                md_parts.append(f"\n### {raw}\n")
                decimal_count = 0
            elif el["is_code_block"]:
                md_parts.append(f"\n{md}\n")
            elif nid and nfmt == "decimal":
                decimal_count += 1
                md_parts.append(f"{'  ' * ilvl}{decimal_count}. {md}")
            elif nid and nfmt == "bullet":
                md_parts.append(f"{'  ' * ilvl}* {md}")
            elif re.match(r"^[•\-\*]\s*", raw):
                md_parts.append(f"* {re.sub(r'^[•\\-\\*]\\s*', '', md)}")
            else:
                md_parts.append(f"{md}\n")

        # Include Module 5's side-by-side comparison table on Tutorial 55 (Introduction to TensorFlow)
        if tut_num == 55 and side_by_side_md:
            md_parts.append("\n### PyTorch and TensorFlow side by side\n")
            md_parts.append(side_by_side_md)

        reading_markdown = _mark_inline_code("\n".join(md_parts).strip())

        # Build Try-It instructions (numbered steps 1..N + "What to submit on Spoken Social:")
        try_it_blocks: list[str] = []
        submission_prompt = ""
        try_it_step_num = 0
        for el in sec_map["try_it"]:
            if el["kind"] == "tbl":
                try_it_blocks.append(el["md"])
                continue
            raw, md, nid, nfmt, ilvl = el["raw"], el["md"], el["num_id"], el["num_fmt"], el["ilvl"]
            if raw.lower() == "try it":
                continue
            if re.match(r"^Submit\s*:", raw, re.IGNORECASE):
                submission_prompt = raw
                continue
            if nid and ilvl == 0:
                try_it_step_num += 1
                try_it_blocks.append(f"{try_it_step_num}. {md}")
            elif nid and ilvl > 0 or el["is_code_block"]:
                prefix = f"- {md}" if nid else md
                if try_it_blocks:
                    try_it_blocks[-1] = f"{try_it_blocks[-1]}\n\n{prefix}"
                else:
                    try_it_blocks.append(prefix)
            else:
                try_it_blocks.append(md)

        if submission_prompt:
            clean_submit = re.sub(r"^Submit:\s*", "", submission_prompt, flags=re.IGNORECASE).strip()
            try_it_blocks.append(f"**What to submit on Spoken Social:** {clean_submit}")
            submission_prompt = f"What to submit on Spoken Social: {clean_submit}"
        else:
            submission_prompt = "Submit your code and output, pasted as text, or a screenshot on Spoken Social."

        try_it_instructions = _mark_inline_code("\n\n".join(try_it_blocks).strip())

        # Read more items
        read_more_list = [
            el["md"] for el in sec_map["read_more"]
            if el["kind"] == "p" and el["raw"].lower() != "read more"
        ]

        # Course-level Lab 1-4 and Capstone Project assessments
        if sec_map["lab"]:
            lab_chunks: list[dict] = []
            cur_chunk: dict | None = None
            step_num = 0
            for el in sec_map["lab"]:
                if el["kind"] == "p":
                    raw = el["raw"]
                    m_lab = re.match(r"^Lab\s+(\d+)\s*:\s*(.+)$", raw, re.IGNORECASE)
                    m_cap = re.match(r"^Capstone project\s*:\s*(.+)$", raw, re.IGNORECASE)
                    if m_lab:
                        step_num = 0
                        cur_chunk = {
                            "key": f"lab-{m_lab.group(1)}",
                            "kind": "lab",
                            "number": int(m_lab.group(1)),
                            "title": m_lab.group(2).strip(),
                            "week_due": week,
                            "covers": None,
                            "lines": [],
                        }
                        lab_chunks.append(cur_chunk)
                        continue
                    if m_cap:
                        step_num = 0
                        cur_chunk = {
                            "key": "capstone",
                            "kind": "capstone",
                            "number": None,
                            "title": m_cap.group(1).strip(),
                            "week_due": 12,
                            "covers": "All five modules",
                            "lines": [],
                        }
                        lab_chunks.append(cur_chunk)
                        continue
                if cur_chunk is None:
                    continue
                if el["kind"] == "tbl":
                    cur_chunk["lines"].append(el["md"])
                    continue
                raw, md, nid, nfmt, ilvl = el["raw"], el["md"], el["num_id"], el["num_fmt"], el["ilvl"]
                # Omit internal evaluator-only answer note from learner-facing prompt
                if raw.startswith("Expected results, for the evaluator:"):
                    continue
                m_cov = re.match(r"^Covers:\s*([^.]+)\.\s*(.*)$", raw, re.IGNORECASE)
                if m_cov:
                    cur_chunk["covers"] = m_cov.group(1).strip()
                    m_due = re.search(r"Due:\s*(?:end of\s*)?Week\s*(\d+)", m_cov.group(2), re.IGNORECASE)
                    if m_due:
                        cur_chunk["week_due"] = int(m_due.group(1))
                    continue
                if raw in (
                    "The data", "What to do", "What to submit on Spoken Social",
                    "How the capstone is marked", "Tips", "Checklist the evaluator uses:"
                ) or re.match(r"^Part\s+[A-D]\.", raw):
                    step_num = 0
                    cur_chunk["lines"].append(f"#### {raw}\n")
                elif el["is_code_block"]:
                    cur_chunk["lines"].append(md)
                elif nid and nfmt == "decimal":
                    step_num += 1
                    cur_chunk["lines"].append(f"{'  ' * ilvl}{step_num}. {md}")
                elif nid and nfmt == "bullet":
                    cur_chunk["lines"].append(f"{'  ' * ilvl}* {md}")
                elif re.match(r"^[☐•\-\*]\s*", raw):
                    cleaned_item = re.sub(r"^[☐•\-\*]\s*", "", md)
                    cur_chunk["lines"].append(f"* {cleaned_item}")
                elif raw.startswith("Submit on Spoken Social:"):
                    cur_chunk["lines"].append(f"**{raw}**")
                else:
                    cur_chunk["lines"].append(md)

            for chunk in lab_chunks:
                assessments_data.append({
                    "key": chunk["key"],
                    "kind": chunk["kind"],
                    "number": chunk["number"],
                    "title": chunk["title"],
                    "week_due": chunk["week_due"],
                    "covers": chunk["covers"],
                    "instructions_markdown": _mark_inline_code("\n\n".join(chunk["lines"]).strip()),
                })

        tut_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"spoken_social.{COURSE_ID}.tutorial.{tut_num}"))
        tc_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"spoken_social.{COURSE_ID}.content.{tut_num}"))
        tutorial_weeks[tut_num] = week
        read_minutes = max(1, round(len(reading_markdown.split()) / WORDS_PER_MINUTE))
        media = _video_meta(tut_num)

        tutorials_data.append({
            "id": tut_uuid,
            "course_id": COURSE_ID,
            "tutorial_number": tut_num,
            "title": title,
            "video_url": media["video_url"],
            "video_poster_url": media["video_poster_url"],
            "video_page_url": media["video_page_url"],
            "code_files_url": code_files_url(tut_num),
            "instruction_sheet_url": media["instruction_sheet_url"],
            "installation_sheet_url": media["installation_sheet_url"],
            "assignment_url": None,
            "assignment_instructions": None,
            "xp_reward": 25,
        })

        mod_id = TUT_TO_MODULE.get(tut_num, 1)
        tutorial_contents_data.append({
            "id": tc_uuid,
            "tutorial_id": tut_uuid,
            "tutorial_number": tut_num,
            "week_number": week,
            "reading_title": reading_title,
            "reading_markdown": reading_markdown,
            "reading_time_minutes": read_minutes,
            "try_it_instructions": try_it_instructions,
            "reflection_prompt": submission_prompt,
            "reflection_min_sentences": 1,
            "key_terms": module_key_terms.get(mod_id, []),
            "read_more": [{"text": item} for item in read_more_list],
            "video_url": media["video_url"],
            "video_poster_url": media["video_poster_url"],
            "code_files_url": code_files_url(tut_num),
            "instruction_sheet_url": media["instruction_sheet_url"],
            "installation_sheet_url": media["installation_sheet_url"],
            "assignment_url": None,
            "assignment_instructions": None,
        })

        # Parse Quiz (5 questions per tutorial)
        curr_q = None

        def _finalize_q(q):
            if not q:
                return None
            if isinstance(q.get("options"), dict):
                q["options"] = [
                    {"id": k, "text": _mark_inline_code(v)}
                    for k, v in sorted(q["options"].items())
                ]
            q["question_text"] = _mark_inline_code(q["question_text"])
            q["explanation"] = _mark_inline_code(q["explanation"])
            return q

        for el in sec_map["quiz"]:
            if el["kind"] != "p":
                continue
            raw, md = el["raw"], el["md"]
            if re.match(r"^Quiz\s+\d+\b", raw, re.IGNORECASE):
                continue
            m_q = re.match(r"^(\d+)\.\s*(.+)$", raw)
            if m_q and not el["is_code_block"]:
                if curr_q:
                    quiz_questions_data.append(_finalize_q(curr_q))
                q_num = int(m_q.group(1))
                q_md_clean = re.sub(r"^(\*{1,3})\s*\d+\.\s*", r"\1", md)
                q_md_clean = re.sub(r"^\d+\.\s*", "", q_md_clean).strip()
                if q_md_clean.startswith("**") and q_md_clean.endswith("**") and q_md_clean.count("**") == 2:
                    q_md_clean = q_md_clean[2:-2].strip()
                curr_q = {
                    "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"spoken_social.{COURSE_ID}.quiz.{tut_num}.{q_num}")),
                    "tutorial_id": tut_uuid,
                    "tutorial_number": tut_num,
                    "question_number": q_num,
                    "question_text": q_md_clean,
                    "options": {},
                    "correct_option": "A",
                    "explanation": "",
                }
                continue
            m_opt = re.match(r"^[o•\-*]?\s*([A-D])\.\s*(.+)$", raw)
            if m_opt and curr_q and not el["is_code_block"]:
                opt_text = re.sub(r"^(\*{1,3})\s*[o•\-*]?\s*[A-D]\.\s*", r"\1", md)
                opt_text = re.sub(r"^[o•\-*]?\s*[A-D]\.\s*", "", opt_text).strip()
                curr_q["options"][m_opt.group(1)] = opt_text
                continue
            m_ans = re.match(r"^Answer:\s*([A-D])\.\s*(.*)$", raw, re.IGNORECASE)
            if m_ans and curr_q:
                curr_q["correct_option"] = m_ans.group(1).upper()
                ans_md = re.sub(r"^Answer:\s*[A-D]\.\s*", "", md, flags=re.IGNORECASE).strip()
                curr_q["explanation"] = ans_md
                continue
            if curr_q and not curr_q["options"]:
                curr_q["question_text"] = f"{curr_q['question_text']}\n\n{md}"

        if curr_q:
            quiz_questions_data.append(_finalize_q(curr_q))

    for order, assessment in enumerate(assessments_data):
        assessment["display_order"] = order

    payload = {
        "course": {
            "id": COURSE_ID,
            "title": "Introduction to Deep Learning Frameworks",
            "description": (
                "A 3-credit, 12-week online course covering Python foundations, NumPy and plotting, "
                "neural networks in PyTorch and TensorFlow, four hands-on labs, and a three-way capstone project."
            ),
            "forum_category": "Deep Learning",
            "ui_layout": "learner_pack",
            "guide": _extract_course_guide(elements, tutorial_weeks),
        },
        "programme": {
            "id": "swayam_plus",
            "name": "SWAYAM Plus",
            "code": "SWAYAM_PLUS",
            "description": "Government of India initiative for employability-focused courses.",
        },
        "batch": {
            "id": "dl-frameworks-swayam-2026-nov",
            "name": "SWAYAM Plus 2026–27",
            "course_id": COURSE_ID,
            "programme_id": "swayam_plus",
            "start_date": "2026-11-01",
            "end_date": "2027-05-31",
            "is_active": True,
        },
        "tutorials": tutorials_data,
        "tutorial_contents": tutorial_contents_data,
        "quiz_questions": quiz_questions_data,
        "assessments": assessments_data,
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"✓ Successfully generated {output_path}")
    print(f"  Tutorials: {len(tutorials_data)}")
    print(f"  TutorialContents: {len(tutorial_contents_data)}")
    print(f"  QuizQuestions: {len(quiz_questions_data)}")
    print(f"  Assessments: {len(assessments_data)}")
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse Deep Learning Frameworks docx to JSON seed data")
    parser.add_argument("--docx", default=DEFAULT_DOCX, help="Path to source docx file")
    parser.add_argument("--out", default=OUTPUT_JSON, help="Path to output JSON file")
    args = parser.parse_args()
    parse_docx(args.docx, args.out)
