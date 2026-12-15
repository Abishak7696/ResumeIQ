from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def create_pdf_report(result: dict, resume_name: str) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=42)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading2"], textColor=colors.HexColor("#334e8c"), spaceBefore=12))
    story = [Paragraph("AI Resume Analysis Report", styles["Title"]),
             Paragraph(f"Resume: {resume_name}", styles["Normal"]),
             Paragraph(f"Estimated match: {result['match_score']}/100", styles["Heading2"]),
             Paragraph("This is an AI-generated estimate, not an actual ATS score or hiring prediction.", styles["Italic"]),
             Paragraph("Resume overview", styles["Section"]),
             Paragraph(result["resume_summary"], styles["BodyText"])]
    sections = [
        ("Matching skills", result["matching_skills"]),
        ("Skills not clearly shown", result["missing_skills"]),
        ("ATS keywords to consider", result["ats_keywords"]),
        ("Recommended improvements", result["improvement_suggestions"]),
        ("Interview questions", result["interview_questions"]),
    ]
    for heading, items in sections:
        story.append(Paragraph(heading, styles["Section"]))
        story.append(ListFlowable([ListItem(Paragraph(str(x), styles["BodyText"])) for x in items] or
                                  [ListItem(Paragraph("None identified.", styles["BodyText"]))], bulletType="bullet"))
    story += [Paragraph("Experience analysis", styles["Section"]), Paragraph(result["experience_analysis"], styles["BodyText"]),
              Paragraph("Education analysis", styles["Section"]), Paragraph(result["education_analysis"], styles["BodyText"])]
    doc.build(story)
    return buffer.getvalue()
