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


def lesson_twelve_layout(paragraphs):
    opening, balanced = paragraphs[0].split("2NT 11-12 puan dengeli,", 1)
    opening = opening.replace(" 2♥,S 0- 5 puan 6lı", "\n2♥, ♠ 0-5 puan, 6 kart")
    balanced = "2NT — 11-12 puan dengeli. " + balanced.strip()
    singleton = paragraphs[2]
    strong_intro = paragraphs[3]
    hands = paragraphs[4:8]
    continuation = paragraphs[8].replace("}", "").strip()
    inviter = paragraphs[9:14]
    reverse_flannery, reverse_continuation = paragraphs[14].split(
        "2NT 11-12 puan dengeli,", 1,
    )
    reverse_continuation = "2NT — 11-12 puan dengeli, " + reverse_continuation
    diamond_fit = paragraphs[15]
    strong_responses = paragraphs[16:19]

    return [
        {
            "kind": "example",
            "label": "1♣ açışına sıçramalı cevaplar",
            "paragraphs": [part.strip() for part in opening.splitlines() if part.strip()],
        },
        {
            "kind": "text",
            "label": "2NT sıçraması: dengeli davet (11–12 puan)",
            "paragraphs": [balanced.strip()],
        },
        {
            "kind": "example",
            "label": "1♦–2NT: zayıf elle minör oynamak",
            "paragraphs": [paragraphs[1].removeprefix("→").strip()],
        },
        {
            "kind": "text",
            "label": "Tek renkli güçlü eller",
            "paragraphs": [singleton.strip(), strong_intro.strip()],
        },
        {
            "kind": "example",
            "label": "Güçlü el örnekleri",
            "paragraphs": [hand.strip() for hand in hands],
        },
        {
            "kind": "example",
            "label": "1♣–2NT devam konuşmaları",
            "paragraphs": [continuation, *[item.strip() for item in inviter]],
        },
        {
            "kind": "example",
            "label": "1♦–2♥: Reverse Flannery",
            "paragraphs": [part.strip() for part in reverse_flannery.splitlines() if part.strip()],
        },
        {
            "kind": "text",
            "label": "1♦–2♥ sonrası dengeli 2NT cevabı",
            "paragraphs": [reverse_continuation.strip()],
        },
        {
            "kind": "example",
            "label": "Karo fitli dengesiz davet",
            "paragraphs": [diamond_fit.strip()],
        },
        {
            "kind": "example",
            "label": "Kuvvetli devam konuşmaları",
            "paragraphs": [item.strip() for item in strong_responses],
        },
    ]


def lesson_thirteen_layout(paragraphs):
    return [
        {
            "kind": "example",
            "label": "İlk yerden 2♣: majörler (Multi Landy)",
            "paragraphs": [
                paragraphs[0].replace("1NT ya 2♣", "1NT’ye 2♣", 1).strip(),
                paragraphs[1].strip(),
            ],
        },
        {
            "kind": "example",
            "label": "İlk yerden kontr: 5+ minör ve 4 majör",
            "paragraphs": [paragraphs[2].strip(), *[item.strip() for item in paragraphs[3:6]]],
        },
        {
            "kind": "example",
            "label": "İlk yerden 2♦: en az 6 kartlı bir majör",
            "paragraphs": [paragraphs[6].strip(), paragraphs[7].strip(), *[
                item.strip() for item in paragraphs[8].splitlines()
                if item.strip() and not item.strip().startswith("1NT ye direk 2NT")
            ]],
        },
        {
            "kind": "example",
            "label": "İlk yerden 2NT: minörler",
            "paragraphs": [
                line.strip() for line in paragraphs[9].splitlines()
                if line.strip().startswith("1NT ye direk 2NT")
            ],
        },
        {
            "kind": "text",
            "label": "Son yerden dengeleme",
            "paragraphs": [paragraphs[10].strip()],
        },
        {
            "kind": "text",
            "label": "Dengeleme kontruna cevaplar",
            "paragraphs": [paragraphs[11].strip()],
        },
        {
            "kind": "text",
            "label": "Rakibin zayıf NT açışına karşı",
            "paragraphs": [paragraphs[12].replace(
                "İlk Yerden : DBL dışında tüm araya girişlerimiz aynı",
                "İlk yerden: kontr dışındaki tüm müdahalelerimiz aynı",
            ).strip()],
        },
        {
            "kind": "example",
            "label": "Zayıf NT'ye ilk ve son yerden müdahale",
            "paragraphs": [
                "İlk yerden: " + paragraphs[13].split("Son Yerden : ", 1)[0].strip(),
                "Son yerden: " + paragraphs[13].split("Son Yerden : ", 1)[1].strip(),
            ],
        },
    ]


