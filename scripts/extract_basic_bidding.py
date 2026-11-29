#!/usr/bin/env python3
"""Extract the supplied basic bidding presentation and its matching PDF diagrams."""

import argparse
import hashlib
import json
import posixpath
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "content" / "basic-bidding-images"
PPT_HASH = "2bd0735908045a9c0a45d0ad89b4e16abcc059277e26b2314185eb9a37fa5301"
PDF_HASH = "1fd63102049a37880e308caef696591e4e58ad38b883addda0fbfa62387bc701"
NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}
# The image-only slide headings were read from the slide images; slide 7's
# clipped final question mark is visible in the matching PDF.
IMAGE_SLIDES = {
    2: ("OYUNUN AÇILMASI", 6),
    4: ("ORTAĞIMIZ 1 MİNÖR (♣ veya ♦) OYUN AÇTI, NASIL CEVAP VERECEĞİZ", 7),
    5: ("ORTAĞIMIZ 1♥ OYUN AÇTI, NASIL CEVAP VERECEĞİZ", 8),
    6: ("ORTAĞIMIZ 1♠ AÇTI NASIL CEVAP VERECEĞİZ", 9),
    7: ("ORTAĞIMIZ 1 MAJÖR AÇTI, 13+ PUANIMIZ VARKEN (1 ÜZERİ 2 ZF) ?", 11),
    8: ("ORTAĞIMIZ 1NT (SANZATU) OYUN AÇTI NASIL CEVAP VERECEĞİZ ?", 10),
    9: ("1 MİNÖR AÇTIK, ORTAK 1 MAJÖRÜNE NASIL DEVAM EDECEĞİZ ?", 12),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text_of(paragraph):
    parts = []
    for node in paragraph:
        if node.tag == f"{{{NS['a']}}}br":
            parts.append("\n")
        elif node.tag in (f"{{{NS['a']}}}r", f"{{{NS['a']}}}fld"):
            parts.extend(t.text or "" for t in node.findall("a:t", NS))
    # U+F0E0 is the Wingdings right arrow in the supplied presentation.
    return "".join(parts).replace("\uf0e0", "→")


def shape_paragraphs(shape):
    return [text_of(p) for p in shape.findall("./p:txBody/a:p", NS)]


def image_item(src, alt, width, height, **metadata):
    return {"type": "image", "src": src, "alt": alt, "widthEmu": width,
            "heightEmu": height, **metadata}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", type=Path)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    if digest(args.pptx) != PPT_HASH or digest(args.pdf) != PDF_HASH:
        parser.error("Unexpected source checksum; this extraction is specific to the supplied documents")
    OUT.mkdir(parents=True, exist_ok=True)
    lessons = []
    with zipfile.ZipFile(args.pptx) as z:
        presentation = ET.fromstring(z.read("ppt/presentation.xml"))
        relationships = ET.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
        targets = {r.get("Id"): r.get("Target") for r in relationships}
        slide_ids = presentation.findall("./p:sldIdLst/p:sldId", NS)
        paths = [posixpath.normpath(posixpath.join("ppt", targets[s.get(f"{{{NS['r']}}}id")]))
                 for s in slide_ids]
        if paths != [f"ppt/slides/slide{i}.xml" for i in range(1, 16)]:
            raise ValueError("Unexpected presentation slide order")
        for slide, slide_path in enumerate(paths, 1):
            root = ET.fromstring(z.read(slide_path))
            shapes = root.findall("./p:cSld/p:spTree/p:sp", NS)
            source = []

            def add(item):
                source.append({"sourceParagraph": len(source) + 1, "items": [item]})

            if slide in IMAGE_SLIDES:
                title, page = IMAGE_SLIDES[slide]
                pic = root.find("./p:cSld/p:spTree/p:pic", NS)
                rel_path = f"ppt/slides/_rels/slide{slide}.xml.rels"
                rels = ET.fromstring(z.read(rel_path))
                embed = pic.find(".//a:blip", NS).get(f"{{{NS['r']}}}embed")
                target = next(r.get("Target") for r in rels if r.get("Id") == embed)
                media_path = posixpath.normpath(posixpath.join("ppt/slides", target))
                name = f"slide-{slide:02d}.png"
                (OUT / name).write_bytes(z.read(media_path))
                extent = pic.find("./p:spPr/a:xfrm/a:ext", NS)
                width, height = int(extent.get("cx")), int(extent.get("cy"))
                add(image_item(f"content/basic-bidding-images/{name}",
                               f"Slayt {slide}: özgün akış şeması", width, height,
                               sourceMedia=media_path))
                add({"type": "text", "text": f"Aynı şemanın daha net PDF kaynağı (sayfa {page}):"})
                pdf_name = f"slide-{slide:02d}-pdf-page-{page}.png"
                subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "180",
                                "-png", "-singlefile", str(args.pdf), str(OUT / pdf_name[:-4])],
                               check=True)
                # The PDF's full page is landscape A4; show at the slide image width.
                add(image_item(f"content/basic-bidding-images/{pdf_name}",
                               f"PDF sayfa {page}: {title}", width, round(width * 596.04 / 842.04),
                               pdfPage=page))
            else:
                # The first text shape is the title, even on slide 15 where
                # the slide number precedes the body in the XML.
                title = " ".join(" ".join(shape_paragraphs(shapes[0])).split())
                page = None
                body = []
                for shape in shapes[1:]:
                    paras = shape_paragraphs(shape)
                    if len(paras) == 1 and paras[0] == str(slide):
                        continue
                    if slide == 15:
                        off = shape.find("./p:spPr/a:xfrm/a:off", NS)
                        pos = (int(off.get("y")), int(off.get("x"))) if off is not None else (0, 0)
                    else:
                        pos = (len(body), 0)
                    body.append((pos, paras))
                for _, paras in sorted(body):
                    for text in paras:
                        if text.strip():
                            add({"type": "text", "text": text})
            if not title or not source:
                raise ValueError(f"Empty slide {slide}")
            lessons.append({
                "id": f"beginner-bidding-{slide:02d}", "title": title,
                "parentId": None, "sourceLabel": None,
                "reflectionPrompt": "Kaynak anlatımını inceleyin.",
                "introParagraphs": [b["sourceParagraph"] for b in source],
                "exerciseStatus": "study_only",
                "exerciseNote": "Kaynak sürekli anlatım veya akış şemasıdır; ayrı soru-cevap olarak bölünmemiştir.",
                "exercise": None, "sourceSlide": slide, "sourceSlideXml": slide_path,
                "pdfPage": page, "source": source,
            })
    data = {"schemaVersion": 1,
            "sources": {"presentation": {"filename": args.pptx.name, "sha256": PPT_HASH},
                        "pdf": {"filename": args.pdf.name, "sha256": PDF_HASH}},
            "groups": [{"id": "beginner-bidding", "title": "Temel Seviye Deklare",
                        "lessons": lessons}]}
    output = "// Generated by scripts/extract_basic_bidding.py; do not edit.\n"
    output += "globalThis.BIDDING_LESSONS = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n"
    (ROOT / "content" / "basic-bidding.js").write_text(output, encoding="utf-8")
    print(f"Extracted {len(lessons)} slides and {len(IMAGE_SLIDES) * 2} images")


if __name__ == "__main__":
    main()
