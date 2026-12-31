"""PDF report built with ReportLab."""
from datetime import date
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

def build_report(owner, products):
    styles, out = getSampleStyleSheet(), BytesIO()
    cell = lambda v: Paragraph(escape(str(v if v not in (None, "") else "-")), styles["BodyText"])
    def table(data, widths):
        t = Table([[cell(v) for v in row] for row in data], colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .5, colors.lightgrey),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E0F2FE")),
                               ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t
    story = [Paragraph("WarrantyWise warranty report", styles["Title"]),
             Paragraph(escape(f"Prepared for {owner} on {date.today():%d %b %Y}"), styles["Normal"])]
    for p in products:
        story += [Paragraph(escape(p["name"]), styles["Heading2"]), table([
            ["Detail", "Value"], ["Category", p["category"]],
            ["Brand / model", f"{p['brand']} {p['model']}".strip()], ["Serial number", p["serial"]],
            ["Seller", p["seller"]], ["Price (INR)", p["price"]], ["Purchase date", p["purchase_date"]],
            ["Warranty period", f"{p['duration']} {p['unit']}"], ["Expiry date", p["expiry_date"]],
            ["Status", f"{p['status']} ({p['days_left']} days)"], ["Notes", p["notes"]]], [130, 320]),
            Spacer(1, 8)]
        if p["services"]:
            story.append(table([["Date", "Centre", "Repair", "Cost", "Status", "Notes"]] + [
                [s[k] for k in ("service_date", "centre", "description", "cost", "status", "notes")]
                for s in p["services"]], [70, 75, 115, 50, 65, 75]))
        else:
            story.append(Paragraph("No service history.", styles["Normal"]))
    if not products:
        story.append(Paragraph("No products registered yet.", styles["Normal"]))
    SimpleDocTemplate(out).build(story)
    return out.getvalue()
