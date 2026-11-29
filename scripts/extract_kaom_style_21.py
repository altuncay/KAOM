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


def section(label, *paragraphs, kind="example"):
    return {
        "kind": kind,
        "label": label,
        "paragraphs": [paragraph for paragraph in paragraphs if paragraph.strip()],
    }


def lesson_one_layout(p):
    pair_opening, pair_responses = p[3].splitlines()
    mathe_intro, mathe_opening = p[9].splitlines()
    invite_note, asking_sequence = p[11].splitlines()
    return [
        section("Forcing 1NT kapsamı", p[0], kind="text"),
        section("1♠–1NT–2x–2♠", p[1], p[2]),
        section("1M–2M: fitli davet", pair_opening),
        section("1M–3M: davet eli seçenekleri", pair_responses),
        section("1M–1NT–2X–3M: dengeli fitli davet", p[4], p[5]),
        section("1M–1NT: açanın rebid seçenekleri", p[6]),
        section("1M–1NT–2m–2M–2NT: davet", p[7]),
        section("1M–1NT–2M–2NT: fit olmayan davet", p[8]),
        section("Mathe sorgusu: ortak davet ettiğinde", mathe_intro, mathe_opening, p[10]),
        section("1M–3M sonrası Mathe sorgusu", invite_note, asking_sequence, p[12], p[13]),
    ]


def lesson_two_layout(p):
    intervention_note, example = p[1].split("Ör;", 1)
    return [
        section("1M–2NT: açanın cevapları", p[0]),
        section("Rakip araya girerse: Jacoby yerine Truscott", intervention_note, kind="text"),
        section("1M–(X)–2NT: Truscott devamı", "Ör;" + example),
    ]


def lesson_three_layout(p):
    return [
        section("New Minor Forcing: temel koşullar", p[0], kind="text"),
        section("1♦–1♠–1NT–2♣: NmF", p[1], p[2]),
        section("1♣–1♥–1NT–2♦: NmF", p[3], p[4]),
        section("1♦–1♠–2NT–3♣: NmF", p[5], p[6]),
        section("1♣–1♠–2NT–3♦: NmF", p[7], p[8]),
        section("Majör açışından sonra NmF", p[9], kind="text"),
        section("1♥–1♠–1NT–2♣", p[10], p[11]),
        section("1♥–1♠–1NT–2♦", p[12], p[13]),
        section("12–14 / 11+ puanlı örneklerin kapsamı", p[14], kind="text"),
        section("Örnek 1: 1♦–1♠–1NT–2♣", p[15], p[16]),
        section("Örnek 2: 1♣–1♥–1NT–2♦", p[17], p[18]),
        section("Örnek 3: 1♥–1♠–1NT–2♣", p[19], p[20]),
        section("Örnek 4: 1♥–1♠–1NT–2♦", p[21], p[22]),
        section("NmF cevabında Hardy’s Style", p[23], kind="text"),
        section("NmF sonrası açanda fit varsa", p[24], p[25], kind="text"),
        section("NmF sonrası açanda fit yoksa", p[26], p[27], p[28], kind="text"),
        section("Fitli örnek: 1♦–1♠–1NT–2♣", p[29], p[30], p[31], p[32]),
        section("Fitli örnek: 1♣–1♥–1NT–2♦–3♣", p[33], p[34], p[35], p[36]),
        section("Fitli örnek: 1♣–1♥–1NT–2♦–3♦", p[37], p[38], p[39], p[40]),
    ]


def lesson_four_layout(p):
    introduction, opening = p[0].splitlines()
    return [
        section("2/1’in amacı", introduction, kind="text"),
        section("1♥–2♣: açanın devamları", opening, p[1], p[2], p[3], p[4], p[5]),
        section("1♠–2♥–3♦: dördüncü renk", p[6], p[7]),
        section("1♠–2♦–3♣: dördüncü renk", p[8], p[9]),
        section("1♦–2♣: açanın öncelikli devamı", p[10]),
        section("2/1 sonrası sıçrama yaklaşımı", p[11], kind="text"),
    ]


