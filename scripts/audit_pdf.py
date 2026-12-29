"""Read a SOLIDWORKS PDF. Flag candidates for review and render pages. Requires PyMuPDF."""

from pathlib import Path
import json
import argparse
import re

try:
    import pymupdf as fitz
except ImportError:
    import fitz

SHEETS = {
    "A0": (841, 1189),
    "A1": (594, 841),
    "A2": (420, 594),
    "A3": (297, 420),
    "A4": (210, 297),
}
PATTERNS = {
    "占位或未解析属性": r"<未指定>|未定义材料|图样名称|图样代号|\$PRP(?:SHEET)?\s*:|<MOD-DIAM>|<DIM>|\ufffd",
    "复核模板来源": r"嘉立创|Ican工具箱|大国工匠|迈迪信息|MDSOFT",
    "与已批准要求核对": r"未注倒角|未注圆角|未注公差|未注尺寸公差|其余\s*$|未注粗糙度|去锐边",
}


def position(r):
    return [round(v * 25.4 / 72, 1) for v in r]


def audit(page):
    size = position(page.rect)[2:]
    fmt = next(
        (
            k
            for k, d in SHEETS.items()
            if all(abs(a - b) < 1.5 for a, b in zip(d, sorted(size)))
        ),
        "非标准或加长幅",
    )
    flags, spans, fonts, overlaps = [], [], set(), []
    for block in page.get_text("dict", flags=0)["blocks"]:
        for line in block.get("lines", []):
            text = "".join(s["text"] for s in line["spans"]).strip()
            if not text:
                continue
            rect = fitz.Rect(line["bbox"])
            for kind, pattern in PATTERNS.items():
                if re.search(pattern, text, re.I):
                    flags.append([kind, text, position(rect)])
            for sp in line["spans"]:
                if not sp["text"].strip():
                    continue
                fonts.add(sp["font"].split("+")[-1])
                col = sp["color"]
                rgb = [(col >> k) & 255 for k in (0, 8, 16)]
                if max(rgb) - min(rgb) > 40:
                    flags.append(["彩色文本", sp["text"], position(sp["bbox"])])
            spans.append((rect, text))
    spans.sort(key=lambda item: item[0].x0)
    for i, (a, x) in enumerate(spans):
        for b, y in spans[i + 1 :]:
            if b.x0 >= a.x1:
                break
            c = a & b
            if c.get_area() > 0.32 * max(1, min(a.get_area(), b.get_area())):
                overlaps.append([x, y, position(c)])
    return dict(
        page=page.number + 1,
        sheet=fmt,
        size_mm=size,
        rotation=page.rotation,
        fonts=sorted(fonts),
        lines=len(spans),
        check=flags,
        possible_overlap=overlaps,
        manual_only=not bool(spans),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--width",
        type=int,
        default=1800,
        help="Preview width in pixels. 0 disables previews.",
    )
    a = p.parse_args()
    if not 0 <= a.width <= 6000:
        p.error("Use 0..6000 for width.")
    a.out.mkdir(parents=True, exist_ok=True)
    if (a.out / "audit.json").exists() or any(a.out.glob("page-*.png")):
        p.error("This directory contains a prior report. Use a new output directory.")
    result = []
    with fitz.open(a.pdf) as doc:
        if doc.needs_pass:
            p.error("Encrypted PDF. Use an authorized unlocked copy.")
        for pg in doc:
            item = audit(pg)
            result.append(item)
            print(
                pg.number + 1,
                item["sheet"],
                item["lines"],
                "lines",
                len(item["check"]),
                "checks",
                len(item["possible_overlap"]),
                "overlaps",
            )
            if a.width:
                scale = a.width / pg.rect.width
                pg.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False).save(
                    a.out / f"page-{pg.number+1:02}.png"
                )
    data = dict(
        source=a.pdf.name,
        units="文字包围框为未旋转 PDF 左上角起算的毫米坐标。重叠是候选，未检测几何线、箭头和转曲符号。",
        pages=result,
    )
    (a.out / "audit.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
