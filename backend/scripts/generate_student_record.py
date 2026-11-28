"""Build a synthetic student_record.txt for the Deep Learning course's Tutorial 34.

Spoken Tutorial's original file holds real board-exam results, so it is not
republished. This one keeps its shape (region;roll;name;five marks;total, about
1.8 lakh lines, regions A-F, a few padded names for strip()) with made-up people.

Usage: python scripts/generate_student_record.py [output.zip]
"""
import io
import os
import random
import sys
import zipfile

SEED = 34
DEFAULT_OUT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "frontend/public/downloads/courses/deep-learning-frameworks/tutorial-34-parsing-data.zip",
)

REGION_COUNTS = {"A": 36401, "B": 41341, "C": 31261, "D": 25470, "E": 24780, "F": 26414}
# (mean, spread, width) per subject: language 1, language 2, maths, science, social studies.
SUBJECTS = [(74, 14, 3), (54, 15, 3), (63, 23, 2), (51, 20, 2), (63, 17, 2)]
ABSENT_RATE = 0.0004
PADDED_NAMES = 4

FIRST_NAMES = """
AADHI AAKASH ABHINAV ADITHYA AISHWARYA AJAY AKHIL AKSHAYA AMALA ANAND ANITHA ANJALI ANUSHA ARAVIND
ARJUN ARUN ARUNA ASHWIN BALAJI BHARATH BHAVANI CHANDRAN CHITRA DEEPA DEEPAK DHANUSH DHARANI DINESH
DIVYA GANESH GAYATHRI GOKUL GOWTHAM HARINI HARISH HEMA INDHU JANANI JAYA JEEVA KALAI KAMAL KANNAN
KARTHIK KAVIYA KAVYA KEERTHANA KIRAN KRISHNA LAKSHMI LOGESH MADHAN MAHESH MALATHI MANI MANOJ MEENA
MOHAN MONISHA MURALI NANDHINI NAVEEN NISHA NITHYA PAVITHRA PRABHU PRADEEP PRAKASH PRAVEEN PRIYA RAGHU
RAHUL RAJESH RAMYA RANJITH REVATHI RITHIKA SAKTHI SANDHYA SANJAY SARANYA SARAVANAN SATHISH SELVI SHALINI
SHANTHI SHRUTHI SIVA SNEHA SOWMYA SRIDHAR SRINIVASAN SUBASH SUDHA SUMATHI SURESH SURYA SWATHI TAMIL
THARUN UMA VAISHNAVI VARUN VASANTH VENKAT VIDHYA VIGNESH VIJAY VINOTH YAMINI YOGESH
""".split()
INITIALS = "ABCDEGIJKMNPRSTV"
SURNAMES = "KUMAR RAJ DEVI PRIYA LAKSHMI SELVAN MURUGAN".split()


def _name(rng: random.Random) -> str:
    first = rng.choice(FIRST_NAMES)
    shape = rng.random()
    if shape < 0.012:
        return first
    if shape < 0.76:
        return f"{first} {rng.choice(INITIALS)}"
    if shape < 0.965:
        return f"{first} {rng.choice(INITIALS)} {rng.choice(INITIALS)}"
    return f"{first} {rng.choice(SURNAMES)} {rng.choice(INITIALS)} {rng.choice(INITIALS)}"


def _mark(rng: random.Random, mean: int, spread: int) -> int:
    if rng.random() < ABSENT_RATE:
        return 0
    return max(1, min(100, round(rng.gauss(mean, spread))))


def build_lines() -> list[str]:
    rng = random.Random(SEED)
    lines = []
    roll = 10000
    for region, count in REGION_COUNTS.items():
        for _ in range(count):
            roll += 1 if rng.random() < 0.9 else rng.randint(2, 6)
            marks = [_mark(rng, mean, spread) for mean, spread, _ in SUBJECTS]
            fields = [f"{m:0{width}d}" for m, (_, _, width) in zip(marks, SUBJECTS)]
            lines.append(f"{region};{roll:06d};{_name(rng)};{';'.join(fields)};{sum(marks):03d}\n")
    for i in rng.sample(range(len(lines)), PADDED_NAMES):
        parts = lines[i].split(";")
        parts[2] = parts[2] + "  "
        lines[i] = ";".join(parts)
    return lines


def write_zip(path: str) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        info = zipfile.ZipInfo("student_record.txt", date_time=(2026, 11, 29, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        zf.writestr(info, "".join(build_lines()))
    with open(path, "wb") as f:
        f.write(buf.getvalue())


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    write_zip(out)
    print(f"Wrote {out} ({os.path.getsize(out):,} bytes)")
