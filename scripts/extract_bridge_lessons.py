#!/usr/bin/env python3
"""Extract the supplied bridge DOCX into a browser-loadable, lossless lesson sequence."""

import argparse
import hashlib
import json
import posixpath
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}
W = "{%s}" % NS["w"]
R = "{%s}" % NS["r"]
SOURCE_SHA256 = "1074b1a390aa8f2acd0688ef360c91adf57eae914d83ad6843d635671c3fa2f7"

# The teaching selections are source paragraphs, not rewritten recommendations.
# When there is an exercise, they exclude its answer and solved full-deal diagrams.
TEACHING = {
    "defense-002": [4, 6, 8, 10],
    "defense-019": [20, 21, 22, 23, 24],
    "defense-026": [27, 28, 29, 30, 31],
    "defense-040": [41, 42, 43],
    "defense-056": [57],
    "defense-065": [66, 67],
    "defense-069": [70, 71, 73, 74, 76, 77, 79, 80, 82, 83, 85],
    "defense-087": [],
    "defense-099": [100, 101, 102, 103, 104],
    "defense-112": [113],
    "defense-123": [],
    "defense-139": [],
    "defense-148": [150, 152],
    "defense-180": [],
    "defense-193": [194, 195],
    "defense-208": [209],
    "declarer-231": [232, 233, 234, 235, 236, 237],
    "declarer-257": [258],
    "declarer-303": [304, 305, 306, 307, 308, 309],
    "declarer-332": [333],
    "declarer-334": [336, 338],
    "declarer-347": [349, 351, 352],
    "declarer-354": [356, 357, 358, 359, 360, 361, 363],
    "declarer-365": [366, 367, 369, 371, 372],
    "declarer-374": [],
    "declarer-398": [],
}

# Hand-selected source paragraph boundaries, not inferred from punctuation.
EXERCISES = {
    "defense-087": ([93, 95], [96, 97]),
    "defense-123": ([125, 127], [128, 129]),
    "defense-139": ([140, 142], [143, 145, 146]),
    "defense-148": ([173, 175], [176, 177, 178]),
    "defense-180": ([182, 183, 184, 185], [187, 188, 189, 190, 191]),
    "declarer-231": ([241, 242], [243, 244, 245]),
    "declarer-257": ([281, 282, 284], [285, 286]),
    "declarer-374": ([378, 380], [381, 382, 383, 384, 386, 387]),
    "declarer-398": ([403, 404, 405], [406, 407, 408, 409]),
}

STUDY_ONLY_NOTES = {
    "defense-002": "Soru ve değerlendirme aynı paragrafta; son örnek açık bir soru ve tam çözüm içermiyor.",
    "defense-019": "Kaynak bu eli soru olarak ayırmadan çözüyor.",
    "defense-026": "Örnekler soru olarak ayrılmamış; son örnekte bütün eller gösteriliyor.",
    "defense-040": "Örnekler ayrı bir soru olmadan açıklanıyor.",
    "defense-056": "Sorunun şekli dört eli gösteriyor; gizli ellerin ayrı hazırlanması gerekli.",
    "defense-065": "Kaynak açık bir soru yerine çözülmüş renk örneği veriyor.",
    "defense-069": "Kaynak açık bir soru yerine çözülmüş renk örnekleri veriyor.",
    "defense-099": "Tek trefl sorusu önceki açıklamaya bağlı; o açıklama ace ve trefl devamını zaten anlatıyor.",
    "defense-112": "Örnek açık bir soru olmadan sonuçla birlikte veriliyor.",
    "defense-193": "Örneklerde soru ve önerilen hamle aynı paragrafta.",
    "defense-208": "213. paragraf bir oyun olayı anlatıyor; hangi kararın sorulduğu açık değil.",
    "declarer-303": "Örnekler açık bir soru olmadan çözümlenmiş; ilk tam el dört eli gösteriyor.",
    "declarer-332": "Bu üst başlık bir giriş; örnekler alt başlıklardadır.",
    "declarer-334": "Sorunun şekli dört eli gösteriyor; gizli ellerin ayrı hazırlanması gerekli.",
    "declarer-347": "Kaynak açık bir soru yerine çözülmüş bir örnek veriyor.",
    "declarer-354": "Karar ve önerilen oyun aynı paragrafta; ayrı soru yok.",
    "declarer-365": "Karar ve önerilen oyun aynı paragrafta; ayrı soru yok.",
}