def lesson_fourteen_layout(groups):
    final_group = groups[-1]
    intro_index = next(
        index for index, paragraph in enumerate(final_group["paragraphs"])
        if paragraph.startswith("1nt mize ceza dbl")
    )
    before_options = final_group["paragraphs"][:intro_index]
    option_text = "\n".join(final_group["paragraphs"][intro_index:])
    intro, *options = re.split(r"(?<!\w)([abc])\)", option_text)
    if len(options) != 6:
        raise ValueError("Expected three labeled follow-up options in topic 14")

    rebuilt = [
        {
            "kind": "example",
            "paragraphs": before_options,
        },
        {
            "kind": "text",
            "label": "1NT’ye ceza kontrundan sonra (Stayman ve transferler devam eder)",
            "paragraphs": [intro.strip()],
        },
    ]
    for label, content in zip(options[::2], options[1::2]):
        rebuilt.append({
            "kind": "example",
            "label": f"{label}) Seçeneği",
            "paragraphs": [line.strip() for line in content.splitlines() if line.strip()],
        })
    return [*groups[:-1], *rebuilt]


def lesson_sixteen_layout(paragraphs):
    forcing_intro, balanced_reply = paragraphs[1].splitlines()
    minor_reply, spade_invitation = paragraphs[2].splitlines()
    minor_details, doubled_opening = paragraphs[7].splitlines()
    doubled_heading, doubled_details = doubled_opening.split(
        " Herhangi bir konuşma", 1,
    )
    if len(paragraphs) != 11:
        raise ValueError("Unexpected source structure in topic 16")

    return [
        {
            "kind": "example",
            "label": "2M–2NT: açıcının elini sorgulama",
            "paragraphs": [paragraphs[0]],
        },
        {
            "kind": "text",
            "label": "2♥–2♠: 1 tur forcing",
            "paragraphs": [forcing_intro],
        },
        {
            "kind": "example",
            "label": "Açanın 2NT cevabı",
            "paragraphs": [balanced_reply],
        },
        {
            "kind": "example",
            "label": "Açanın 3♣/3♦ cevabı ve devamı",
            "paragraphs": [minor_reply, spade_invitation],
        },
        {
            "kind": "example",
            "label": "Açanın 3♥ cevabı",
            "paragraphs": [paragraphs[3]],
        },
        {
            "kind": "example",
            "label": "Açanın 3♠ cevabı",
            "paragraphs": [paragraphs[4]],
        },
        {
            "kind": "text",
            "label": "2♥/2♠ açışına 3♣/3♦: 6+ kart, 1 tur forcing",
            "paragraphs": [paragraphs[5]],
        },
        {
            "kind": "example",
            "label": "Açanın devamı: minör desteği ve dağılım",
            "paragraphs": [paragraphs[6], minor_details],
        },
        {
            "kind": "example",
            "label": "2♥/2♠ açışına kontr gelirse",
            "paragraphs": [doubled_heading, "Herhangi bir konuşma" + doubled_details,
                           paragraphs[8]],
        },
        {
            "kind": "example",
            "label": "2♥/2♠ açışına rakip araya girerse",
            "paragraphs": [paragraphs[9], paragraphs[10]],
        },
    ]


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
        elif number == 12:
            lesson["groups"] = lesson_twelve_layout(paragraphs)
        elif number == 13:
            lesson["groups"] = lesson_thirteen_layout(paragraphs)
        elif number == 14:
            lesson["groups"] = lesson_fourteen_layout(lesson["groups"])
        elif number == 16:
            lesson["groups"] = lesson_sixteen_layout(paragraphs)
        if number in (9, 12, 13, 14, 16):
            for group in lesson["groups"]:
                group["paragraphs"] = [
                    line.strip()
                    for paragraph in group["paragraphs"]
                    for line in paragraph.splitlines()
                    if line.strip()
                ]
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
