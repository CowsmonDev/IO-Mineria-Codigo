"""Render the Spanish research manuscript with optional ReportLab dependencies.

Run with uv run --with reportlab python -m src.runs.kmeans_report.
The manuscript is a dated document, not a template that invents new findings.
"""

import argparse
import re
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    Flowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def inline_text(text: str) -> str:
    """Escape document text before applying the supported inline emphasis."""
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"`(.+?)`", r'<font name="ReportMono">\1</font>', text)


def draw_page(canvas: Canvas, document: SimpleDocTemplate) -> None:
    """Draw unobtrusive running metadata and page numbers."""
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#d5dee5"))
    canvas.line(20 * mm, 17 * mm, A4[0] - 20 * mm, 17 * mm)
    canvas.setFont("ReportSans", 8)
    canvas.setFillColor(colors.HexColor("#536475"))
    canvas.drawString(
        20 * mm, 12 * mm, "K-Means | 2026-10-19 | Academic analysis date: 2026-10-01"
    )
    canvas.drawRightString(A4[0] - 20 * mm, 12 * mm, str(document.page))
    canvas.restoreState()


def render_report(source: str | Path, destination: str | Path) -> None:
    """Render explicit manuscript pages, figures and simple Markdown tables."""
    source, destination = Path(source).resolve(), Path(destination).resolve()
    font_directory = Path("/usr/share/fonts/truetype/dejavu")
    for name, filename in (
        ("ReportSans", "DejaVuSans.ttf"),
        ("ReportBold", "DejaVuSans-Bold.ttf"),
        ("ReportMono", "DejaVuSansMono.ttf"),
    ):
        pdfmetrics.registerFont(TTFont(name, str(font_directory / filename)))
    pdfmetrics.registerFontFamily("ReportSans", normal="ReportSans", bold="ReportBold")
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "ReportBody",
            fontName="ReportSans",
            fontSize=11,
            leading=16.2,
            spaceAfter=9,
            textColor=colors.HexColor("#26333f"),
        )
    )
    styles.add(
        ParagraphStyle(
            "ReportTitle",
            parent=styles["ReportBody"],
            fontName="ReportBold",
            fontSize=22,
            leading=28,
            spaceAfter=18,
        )
    )
    styles.add(
        ParagraphStyle(
            "ReportHeading",
            parent=styles["ReportBody"],
            fontName="ReportBold",
            fontSize=15,
            leading=21,
            spaceAfter=13,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "ReportSubheading",
            parent=styles["ReportBody"],
            fontName="ReportBold",
            fontSize=11,
            leading=16,
            spaceBefore=5,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "ReportCell",
            parent=styles["ReportBody"],
            fontSize=8.5,
            leading=12,
            spaceAfter=0,
        )
    )
    styles.add(
        ParagraphStyle(
            "ReportCaption",
            parent=styles["ReportBody"],
            fontSize=8.4,
            leading=12,
            textColor=colors.HexColor("#536475"),
        )
    )
    styles.add(
        ParagraphStyle(
            "ReportNote",
            parent=styles["ReportBody"],
            alignment=TA_CENTER,
            fontSize=11,
            leading=17,
        )
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(destination),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=19 * mm,
        bottomMargin=23 * mm,
        title="K-Means: comparación con el agrupamiento jerárquico",
        author="Agustín Tomas Crespo",
    )
    story: list[Flowable] = []
    pages = source.read_text(encoding="utf-8").split("\n---page---\n")
    for page_index, page in enumerate(pages):
        if page_index:
            story.append(PageBreak())
        blocks = re.split(r"\n\s*\n", page.strip())
        for block in blocks:
            if block.startswith("!["):
                match = re.fullmatch(r"!\[(.*?)\]\((.*?)\)", block.strip())
                if match is None:
                    raise ValueError("Expected a standalone Markdown image.")
                path = source.parent / match[2]
                figure = Image(str(path))
                scale = min(
                    document.width / figure.imageWidth, 110 * mm / figure.imageHeight
                )
                figure.drawWidth = figure.imageWidth * scale
                figure.drawHeight = figure.imageHeight * scale
                story.extend(
                    [
                        figure,
                        Spacer(1, 6),
                        Paragraph(inline_text(match[1]), styles["ReportCaption"]),
                    ]
                )
            elif block.startswith("|"):
                rows = [
                    [cell.strip() for cell in line.strip().strip("|").split("|")]
                    for line in block.splitlines()
                    if not re.fullmatch(r"[|:\-\s]+", line)
                ]
                cells = [
                    [Paragraph(inline_text(cell), styles["ReportCell"]) for cell in row]
                    for row in rows
                ]
                table = Table(
                    cells,
                    colWidths=[document.width / len(rows[0])] * len(rows[0]),
                    repeatRows=1,
                    hAlign="LEFT",
                )
                table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dce8ef")),
                            (
                                "ROWBACKGROUNDS",
                                (0, 1),
                                (-1, -1),
                                [colors.white, colors.HexColor("#f4f7fa")],
                            ),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("TOPPADDING", (0, 0), (-1, -1), 6),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                            (
                                "LINEBELOW",
                                (0, 0),
                                (-1, 0),
                                0.5,
                                colors.HexColor("#a5b7c5"),
                            ),
                        ]
                    )
                )
                story.extend([table, Spacer(1, 11)])
            elif block.startswith("### "):
                story.append(
                    Paragraph(inline_text(block[4:]), styles["ReportSubheading"])
                )
            elif block.startswith("## "):
                story.append(Paragraph(inline_text(block[3:]), styles["ReportHeading"]))
            elif block.startswith("# "):
                story.append(Paragraph(inline_text(block[2:]), styles["ReportTitle"]))
            else:
                story.append(
                    Paragraph(
                        inline_text(block.replace("\n", " ")), styles["ReportBody"]
                    )
                )
    document.build(story, onFirstPage=draw_page, onLaterPages=draw_page)


def main() -> None:
    """Render the versioned manuscript into the requested PDF artifact."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("docs/resultados/kmeans-validation/report.es.md"),
    )
    parser.add_argument(
        "--output", type=Path, default=Path("output/pdf/kmeans-validation-es.pdf")
    )
    args = parser.parse_args()
    render_report(args.source, args.output)
    print(f"PDF saved to {args.output.resolve()}")


if __name__ == "__main__":
    main()