def lesson_five_layout(p):
    return [
        section("1NT açışına doğrudan cevaplar", *p[:8]),
        section("1NT–3♣: minör oyun / şlem araştırması", p[8]),
        section("1NT–2♣–2♥–2♠: pik daveti", p[9], p[10]),
        section("1NT–2♠–2NT: maksimum el, 3'lü fit", p[11]),
        section("1NT–2NT–3♣: maksimum el, 3'lü fit", p[12], p[13]),
        section("Majör transferi sonrası 4M: dengeli şlem daveti", p[14], p[15]),
        section("1NT–2♣–2♥–3♠: kör şlem daveti", p[16], p[17]),
        section("1NT–2♣–2♠–3♥: pik şlem daveti", p[18], p[19]),
        section("Smolen: temel açıklama", p[20], kind="text"),
        section("Smolen: 5-4 majörle to play / GF", p[21], p[22], p[23]),
        section("Smolen örneği: 6♠–4♥", p[24], p[25], p[26]),
        section("Smolen örneği: 4♠–6♥", p[27], p[28], p[29]),
    ]


def lesson_six_layout(p):
    common, first_reply = p[12].split("(1) ...", 1)
    return [
        section("İmkânsız 2♠: limit tutuş ve el örnekleri", p[0], p[1], p[2]),
        section("3 seviyesinde yeni renk: değer gösterir", p[3], kind="text"),
        section("1♥–1NT–2♣/2♦–2♠: açanın rebidleri", p[4], p[5], p[6], p[7], p[8]),
        section("Örnek el", p[9], kind="text"),
        section("İki devam örneğinin ortak açıklaması", common, kind="text"),
        section("Örnek (1): 1♥–1NT–2♦", p[10], "(1) ..." + first_reply),
        section("Örnek (2): 1♥–1NT–2♥", p[11], p[13]),
    ]


def lesson_seven_layout(p):
    left = []
    right = []
    for paragraph in p[9:16]:
        left_call, separator, right_call = paragraph.partition(" · ")
        if left_call.strip():
            left.append(left_call.strip())
        if separator and right_call.strip():
            right.append(right_call.strip())
    return [
        section("2♦ açışına ilk cevaplar", p[0], p[1], p[2]),
        section("2♦–2NT: GF el sorgusu ve açanın cevapları", p[3], *p[4:8], p[8]),
        section("2♦–3♣: açanın devamları", *left),
        section("2♦–3♦: açanın devamları", *right),
        section("2♦–2♥/2♠: to play sonrası maksimum açanın devamları", *p[16:19]),
        section("2♦ açışına rakip müdahale ederse", p[19], kind="text"),
    ]


def lesson_eight_layout(p):
    invitation, notes = p[3].split(" 2H den sonra", 1)
    no_gf_note, alternative = notes.split(" NOT:", 1)
    return [
        section("1♦–2♥: Reverse Flannery, 5♠+4♥", p[0]),
        section("Açanın (1) normal eli: pass/düzelt veya minöre dön", p[1]),
        section("Açanın (2) 2NT rebidi: 2254/1354, 17–18 puan", p[2]),
        section("Açanın (3) 3M rebidi: fitli davet", invitation),
        section("2♥ sonrası GF yok", "2H den sonra" + no_gf_note, "NOT:" + alternative,
                kind="text"),
    ]


def lesson_ten_layout(p):
    return [
        section("2NT açışına doğrudan cevaplar", *p[:5]),
        section("2NT–3♣: Stayman", p[5]),
        section("2NT–3♣–3♦: 4-5 majör", p[6]),
        section("2NT–3♣–3NT: 6-4/4-6 majör", p[7]),
        section("2NT–3♦/3♥: transfer sonrası fit", p[8], p[9], p[10]),
        section("2NT–3♠: minör ası ve devamı", p[11], p[12]),
        section("2NT–4♣: karo + majör void", p[13], p[14]),
        section("Transferle tatlı şlem daveti", p[15], p[16]),
    ]


