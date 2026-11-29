#!/usr/bin/env python3
"""Extract numbered KAOM Style 2/1 topics from the supplied PDF."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "content" / "kaom-style-21.js"
PDF_SHA256 = "5ab17103fed604d1b9f8ba2b6c276dd4bc3aac8d1098403159e6564e6dc113a0"
SUIT_GLYPHS = {
    "\uf0a7": "♣",
    "\uf0a8": "♦",
    "\uf0a9": "♥",
    "\uf0aa": "♠",
    "\uf0e0": "→",
    "\uf0e8": "→",
}
SECTION_PREFIXES = [
    "Forsing 1NT", "Jacoby 2NT", "New Minor", "2/1", "1NT Açışı",
    "İmkansız 2", "Flannery", "1♦ açışımıza", "1x açıp", "2NT Açışı",
    "Inverted Minor", "1 seviyede", "Rakibin NT sine Multi LANDY",
    "Sanzatularımıza", "2D Multi", "Zayıf 2 majör",
    "Kuvvetli Majör elleri", "Kuvvetli Majör fiti", "Rakip 3x",
    "Rakip 1NT", "Rakip araya",
]
OPENING = re.compile(
    r"^\s*(?:1(?:NT|[CDHS♣♦♥♠]|[MmXx])|2(?:NT|[CDHS♣♦♥♠]))"
    r"\s*(?:[-– ]{1,3})\s*(?:[1-7](?:NT|[CDHS♣♦♥♠MmXx])|[PX]|DBL|RDBL)",
    re.IGNORECASE,
)
BID_LINE = re.compile(
    r"^\s*(?:[1-7](?:NT|N|[CDHS♣♦♥♠]|[CDHS]|[MmXx])|PASS|P|DBL|RDBL|XX|X)"
    r"\s*(?:[-–;:→ ]|$)",
    re.IGNORECASE,
)
BID_CALL = re.compile(
    r"(?<![A-Za-z0-9])([1-7])\s*(NT|N|[♣♦♥♠]|[CDHS]|[MmXx])"
    r"(?=$|[\s;,:→\-–])",
    re.IGNORECASE,
)
EXAMPLE_LABEL = re.compile(r"^\s*(?:Ör(?:nekler?)?[:;.]|Birkaç örnek)", re.IGNORECASE)
TOPIC_LABEL = re.compile(
    r"^\s*(?:Mathe Sorgusu|Namyats|Smolen elleri|NOT\s*[:;]|Bazen |"
    r"Yeni minor |Yeni Minor |Fit yokken |Fitimiz |Rakibin Zayıf NT sine Karşı)",
    re.IGNORECASE,
)


def is_bid_line(line):
    if re.match(r"^\s*[1-7][♣♦♥♠]\s*/", line):
        return False
    if re.match(r"^\s*PASS\b", line, re.IGNORECASE):
        return bool(re.match(r"^\s*PASS\s*(?:[-–;:→=]|$)", line, re.IGNORECASE))
    if re.match(r"^\s*P\b", line, re.IGNORECASE):
        return bool(re.match(r"^\s*P\s*(?:[-–;:→=]|$)", line, re.IGNORECASE))
    return bool(BID_LINE.match(line))


def join_layout_lines(lines):
    result = []
    for line in lines:
        if result and is_bid_line(line):
            result.append("\n" + line)
        elif result:
            result.append(" " + line)
        else:
            result.append(line)
    return "".join(result)


def topic_groups(paragraphs):
    groups = []
    current = []
    kind = None
    pending_example_label = False

    def flush():
        nonlocal current, kind
        if current:
            groups.append({"kind": kind, "paragraphs": current})
        current, kind = [], None

    def bid_rank(token):
        level, suit = BID_CALL.match(token).groups()
        suit = suit.upper()
        suit_order = {
            "C": 0, "♣": 0, "D": 1, "♦": 1, "H": 2, "♥": 2,
            "S": 3, "♠": 3, "M": 3, "X": 0, "N": 4, "NT": 4,
        }
        return (int(level) - 1) * 5 + suit_order[suit]

    def latest_bid_rank(lines):
        bids = [match.group(0) for line in lines for match in BID_CALL.finditer(line)]
        return bid_rank(bids[-1]) if bids else None

    for paragraph in paragraphs:
        for line in paragraph.splitlines():
            line = line.strip()
            if not line:
                continue
            if EXAMPLE_LABEL.match(line):
                flush()
                current, kind, pending_example_label = [line], "example", True
            elif TOPIC_LABEL.match(line):
                flush()
                current, kind = [line], "text"
                pending_example_label = False
            elif OPENING.match(line):
                opening = BID_CALL.match(line)
                rank = bid_rank(opening.group(0)) if opening else None
                if not pending_example_label:
                    previous_rank = latest_bid_rank(current)
                    if kind != "example" or previous_rank is None or rank <= previous_rank:
                        flush()
                current.append(line) if current else current.extend([line])
                kind = "example"
                pending_example_label = False
            elif kind == "example":
                current.append(line)
            elif is_bid_line(line):
                flush()
                current, kind = [line], "example"
            else:
                pending_example_label = False
                if kind != "text":
                    flush()
                    kind = "text"
                current.append(line)
    flush()
    return groups


def join_page_continuations(paragraphs):
    joined = []
    for paragraph in paragraphs:
        if (joined and paragraph and paragraph[0].islower()
                and not joined[-1].rstrip().endswith((".", "!", "?", "…"))):
            joined[-1] += " " + paragraph
        else:
            joined.append(paragraph)
    return joined


def lesson_nine_layout(paragraphs):
    preamble = paragraphs[0].splitlines()
    left_opening, right_opening = preamble[1].split(" · ", 1)
    left_nt, right_nt_note = preamble[2].split(" · ", 1)
    right_nt, notes = right_nt_note.split(" Açış minör ise ", 1)
    left_note, right_note = ("Açış minör ise " + notes).split(", Açış Majör ise ", 1)
    right_note = "Açış Majör ise " + right_note

    left_calls = []
    right_calls = []
    for paragraph in paragraphs[1:6]:
        for line in paragraph.splitlines():
            left, separator, right = line.partition(" · ")
            if left.strip():
                left_calls.append(left.strip())
            if separator and right.strip():
                right_calls.append(right.strip().replace(" · ", " "))
    for paragraph in paragraphs[6:11]:
        right_calls.extend(line.strip().replace(" · ", " ")
                           for line in paragraph.splitlines() if line.strip())

    groups = [
        {"kind": "example", "paragraphs": [
            left_opening.strip(), left_nt.strip(), left_note.strip(), *left_calls,
        ]},
        {"kind": "example", "paragraphs": [
            right_opening.strip(), right_nt.strip(), right_note.strip(), *right_calls,
        ]},
    ]

    for index in (11, 13):
        calls = [
            line.strip()
            for example in paragraphs[index:index + 2]
            for line in example.splitlines()
            if line.strip()
        ]
        if calls:
            groups.append({"kind": "example", "paragraphs": calls})
    calls = [
        line.strip()
        for example in paragraphs[15:]
        for line in example.splitlines()
        if line.strip()
    ]
    if calls:
        groups.append({"kind": "example", "paragraphs": calls})
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256(args.pdf.read_bytes()).hexdigest()
    if digest != PDF_SHA256:
        parser.error("Unexpected source checksum; this extraction is specific to the supplied PDF")
    text = subprocess.run(
        ["pdftotext", "-layout", str(args.pdf), "-"],
        check=True, capture_output=True, text=True,
    ).stdout
    lines = [line.translate(str.maketrans(SUIT_GLYPHS)) for line in text.splitlines()]

    starts = []
    expected = 1
    for index, line in enumerate(lines):
        match = re.match(r"^\s*(\d{1,2})\s*-\s*(.*?)\s*$", line)
        if (match and int(match.group(1)) == expected
                and match.group(2).strip().startswith(SECTION_PREFIXES[expected - 1])):
            starts.append((index, match.group(2).strip()))
            expected += 1
    if expected != 22:
        raise ValueError(f"Expected 21 ordered topics, found {expected - 1}")

    lessons = []
    for number, (start, title) in enumerate(starts, 1):
        end = starts[number][0] if number < len(starts) else len(lines)
        paragraphs = []
        current = []
        for raw in lines[start + 1:end]:
            line = raw.strip()
            if not line or re.fullmatch(r"\d{1,2}", line):
                if current:
                    paragraphs.append(join_layout_lines(current))
                    current = []
                continue
            line = re.sub(r"[ \t]{4,}", "  ·  ", line)
            line = re.sub(r"[ \t]+", " ", line).strip()
            if line:
                current.append(line)
        if current:
            paragraphs.append(join_layout_lines(current))
        paragraphs = join_page_continuations(paragraphs)
        if not paragraphs:
            raise ValueError(f"Topic {number} has no content")
        lesson = {
            "id": f"kaom-style21-{number:02d}",
            "title": title,
            "source": paragraphs,
            "groups": topic_groups(paragraphs),
        }
        if number == 9:
            lesson["title"] += " konuşmalar"
            lesson["groups"] = lesson_nine_layout(paragraphs)
            lesson["source"] = [
                text for group in lesson["groups"] for text in group["paragraphs"]
            ]
        lessons.append(lesson)

    data = {
        "id": "kaom-style-21",
        "title": "KAOM Style 2/1",
        "sourceLabel": "KAOM Özel Anlaşmalar · Mayıs 2026",
        "sourceSha256": PDF_SHA256,
        "lessons": lessons,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        "// Generated by scripts/extract_kaom_style_21.py; do not edit.\n"
        "globalThis.KAOM_STYLE_21 = "
        + json.dumps(data, ensure_ascii=False, indent=2)
        + ";\n",
        encoding="utf-8",
    )
    print(f"Extracted {len(lessons)} topics")


if __name__ == "__main__":
    main()