EXERCISE_NOTES = {
    "defense-087": "Öğretici renk örneği aynı onörü işaret ettiği için soru öncesine alınmadı.",
    "defense-123": "Kaynak beşinci löveyi soruyor; yanıt ve dört el sonradan gösterilmeli.",
    "defense-139": "Kaynakta sorudan önce ayrı bir genel anlatım yok.",
    "defense-148": "Diğer üç soru için kaynak şekilleri dört eli açıyor.",
    "defense-180": "181. paragraftaki kural bu eldeki atağı açıkça söyler; sorudan önce gösterilmez.",
    "declarer-231": "İkinci sorunun şekli dört eli açıyor; yalnız ilk örnek ayrıldı.",
    "declarer-257": "İlk planlama örneği dört eli açıyor ve yazılı açıklaması eksik; ikinci örnek ayrıldı.",
    "declarer-374": "Giriş doğrudan çözüm yöntemini, 381–382 ipuçlarını açıklar; ikinci örnek dört eli açıyor.",
    "declarer-398": "Kaynak yanıtı rakibin kartlarına ve antrelere bağlıdır; tek kesin cevap gibi puanlamayın.",
}


def text_of(element):
    return "".join(node.text or "" for node in element.iter(W + "t"))


def red_heading(paragraph):
    return bool(text_of(paragraph).strip()) and any(
        run.find("w:rPr/w:color", NS) is not None
        and run.find("w:rPr/w:color", NS).get(W + "val", "").upper() == "FF0000"
        and text_of(run).strip()
        for run in paragraph.findall(".//w:r", NS)
    )


