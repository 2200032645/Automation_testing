# src/reporter.py
import os
import datetime
import matplotlib.pyplot as plt
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
)
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT
import subprocess
import sys
import platform


class PDFReporter:
    def __init__(self, output_dir="reports", filename="test_report.pdf"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        self.filename = filename
        self.results = []

    def add_result(self, url, status, message, screenshot_path=None, browser="Chrome"):
        self.results.append({
            "url": url,
            "status": status,
            "message": message,
            "screenshot": screenshot_path,
            "browser": browser,
            "os": f"{platform.system()} {platform.release()}",
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

    def has_results(self):
        return len(self.results) > 0

    def _make_summary_chart(self, outpath):
        passed = sum(1 for r in self.results if r["status"] == "Passed")
        failed = sum(1 for r in self.results if r["status"] != "Passed")
        labels = ['Passed', 'Failed']
        sizes = [passed, failed]
        plt.figure(figsize=(4, 3))
        plt.pie(sizes, labels=labels, autopct="%1.0f%%", colors=["green", "red"])
        plt.title("Pass / Fail Summary")
        plt.savefig(outpath, bbox_inches='tight')
        plt.close()

    def generate_pdf(self):
        pdf_path = os.path.join(self.output_dir, self.filename)
        doc = SimpleDocTemplate(pdf_path, pagesize=letter)
        styles = getSampleStyleSheet()

        # Custom paragraph styles
        normal = styles['Normal']
        normal.spaceAfter = 8
        section_title = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading2'],
            spaceBefore=16,
            spaceAfter=12
        )
        wrap_style = ParagraphStyle(
            "wrap_style",
            parent=styles["Normal"],
            alignment=TA_LEFT,
            fontSize=8,
            leading=10,
            wordWrap='CJK',  # enables text wrapping for long stacktraces
        )

        elements = []

        # --- Title ---
        elements.append(Paragraph("🌐 Web Automation Test Report", styles['Title']))
        elements.append(Spacer(1, 6))
        elements.append(Paragraph(
            f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            normal
        ))
        elements.append(Spacer(1, 20))

        # --- Summary Stats ---
        total = len(self.results)
        passed = sum(1 for r in self.results if r["status"] == "Passed")
        failed = total - passed
        elements.append(Paragraph(f"<b>Total Tests:</b> {total}", normal))
        elements.append(Paragraph(f"<b>✅ Passed:</b> {passed}", normal))
        elements.append(Paragraph(f"<b>❌ Failed:</b> {failed}", normal))
        elements.append(Spacer(1, 20))

        # --- Summary Chart ---
        chart_path = os.path.join(self.output_dir, "summary_chart.png")
        self._make_summary_chart(chart_path)
        elements.append(Image(chart_path, width=4*inch, height=3*inch))
        elements.append(Spacer(1, 20))

        # --- Results Table ---
        elements.append(Paragraph("📋 Test Results Overview", section_title))

        # Table header
        data = [["URL", "Status", "Browser/OS", "Timestamp", "Message", "Screenshot"]]

        for r in self.results:
            screenshot = r["screenshot"]
            if screenshot and os.path.exists(screenshot):
                img = Image(screenshot, width=1.2*inch, height=0.9*inch)
            else:
                img = ""

            status_colored = (
                f"<font color='green'>{r['status']}</font>"
                if r["status"] == "Passed"
                else f"<font color='red'>{r['status']}</font>"
            )

            # Wrap text fields
            data.append([
                Paragraph(r["url"], wrap_style),
                Paragraph(status_colored, wrap_style),
                Paragraph(f"{r['browser']} / {r['os']}", wrap_style),
                Paragraph(r["timestamp"], wrap_style),
                Paragraph(r["message"], wrap_style),
                img,
            ])

        # Adjust column widths: make Message wider
        table = Table(
            data,
            colWidths=[1.6*inch, 0.8*inch, 1.5*inch, 1.2*inch, 3.5*inch, 1.2*inch],
            repeatRows=1
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#222222")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.gray),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 20))

        # --- Detailed Failures ---
        failed_cases = [r for r in self.results if r["status"] != "Passed"]
        if failed_cases:
            elements.append(PageBreak())
            elements.append(Paragraph("❌ Detailed Failure Analysis", section_title))

            for r in failed_cases:
                elements.append(Spacer(1, 12))
                elements.append(Paragraph(f"<b>URL:</b> {r['url']}", normal))
                elements.append(Paragraph(f"<b>Status:</b> <font color='red'>{r['status']}</font>", normal))
                elements.append(Paragraph(f"<b>Browser/OS:</b> {r['browser']} / {r['os']}", normal))
                elements.append(Paragraph(f"<b>Timestamp:</b> {r['timestamp']}", normal))
                elements.append(Paragraph(f"<b>Error Message:</b><br/>{r['message']}", wrap_style))
                if r["screenshot"] and os.path.exists(r["screenshot"]):
                    elements.append(Spacer(1, 8))
                    elements.append(Image(r["screenshot"], width=4*inch, height=3*inch))
                elements.append(Spacer(1, 25))

        # --- Build PDF ---
        doc.build(elements)

        # Auto-open the PDF
        self._open_file(pdf_path)
        print(f"✅ PDF report generated: {pdf_path}")

    def _open_file(self, filepath):
        """Try to open the PDF automatically depending on OS."""
        if sys.platform.startswith('darwin'):  # macOS
            subprocess.call(('open', filepath))
        elif os.name == 'nt':  # Windows
            os.startfile(filepath)
        elif os.name == 'posix':  # Linux
            subprocess.call(('xdg-open', filepath))