def lesson_eleven_layout(p):
    return [
        section("Inverted Minor sonrası genel yaklaşım", p[0], kind="text"),
        section("Örnek 1: 1♦–2♦–2NT–3♠", *p[1:8]),
        section("Örnek 2: 1♣–2♣–2♥–3♦", *p[8:15]),
    ]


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
        section("Minör açış + 1M cevabı sonrası 2NT",
            left_opening.strip(), left_nt.strip(), left_note.strip(), *left_calls,
        ),
        section("Majör açış + 1NT cevabı sonrası 2NT",
            right_opening.strip(), right_nt.strip(), right_note.strip(), *right_calls,
        ),
    ]

    for index, label in ((11, "1♥–1NT–2NT: transfer ve devamı"),
                         (13, "1♥–1NT–2NT: şlem araştırması")):
        calls = [
            line.strip()
            for example in paragraphs[index:index + 2]
            for line in example.splitlines()
            if line.strip()
        ]
        if calls:
            groups.append(section(label, *calls))
    calls = [
        line.strip()
        for example in paragraphs[15:]
        for line in example.splitlines()
        if line.strip()
    ]
    if calls:
        groups.append(section("1♠–1NT–2NT: kör fiti", *calls))
    return groups


def lesson_fifteen_layout(p):
    return [
        section("2♦ Multi’ye kontr: negatif", p[0]),
        section("2♦ Multi’ye 2♥: negatif", p[1]),
        section("2♦ Multi’ye 2♠: natürel", p[2]),
        section("2♦ Multi’ye 2NT: dengeli", p[3]),
        section("2♦ Multi’ye 3♣: natürel trefl", p[4]),
        section("2♦ Multi’ye 3♦: natürel karo", p[5]),
        section("2♦ Multi’ye 3♥: natürel kör", p[6]),
        section("2♦ Multi’ye 3♠: kuvvetli natürel pik", p[7]),
        section("2♦ Multi’ye 3NT: oynamak için", p[8]),
        section("2♦ Multi’ye 4♣/4♦: minör + majör 5-5", p[9]),
    ]


def lesson_seventeen_layout(p):
    fourth_suit, opener_note = p[7].split(" Cevapçının", 1)
    return [
        section("2♣–2♦–3♥: koz ve şlem ilgisi", p[0], p[1]),
        section("1M–1NT–4M: as ve şlem fazlası", p[2], p[3]),
        section("Namyats: kuvvetli majör açışı", p[4], p[5], kind="text"),
        section("Namyats 4♣: körler", p[6], p[8]),
        section("Namyats 4♦: pikler", fourth_suit, p[9]),
        section("Namyats devamı: üst renk ve kayıp kontrolü",
                "Cevapçının" + opener_note, p[10], kind="text"),
    ]


def lesson_eighteen_layout(p):
    return [
        section("Kuvvetli majör fitinde genel ilke", p[0], kind="text"),
        section("1♥–2NT: Jacoby", p[1]),
        section("1M–3M: fitli GF", p[2]),
        section("4♣/4♦/4♥: 10-12 puan, 4+ fit", p[3]),
        section("Direkt 4NT: kuvvetli kontrol eli", p[4]),
        section("1♥–4♠: Voidwood", p[5]),
        section("1M açışına kontr sonrası devre dışı kalanlar", p[6], kind="text"),
    ]


def lesson_nineteen_layout(p):
    last_pair, second_auction = p[5].split(" (P)-P-(3M)-4min=", 1)
    return [
        section("Rakibin 3 seviyeli açışına genel yaklaşım", p[0], kind="text"),
        section("Rakip 3x açtıktan sonra 3NT: oynamak için", p[1]),
        section("(3m)–P–(3NT)–4 diğer minör: iki renkli 5-5", p[2]),
        section("(3♦)–P–P–4♣: karo + majör 5-5", p[3]),
        section("(3♣)–P–P–4♦: trefl + majör 5-5", p[4]),
        section("(3M)–P–P–4min: minör + diğer majör 5-5", last_pair),
        section("(P)–P–(3M)–4min: minör + diğer majör 5-5",
                "(P)-P-(3M)-4min=" + second_auction),
    ]


def lesson_twenty_layout(p):
    penalty, majors = p[0].splitlines()
    return [
        section("1X–(1NT)–kontr: ceza", penalty),
        section("1X–(1NT)–2♣: majörler ve devamı", majors, p[1]),
    ]