def extract(source, output):
    source_bytes = source.read_bytes()
    digest = hashlib.sha256(source_bytes).hexdigest()
    if digest != SOURCE_SHA256:
        raise ValueError("Unexpected DOCX version; inspect structure before importing.")

    media_dir = output / "content" / "bridge-images"
    media_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(source) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
        body = root.find("w:body", NS)
        rels = ET.fromstring(archive.read("word/_rels/document.xml.rels"))
        relationships = {item.get("Id"): item.get("Target") for item in rels}
        groups = []
        current_group = current_lesson = parent = None
        image_count = 0
        visited_paragraphs = []
        heading_indices = []
        num_counters = {}
        saved_images = set()

        def image_item(drawing):
            nonlocal image_count
            blip = drawing.find(".//a:blip", NS)
            extent = drawing.find(".//wp:extent", NS)
            crop = drawing.find(".//a:srcRect", NS)
            transform = drawing.find(".//a:xfrm", NS)
            if blip is None or extent is None or blip.get(R + "embed") not in relationships:
                raise ValueError("Unsupported or unresolved drawing")
            if (crop is not None and crop.attrib) or (transform is not None and transform.attrib):
                raise ValueError("Image crop or transform needs manual handling")
            target = relationships[blip.get(R + "embed")]
            if not re.fullmatch(r"media/image\d+\.(?:png|jpeg)", target):
                raise ValueError("Unexpected image target: " + repr(target))
            member = posixpath.join("word", target)
            filename = posixpath.basename(target)
            data = archive.read(member)
            (media_dir / filename).write_bytes(data)
            saved_images.add(filename)
            image_count += 1
            return {
                "type": "image",
                "src": "content/bridge-images/" + filename,
                "alt": "Kaynak şekil %d" % image_count,
                "widthEmu": int(extent.get("cx")),
                "heightEmu": int(extent.get("cy")),
                "sha256": hashlib.sha256(data).hexdigest(),
            }

        def paragraph_block(paragraph, index):
            items = []
            for run in paragraph.findall(".//w:r", NS):
                for child in run:
                    if child.tag == W + "t":
                        items.append({"type": "text", "text": child.text or ""})
                    elif child.tag == W + "tab":
                        items.append({"type": "text", "text": "\t"})
                    elif child.tag in (W + "br", W + "cr"):
                        items.append({"type": "text", "text": "\n"})
                    elif child.tag == W + "noBreakHyphen":
                        items.append({"type": "text", "text": "\u2011"})
                    elif child.tag == W + "softHyphen":
                        items.append({"type": "text", "text": "\u00ad"})
                    elif child.tag == W + "drawing":
                        items.append(image_item(child))
                    elif child.tag not in (W + "rPr", W + "lastRenderedPageBreak"):
                        raise ValueError("Unsupported run element at paragraph %d: %s" % (index, child.tag))
            return {"sourceParagraph": index, "items": items}

        for index, element in enumerate(body):
            if element.tag != W + "p":
                if current_group is not None and element.tag != W + "sectPr":
                    raise ValueError("Unsupported body element at %d" % index)
                continue
            text = text_of(element).strip()
            if text in ("DEFANS TEKNİKLERİ", "YER OYUNU TEKNİKLERİ"):
                current_group = {
                    "id": "defense" if text.startswith("DEFANS") else "declarer",
                    "title": text,
                    "lessons": [],
                }
                groups.append(current_group)
                current_lesson = parent = None
                continue
            if current_group is None:
                continue
            if red_heading(element):
                heading_indices.append(index)
                num_id = element.find("w:pPr/w:numPr/w:numId", NS)
                label = None
                parent_id = None
                if num_id is not None:
                    if parent is None or num_id.get(W + "val") != "1":
                        raise ValueError("Unexpected numbered heading")
                    num_counters["1"] = num_counters.get("1", 0) + 1
                    label = chr(ord("a") + num_counters["1"] - 1) + ")"
                    parent_id = parent["id"]
                lesson = {
                    "id": "%s-%03d" % (current_group["id"], index),
                    "title": text,
                    "sourceParagraph": index,
                    "parentId": parent_id,
                    "sourceLabel": label,
                    "reviewRequired": True,
                    "reflectionPrompt": "Kaynak anlatımını inceleyin.",
                    "introParagraphs": [],
                    "exerciseStatus": None,
                    "exerciseNote": None,
                    "questionCandidates": [],
                    "exercise": None,
                    "source": [],
                }
                current_group["lessons"].append(lesson)
                current_lesson = lesson
                if num_id is None:
                    parent = lesson
                continue
            if current_lesson is None:
                if text or element.find(".//w:drawing", NS) is not None:
                    raise ValueError("Unassigned source content at paragraph %d" % index)
                continue
            block = paragraph_block(element, index)
            current_lesson["source"].append(block)
            visited_paragraphs.append(index)
            if "?" in "".join(item.get("text", "") for item in block["items"]):
                current_lesson["questionCandidates"].append(index)

        lessons = [lesson for group in groups for lesson in group["lessons"]]
        lesson_ids = {lesson["id"] for lesson in lessons}
        if (set(TEACHING) != lesson_ids or set(EXERCISES) | set(STUDY_ONLY_NOTES) != lesson_ids
                or set(EXERCISES) & set(STUDY_ONLY_NOTES) or set(EXERCISES) != set(EXERCISE_NOTES)):
            raise ValueError("Every lesson must have exactly one reviewed classification")
        for lesson in lessons:
            lesson_id = lesson["id"]
            blocks = {block["sourceParagraph"]: block for block in lesson["source"]}
            intro = TEACHING[lesson_id]
            if intro != sorted(set(intro)) or not set(intro) <= blocks.keys():
                raise ValueError("Invalid teaching boundaries in " + lesson_id)
            lesson["introParagraphs"] = intro
            if lesson_id not in EXERCISES:
                lesson["exerciseStatus"] = "study_only"
                lesson["exerciseNote"] = STUDY_ONLY_NOTES[lesson_id]
                continue
            question, answer = EXERCISES[lesson_id]
            if (not question or not answer or question != sorted(set(question))
                    or answer != sorted(set(answer)) or not set(question + answer) <= blocks.keys()
                    or max(question) >= min(answer)
                    or (intro and max(intro) >= min(question))):
                raise ValueError("Invalid exercise boundaries in " + lesson_id)
            if not any("?" in "".join(item.get("text", "") for item in blocks[i]["items"]) for i in question):
                raise ValueError("Missing source question in " + lesson_id)
            lesson["exerciseStatus"] = "source_question"
            lesson["exerciseNote"] = EXERCISE_NOTES[lesson_id]
            lesson["exercise"] = {
                "introParagraphs": intro,
                "questionParagraphs": question,
                "answerParagraphs": answer,
                "reviewRequired": True,
            }
        # Fail closed if this particular source changes or a lesson/image disappears.
        if [g["id"] for g in groups] != ["defense", "declarer"]:
            raise ValueError("Unexpected source groups")
        if len(lessons) != len(heading_indices) or len(lessons) != 26:
            raise ValueError("Unexpected red-heading count: %d" % len(lessons))
        if image_count != 75 or len(saved_images) != 75:
            raise ValueError("Unexpected section image count: %d, unique %d" % (image_count, len(saved_images)))
        expected = [
            i for i in range(2, len(body))
            if body[i].tag == W + "p" and i not in heading_indices and i != 230
        ]
        if visited_paragraphs != expected:
            raise ValueError("Source paragraph coverage mismatch")

    result = {
        "schemaVersion": 1,
        "source": {"filename": source.name, "sha256": digest},
        "counts": {
            "lessons": len(lessons), "exercises": len(EXERCISES),
            "studyOnly": len(STUDY_ONLY_NOTES),
            "imageOccurrences": image_count, "uniqueImages": len(saved_images),
        },
        "groups": groups,
    }
    data = json.dumps(result, ensure_ascii=False, indent=2)
    (output / "content" / "bridge-lessons.js").write_text(
        "// Generated by scripts/extract_bridge_lessons.py; do not edit.\n"
        "globalThis.BRIDGE_LESSONS = " + data + ";\n", encoding="utf-8"
    )
    print("Imported %d lessons, %d images; groups: %s" % (
        len(lessons), image_count, ", ".join("%s=%d" % (g["id"], len(g["lessons"])) for g in groups)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path)
    parser.add_argument("--output-root", type=Path, default=Path("."))
    args = parser.parse_args()
    extract(args.docx, args.output_root)
