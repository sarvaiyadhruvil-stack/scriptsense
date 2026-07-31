import os
import textwrap
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from app.core.config import settings


def _format_date(val) -> str:
    if isinstance(val, datetime):
        return val.strftime('%Y-%m-%d %H:%M:%S UTC')
    elif isinstance(val, str) and val:
        return val
    return datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')


def generate_pdf_report(submission: dict) -> str:
    """
    Generates a high-quality PDF analysis report using ReportLab Platypus.
    Handles multi-page layout, XAI SHAP metrics, localized AI flags, and paragraph breakdowns.
    """
    submission_id = str(submission.get("id", submission.get("submission_id", "Unknown")))
    report_filename = f"report_{submission_id}.pdf"
    os.makedirs(settings.REPORT_DIR, exist_ok=True)
    report_path = os.path.join(settings.REPORT_DIR, report_filename)

    file_name = submission.get("file_name", "Uploaded Document")
    date_str = _format_date(submission.get("created_at"))
    
    ai_prob = float(submission.get("ai_probability", 50.0))
    human_prob = float(submission.get("human_probability", 100.0 - ai_prob))
    confidence = str(submission.get("confidence_level", "Medium"))
    reliability = int(submission.get("reliability_score", 50))
    mixed_label = str(submission.get("mixed_label", "Mixed"))
    
    tier = submission.get("tier", 1)
    doc_score = submission.get("document_score")
    peak_score = submission.get("peak_score")
    localized_flag = bool(submission.get("localized_flag", False))
    xai = submission.get("xai", {}) or {}
    
    explanations = submission.get("explanations", []) or []
    prompt_leaks = submission.get("prompt_leakage_flags", []) or []
    heatmap_data = submission.get("heatmap_data", []) or []
    citation_risk = submission.get("citation_risk", {}) or {}

    doc = SimpleDocTemplate(
        report_path,
        pagesize=letter,
        leftMargin=36, rightMargin=36,
        topMargin=36, bottomMargin=36
    )

    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#0f172a")
    )
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#64748b")
    )
    section_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=12,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#334155")
    )
    alert_style = ParagraphStyle(
        'AlertText',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#b91c1c")
    )
    badge_style = ParagraphStyle(
        'BadgeText',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        alignment=TA_CENTER,
        textColor=colors.white
    )
    badge_sub_style = ParagraphStyle(
        'BadgeSubText',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        alignment=TA_CENTER,
        textColor=colors.white
    )

    story = []

    # Title & Header
    story.append(Paragraph("ScriptSense — AI Writing Intelligence Report", title_style))
    story.append(Paragraph("Calibrated Multi-Signal & XAI Authenticity Analysis", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#cbd5e1"), spaceAfter=12))

    # Metadata Table
    tier_label = f"Tier {tier} Ensemble" if tier else "Tier 1 Ensemble"
    meta_data = [
        [
            Paragraph("<b>Submission ID:</b>", body_style), Paragraph(submission_id, body_style),
            Paragraph("<b>Analyzed File:</b>", body_style), Paragraph(file_name, body_style)
        ],
        [
            Paragraph("<b>Analysis Date:</b>", body_style), Paragraph(date_str, body_style),
            Paragraph("<b>Engine Pipeline:</b>", body_style), Paragraph(tier_label, body_style)
        ]
    ]
    meta_table = Table(meta_data, colWidths=[90, 180, 90, 180])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafc")),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#f1f5f9")),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 14))

    # Score Gauge & Core Metrics
    story.append(Paragraph("AUTHENTICITY & RISK METRICS", section_style))
    
    risk_color = colors.HexColor("#22c55e")
    risk_text = "LOW RISK"
    if ai_prob >= 70.0:
        risk_color = colors.HexColor("#ef4444")
        risk_text = "HIGH RISK"
    elif ai_prob >= 40.0:
        risk_color = colors.HexColor("#f97316")
        risk_text = "MEDIUM RISK"

    badge_content = [
        [Paragraph(f"{ai_prob:.1f}%", badge_style)],
        [Paragraph(f"AI PROBABILITY ({risk_text})", badge_sub_style)]
    ]
    badge_table = Table(badge_content, colWidths=[150], rowHeights=[32, 18])
    badge_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), risk_color),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))

    doc_avg_str = f"{(doc_score*100):.1f}%" if doc_score is not None else f"{ai_prob:.1f}%"
    peak_str = f"{(peak_score*100):.1f}%" if peak_score is not None else "N/A"
    localized_str = "YES (Spike Detected)" if localized_flag else "No"

    metrics_data = [
        [Paragraph("<b>Human Authenticity:</b>", body_style), Paragraph(f"{human_prob:.1f}%", body_style)],
        [Paragraph("<b>Classification:</b>", body_style), Paragraph(f"<b>{mixed_label}</b>", body_style)],
        [Paragraph("<b>Confidence Level:</b>", body_style), Paragraph(confidence, body_style)],
        [Paragraph("<b>Pattern Reliability:</b>", body_style), Paragraph(f"{reliability}/100", body_style)],
        [Paragraph("<b>Doc Average / Peak:</b>", body_style), Paragraph(f"{doc_avg_str} / {peak_str}", body_style)],
        [Paragraph("<b>Localized AI Flag:</b>", body_style), Paragraph(localized_str, body_style)],
    ]
    metrics_table = Table(metrics_data, colWidths=[140, 230])
    metrics_table.setStyle(TableStyle([
        ('PADDING', (0,0), (-1,-1), 4),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))

    score_grid = Table([
        [badge_table, metrics_table]
    ], colWidths=[160, 380])
    score_grid.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#ffffff")),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(score_grid)
    story.append(Spacer(1, 14))

    # Warnings (Prompt Leakage or Localized Flag)
    if prompt_leaks or localized_flag:
        if prompt_leaks:
            story.append(Paragraph(f"<b>PROMPT LEAKAGE DETECTED:</b> Remnants found: {', '.join(prompt_leaks)}", alert_style))
        if localized_flag:
            story.append(Paragraph(f"<b>LOCALIZED AI WARNING:</b> Overall document score is moderate ({doc_avg_str}), but paragraph peak reached {peak_str}. Suggests mixed human-AI authorship.", alert_style))
        story.append(Spacer(1, 10))

    # XAI SHAP Feature Importance Table
    top_features = xai.get("top_features", []) if isinstance(xai, dict) else []
    if top_features:
        story.append(Paragraph("EXPLAINABLE AI (SHAP) FEATURE CONTRIBUTIONS", section_style))
        shap_rows = [
            [
                Paragraph("<b>Feature Signal</b>", body_style),
                Paragraph("<b>Impact Direction</b>", body_style),
                Paragraph("<b>Contribution %</b>", body_style)
            ]
        ]
        for feat in top_features[:6]:
            val = feat.get("shap_value", 0.0)
            direction = "Pushes to AI ↑" if val > 0 else "Pushes to Human ↓"
            dir_color = "#dc2626" if val > 0 else "#16a34a"
            dir_p = Paragraph(f"<font color='{dir_color}'><b>{direction}</b></font>", body_style)
            pct_p = Paragraph(f"{feat.get('contribution_pct', 0.0):.1f}%", body_style)
            label_p = Paragraph(str(feat.get("label", feat.get("name"))), body_style)
            shap_rows.append([label_p, dir_p, pct_p])

        shap_table = Table(shap_rows, colWidths=[240, 160, 140])
        shap_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#f1f5f9")),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
            ('PADDING', (0,0), (-1,-1), 5),
        ]))
        story.append(shap_table)
        story.append(Spacer(1, 14))

    # Linguistic Explanations
    if explanations:
        story.append(Paragraph("KEY LINGUISTIC FINDINGS", section_style))
        for exp in explanations:
            clean_exp = str(exp).replace("• ", "")
            story.append(Paragraph(f"• {clean_exp}", body_style))
            story.append(Spacer(1, 3))
        story.append(Spacer(1, 10))

    # Paragraph Breakdown Table
    if heatmap_data:
        story.append(Paragraph("PARAGRAPH RISK BREAKDOWN", section_style))
        para_rows = [
            [
                Paragraph("<b>#</b>", body_style),
                Paragraph("<b>AI Prob</b>", body_style),
                Paragraph("<b>Risk</b>", body_style),
                Paragraph("<b>Words</b>", body_style),
                Paragraph("<b>Paragraph Preview</b>", body_style)
            ]
        ]
        for p in heatmap_data[:12]:
            idx = str(p.get("paragraph_index", 0) + 1)
            prob = f"{p.get('ai_probability', 0):.1f}%"
            risk = str(p.get("risk_level", "low")).upper()
            w_count = str(p.get("word_count", 0))
            preview = str(p.get("text", ""))[:80] + "..." if len(str(p.get("text", ""))) > 80 else str(p.get("text", ""))
            
            para_rows.append([
                Paragraph(idx, body_style),
                Paragraph(prob, body_style),
                Paragraph(risk, body_style),
                Paragraph(w_count, body_style),
                Paragraph(preview, body_style)
            ])
            
        para_table = Table(para_rows, colWidths=[25, 55, 55, 45, 360])
        para_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#f1f5f9")),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
            ('PADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(para_table)
        story.append(Spacer(1, 14))

    # Footer Disclaimer
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceBefore=10, spaceAfter=8))
    disclaimer_text = (
        "<b>Disclaimer:</b> ScriptSense provides calibrated probabilistic predictions based on transformer models, "
        "perplexity distributions, and linguistic style metrics. Results indicate probability patterns and do NOT "
        "constitute absolute proof of authorship. Academic review and human evaluation are recommended."
    )
    story.append(Paragraph(disclaimer_text, subtitle_style))

    doc.build(story)
    return report_path