def lesson_twenty_one_layout(p):
    notrump, fit_response = p[1].splitlines()
    return [
        section("1♠–(2♣)–2♦/2♥: 1 tur forcing", p[0]),
        section("1♠–(2♣)–2NT: fitsiz davet", notrump),
        section("1M–(2x)–3x: 3+ fit", fit_response),
        section("Rakip girdikten sonra renk tekrarları", p[2], kind="text"),
        section("1♥–(1♠)–2♣–2♦–(P)–3♣", p[3], p[4]),
    ]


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
    diamond_x_responses = paragraphs[9].splitlines()
    if len(diamond_x_responses) != 4:
        raise ValueError("Unexpected 2♦-X responses in topic 13")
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
            "paragraphs": [paragraphs[6].strip(), paragraphs[7].strip()],
        },
        {
            "kind": "example",
            "label": "2♦ üzerine kontr: Pass, XX veya 2M",
            "paragraphs": [paragraphs[8].strip(), *[
                item.strip() for item in diamond_x_responses[:3]
            ]],
        },
        {
            "kind": "example",
            "label": "İlk yerden 2NT: minörler",
            "paragraphs": [diamond_x_responses[3].strip()],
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
    earlier_groups = groups[:-1]
    earlier_labels = [
        "1NT–Pass–2x–DBL: olumsuz cevaplar",
        "1NT–Pass–2x–DBL–Pass–Pass: sürkontr",
        "1NT–Pass–2x–2y: olumlu cevaplar",
        "1NT–2x–DBL: negatif giriş",
        "1NT–Pass–Pass–2x–DBL: maksimum el",
        "1NT–Pass–Pass–2x–Pass–Pass–DBL: negatif",
        "1NT–2x–Pass–Pass–DBL: negatif",
        "2NT–3x–DBL: negatif",
        "2NT–3x–Pass–Pass–DBL: negatif",
        "2NT–Pass–3x–DBL: pas cevabı",
    ]
    if len(earlier_groups) != len(earlier_labels):
        raise ValueError("Unexpected conversation groups in topic 14")
    for group, label in zip(earlier_groups, earlier_labels):
        group["label"] = label
    split_group = earlier_groups[6]
    split_index = next(
        index for index, paragraph in enumerate(split_group["paragraphs"])
        if paragraph.startswith("2NT – PASS – PASS –3x")
    )
    earlier_groups[6:7] = [
        section(earlier_labels[6], *split_group["paragraphs"][:split_index]),
        section("2NT–Pass–Pass–3x–DBL: maksimum el",
                *split_group["paragraphs"][split_index:]),
    ]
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
            "label": "2NT–Pass–3x–DBL–Pass–Pass: sürkontrla devam",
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
    return [*earlier_groups, *rebuilt]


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
        if number == 1:
            lesson["groups"] = lesson_one_layout(paragraphs)
        elif number == 2:
            lesson["groups"] = lesson_two_layout(paragraphs)
        elif number == 3:
            lesson["groups"] = lesson_three_layout(paragraphs)
        elif number == 4:
            lesson["groups"] = lesson_four_layout(paragraphs)
        elif number == 5:
            lesson["groups"] = lesson_five_layout(paragraphs)
        elif number == 6:
            lesson["groups"] = lesson_six_layout(paragraphs)
        elif number == 7:
            lesson["groups"] = lesson_seven_layout(paragraphs)
        elif number == 8:
            lesson["groups"] = lesson_eight_layout(paragraphs)
        elif number == 9:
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
        elif number == 10:
            lesson["groups"] = lesson_ten_layout(paragraphs)
        elif number == 11:
            lesson["groups"] = lesson_eleven_layout(paragraphs)
        elif number == 15:
            lesson["groups"] = lesson_fifteen_layout(paragraphs)
        elif number == 17:
            lesson["groups"] = lesson_seventeen_layout(paragraphs)
        elif number == 18:
            lesson["groups"] = lesson_eighteen_layout(paragraphs)
        elif number == 19:
            lesson["groups"] = lesson_nineteen_layout(paragraphs)
        elif number == 20:
            lesson["groups"] = lesson_twenty_layout(paragraphs)
        elif number == 21:
            lesson["groups"] = lesson_twenty_one_layout(paragraphs)
        if number in range(1, 22):
            for group in lesson["groups"]:
                group["paragraphs"] = [
                    line.strip()
                    for paragraph in group["paragraphs"]
                    for line in paragraph.splitlines()
                    if line.strip()
                ]
        if number in (9, 12, 13, 14, 16):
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
