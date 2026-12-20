import io
import json
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.analysis import Analysis


def build_json_export(record: Analysis) -> bytes:
    payload: dict[str, Any] = {
        "id": record.id,
        "repo_url": record.repo_url,
        "repo_full_name": record.repo_full_name,
        "default_branch": record.default_branch,
        "status": record.status,
        "overall_score": record.overall_score,
        "created_at": record.created_at.isoformat() if record.created_at else None,
        "completed_at": record.completed_at.isoformat() if record.completed_at else None,
        "metadata": record.metadata_json,
        "static_analysis": record.static_analysis_json,
        "architecture_report": record.architecture_report_json,
        "code_review_report": record.code_review_report_json,
        "documentation_report": record.documentation_report_json,
        "consolidated_report": record.consolidated_report_json,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def _safe(text: Any) -> str:
    if text is None:
        return ""
    return escape(str(text)).replace("\n", "<br/>")


def build_pdf_export(record: Analysis) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title=f"RepoMind AI Report - {record.repo_full_name}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "RepoMindTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "RepoMindSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    h1_style = ParagraphStyle(
        "RepoMindH1",
        parent=styles["Heading1"],
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=14,
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "RepoMindH2",
        parent=styles["Heading2"],
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#334155"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "RepoMindBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=5,
    )
    code_style = ParagraphStyle(
        "RepoMindCode",
        parent=styles["Code"],
        fontSize=7.5,
        leading=10,
        backColor=colors.HexColor("#f8fafc"),
        borderColor=colors.HexColor("#cbd5e1"),
        borderWidth=0.5,
        borderPadding=6,
    )

    story: list[Any] = []

    meta = record.metadata_json or {}
    consolidated = record.consolidated_report_json or {}
    arch = record.architecture_report_json or {}
    review = record.code_review_report_json or {}
    docs = record.documentation_report_json or {}
    static = record.static_analysis_json or {}

    # Header
    story.append(Paragraph(f"RepoMind AI Analysis: {_safe(record.repo_full_name)}", title_style))
    completed_str = record.completed_at.strftime("%Y-%m-%d %H:%M UTC") if record.completed_at else "In Progress"
    story.append(
        Paragraph(
            f"URL: {_safe(record.repo_url)} &nbsp;|&nbsp; Branch: {_safe(record.default_branch or 'main')} &nbsp;|&nbsp; Generated: {_safe(completed_str)}",
            subtitle_style,
        )
    )

    # Score Summary Table
    cat_scores = consolidated.get("category_scores") or {}
    score_rows = [
        ["Overall Score", "Grade", "Architecture", "Code Quality", "Security", "Documentation"],
        [
            f"{consolidated.get('overall_score', record.overall_score or '-')}/100",
            str(consolidated.get("grade", "-")),
            f"{cat_scores.get('architecture', '-')}/100",
            f"{cat_scores.get('code_quality', '-')}/100",
            f"{cat_scores.get('security', '-')}/100",
            f"{cat_scores.get('documentation', '-')}/100",
        ],
    ]
    score_table = Table(score_rows, colWidths=[1.18 * inch] * 6)
    score_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#f1f5f9")),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(score_table)
    story.append(Spacer(1, 10))

    # Executive Summary
    story.append(Paragraph("1. Consolidated Executive Summary", h1_style))
    story.append(Paragraph(_safe(consolidated.get("executive_summary", "No summary available.")), body_style))

    langs = meta.get("languages") or []
    lang_str = ", ".join(f"{l['name']} ({l['percentage']}%)" for l in langs[:6]) or "N/A"
    story.append(
        Paragraph(
            f"<b>Metadata:</b> Stars: {meta.get('stars', 0)} | Forks: {meta.get('forks', 0)} | "
            f"Open Issues: {meta.get('open_issues', 0)} | License: {_safe(meta.get('license') or 'None')}<br/>"
            f"<b>Languages:</b> {_safe(lang_str)}",
            body_style,
        )
    )

    if consolidated.get("top_risks"):
        story.append(Paragraph("Top Risks", h2_style))
        for risk in consolidated["top_risks"]:
            story.append(Paragraph(f"&bull; {_safe(risk)}", body_style))

    if consolidated.get("action_plan"):
        story.append(Paragraph("Prioritized Action Plan", h2_style))
        for item in consolidated["action_plan"]:
            story.append(
                Paragraph(
                    f"&bull; <b>[{_safe(item.get('priority'))} - {_safe(item.get('category'))}]</b> {_safe(item.get('task'))} (Impact: {_safe(item.get('impact'))})",
                    body_style,
                )
            )

    # Architecture Section
    story.append(Paragraph("2. Architecture Analysis (Repository Explorer Agent)", h1_style))
    story.append(
        Paragraph(
            f"<b>Style:</b> {_safe(arch.get('architecture_style', 'N/A'))}<br/>"
            f"<b>Tech Stack:</b> {_safe(', '.join(arch.get('tech_stack') or []) or 'N/A')}<br/>"
            f"<b>Entry Points:</b> {_safe(', '.join(arch.get('entry_points') or []) or 'N/A')}",
            body_style,
        )
    )
    story.append(Paragraph(_safe(arch.get("summary", "")), body_style))
    if arch.get("data_flow"):
        story.append(Paragraph("Data & Execution Flow", h2_style))
        story.append(Paragraph(_safe(arch["data_flow"]), body_style))

    if arch.get("modules"):
        story.append(Paragraph("Key Modules", h2_style))
        for mod in arch["modules"][:12]:
            story.append(
                Paragraph(
                    f"&bull; <b>{_safe(mod.get('path'))}</b>: {_safe(mod.get('responsibility'))}",
                    body_style,
                )
            )

    # Code Quality & Security Section
    story.append(Paragraph("3. Code Quality & Security Review (Code Review Agent + Static Analysis)", h1_style))
    story.append(Paragraph(_safe(review.get("summary", "")), body_style))

    if static.get("applicable"):
        pylint = static.get("pylint") or {}
        bandit = static.get("bandit") or {}
        story.append(
            Paragraph(
                f"<b>Python Static Analysis:</b> Pylint Score: {pylint.get('score', 'N/A')}/10 "
                f"({pylint.get('issue_count', 0)} issues) &nbsp;|&nbsp; Bandit Alerts: "
                f"High={bandit.get('high', 0)}, Medium={bandit.get('medium', 0)}, Low={bandit.get('low', 0)}",
                body_style,
            )
        )
    elif static.get("message"):
        story.append(Paragraph(f"<i>{_safe(static['message'])}</i>", body_style))

    if review.get("security_issues"):
        story.append(Paragraph("Security Findings", h2_style))
        for issue in review["security_issues"][:8]:
            loc = f"{issue.get('file')}:{issue.get('line')}" if issue.get("line") else issue.get("file")
            story.append(
                Paragraph(
                    f"&bull; <b>[{_safe(str(issue.get('severity', '')).upper())}] {_safe(issue.get('title'))}</b> "
                    f"({_safe(loc)}) — {_safe(issue.get('description'))} "
                    f"<i>Fix:</i> {_safe(issue.get('recommendation'))}",
                    body_style,
                )
            )

    if review.get("quality_issues"):
        story.append(Paragraph("Code Quality Findings", h2_style))
        for issue in review["quality_issues"][:8]:
            loc = f"{issue.get('file')}:{issue.get('line')}" if issue.get("line") else issue.get("file")
            story.append(
                Paragraph(
                    f"&bull; <b>[{_safe(str(issue.get('severity', '')).upper())}] {_safe(issue.get('title'))}</b> "
                    f"({_safe(loc)}) — {_safe(issue.get('description'))} "
                    f"<i>Fix:</i> {_safe(issue.get('recommendation'))}",
                    body_style,
                )
            )

    # Documentation Section
    story.append(Paragraph("4. Documentation Audit & Improved README (Documentation Agent)", h1_style))
    story.append(Paragraph(_safe(docs.get("summary", "")), body_style))
    if docs.get("gaps"):
        story.append(Paragraph("Identified README Gaps", h2_style))
        for gap in docs["gaps"][:8]:
            story.append(Paragraph(f"&bull; {_safe(gap)}", body_style))

    improved_readme = docs.get("improved_readme_markdown") or ""
    if improved_readme:
        story.append(Paragraph("Generated Improved README.md (Preview)", h2_style))
        # Wrap long lines so ReportLab Preformatted stays within page margins
        wrapped_lines: list[str] = []
        for raw_line in improved_readme[:6000].splitlines():
            while len(raw_line) > 95:
                wrapped_lines.append(raw_line[:95])
                raw_line = raw_line[95:]
            wrapped_lines.append(raw_line)
        if len(improved_readme) > 6000:
            wrapped_lines.append("\n... [Full Markdown available in JSON export or web UI]")
        story.append(Preformatted("\n".join(wrapped_lines), code_style))

    doc.build(story)
    return buffer.getvalue()