def generate_docx_report(submission: dict) -> str:
    """
    Generates a comprehensive Word (.docx) report with python-docx.
    Includes XAI metrics, localized flags, and paragraph analysis.
    """
    submission_id = str(submission.get("id", submission.get("submission_id", "Unknown")))
    report_filename = f"report_{submission_id}.docx"
    os.makedirs(settings.REPORT_DIR, exist_ok=True)
    report_path = os.path.join(settings.REPORT_DIR, report_filename)

    file_name = submission.get("file_name", "Uploaded Document")
    date_str = _format_date(submission.get("created_at"))
    
    ai_prob = float(submission.get("ai_probability", 50.0))
    human_prob = float(submission.get("human_probability", 100.0 - ai_prob))
    confidence = str(submission.get("confidence_level", "Medium"))
    reliability = int(submission.get("reliability_score", 50))
    mixed_label = str(submission.get("mixed_label", "Mixed"))
    
    tier = submission.get("tier", 1)
    doc_score = submission.get("document_score")
    peak_score = submission.get("peak_score")
    localized_flag = bool(submission.get("localized_flag", False))
    xai = submission.get("xai", {}) or {}
    
    explanations = submission.get("explanations", []) or []
    prompt_leaks = submission.get("prompt_leakage_flags", []) or []
    heatmap_data = submission.get("heatmap_data", []) or []

    doc = Document()
    
    PRIMARY = RGBColor(15, 23, 42)
    SECONDARY = RGBColor(100, 116, 139)
    ALERT_RED = RGBColor(185, 28, 28)

    # Header
    title = doc.add_heading(level=0)
    r = title.add_run("ScriptSense — AI Writing Intelligence Report")
    r.font.name = "Arial"
    r.font.color.rgb = PRIMARY
    
    sub = doc.add_paragraph()
    sr = sub.add_run("Calibrated Multi-Signal & XAI Authenticity Analysis")
    sr.italic = True
    sr.font.size = Pt(10)
    sr.font.color.rgb = SECONDARY

    # Metadata
    doc.add_heading("Analysis Metadata", level=1)
    p_meta = doc.add_paragraph()
    p_meta.add_run(f"Submission ID: {submission_id}\n")
    p_meta.add_run(f"File Name: {file_name}\n")
    p_meta.add_run(f"Analysis Date: {date_str}\n")
    p_meta.add_run(f"Pipeline Architecture: Tier {tier} Meta-Classifier")

    # Metrics
    doc.add_heading("Authenticity & Risk Metrics", level=1)
    risk_level = "HIGH RISK" if ai_prob >= 70 else ("MEDIUM RISK" if ai_prob >= 40 else "LOW RISK")
    
    p_score = doc.add_paragraph()
    r_score = p_score.add_run(f"AI Probability Score: {ai_prob:.1f}% ({risk_level})\n")
    r_score.bold = True
    p_score.add_run(f"Human Authenticity Score: {human_prob:.1f}%\n")
    p_score.add_run(f"Classification: {mixed_label}\n")
    p_score.add_run(f"Confidence Level: {confidence}\n")
    p_score.add_run(f"Pattern Reliability: {reliability}/100\n")
    if doc_score is not None:
        p_score.add_run(f"Document Average: {(doc_score*100):.1f}%\n")
    if peak_score is not None:
        p_score.add_run(f"Peak Suspicious Score: {(peak_score*100):.1f}%\n")
    p_score.add_run(f"Localized AI Detected: {'Yes' if localized_flag else 'No'}")

    # Alerts
    if prompt_leaks or localized_flag:
        doc.add_heading("System Warnings", level=2)
        if prompt_leaks:
            p_al = doc.add_paragraph()
            r_al = p_al.add_run(f"Prompt Leakage Remnants: {', '.join(prompt_leaks)}")
            r_al.bold = True
            r_al.font.color.rgb = ALERT_RED
        if localized_flag:
            p_al = doc.add_paragraph()
            r_al = p_al.add_run("Localized AI Warning: Specific paragraph spiked significantly above document average.")
            r_al.bold = True
            r_al.font.color.rgb = ALERT_RED

    # XAI SHAP Features
    top_features = xai.get("top_features", []) if isinstance(xai, dict) else []
    if top_features:
        doc.add_heading("Explainable AI (SHAP) Contributions", level=1)
        table = doc.add_table(rows=1, cols=3)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        hdr = table.rows[0].cells
        hdr[0].text = "Feature Signal"
        hdr[1].text = "Direction"
        hdr[2].text = "Contribution %"
        
        for feat in top_features[:6]:
            row = table.add_row().cells
            row[0].text = str(feat.get("label", feat.get("name")))
            val = feat.get("shap_value", 0.0)
            row[1].text = "Pushes to AI ↑" if val > 0 else "Pushes to Human ↓"
            row[2].text = f"{feat.get('contribution_pct', 0.0):.1f}%"

    # Explanations
    if explanations:
        doc.add_heading("Key Linguistic Findings", level=1)
        for exp in explanations:
            doc.add_paragraph(f"• {str(exp).replace('• ', '')}")

    # Paragraph breakdown
    if heatmap_data:
        doc.add_heading("Paragraph Risk Breakdown", level=1)
        p_table = doc.add_table(rows=1, cols=4)
        p_hdr = p_table.rows[0].cells
        p_hdr[0].text = "#"
        p_hdr[1].text = "AI Prob"
        p_hdr[2].text = "Risk Level"
        p_hdr[3].text = "Preview"
        
        for p in heatmap_data[:10]:
            row = p_table.add_row().cells
            row[0].text = str(p.get("paragraph_index", 0) + 1)
            row[1].text = f"{p.get('ai_probability', 0):.1f}%"
            row[2].text = str(p.get("risk_level", "low")).upper()
            row[3].text = str(p.get("text", ""))[:60] + "..."

    # Disclaimer
    doc.add_paragraph()
    p_disc = doc.add_paragraph()
    r_disc = p_disc.add_run(
        "Disclaimer: ScriptSense provides probability-based writing pattern analysis. "
        "Results indicate statistical likelihoods and do not constitute absolute proof of AI authorship."
    )
    r_disc.italic = True
    r_disc.font.size = Pt(8.5)
    r_disc.font.color.rgb = SECONDARY

    doc.save(report_path)
    return report_path

