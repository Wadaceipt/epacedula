import hashlib
import io
from decimal import Decimal

from flask import current_app
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from app.extensions import db
from app.models import CedulaDocument


class DocumentService:
    """Generate a Community Tax Certificate from the issuance registry."""

    INK = colors.HexColor("#27303D")
    MUTED = colors.HexColor("#667085")
    LINE = colors.HexColor("#707783")
    PAPER = colors.HexColor("#FCFCFA")
    ACCENT = colors.HexColor("#365FA8")
    DANGER = colors.HexColor("#B4232E")

    @classmethod
    def generate_pdf(cls, record, generated_by=None, track=False):
        output = io.BytesIO()
        pdf = canvas.Canvas(output, pagesize=landscape(A4), pageCompression=1)
        pdf.setTitle(f"Community Tax Certificate - {record.reference_number}")
        pdf.setAuthor("ePACedula - Aborlan, Palawan")
        pdf.setSubject("Community Tax Certificate issuance record")
        cls._draw_certificate(pdf, record)
        pdf.showPage()
        pdf.save()

        payload = output.getvalue()
        if track:
            for previous in record.documents:
                previous.is_current = False
            version = max([document.version for document in record.documents], default=0) + 1
            db.session.add(CedulaDocument(
                cedula_record=record,
                version=version,
                checksum_sha256=hashlib.sha256(payload).hexdigest(),
                generated_by_id=getattr(generated_by, "id", None),
                is_current=True,
            ))
        return payload

    @classmethod
    def _draw_certificate(cls, pdf, record):
        page_width, page_height = landscape(A4)
        x0, y0 = 9 * mm, 10 * mm
        form_width, form_height = page_width - 18 * mm, page_height - 20 * mm
        top = y0 + form_height

        applicant = record.application.client.user
        profile = record.application.client
        application = record.application

        pdf.setFillColor(cls.PAPER)
        pdf.rect(0, 0, page_width, page_height, fill=1, stroke=0)
        cls._draw_watermark(pdf, page_width, page_height)

        pdf.setStrokeColor(cls.INK)
        pdf.setLineWidth(1.1)
        pdf.rect(x0, y0, form_width, form_height, fill=0, stroke=1)

        # Service location header.
        safety_h = 8 * mm
        pdf.setFillColor(cls.INK)
        pdf.rect(x0, top - safety_h, form_width, safety_h, fill=1, stroke=0)
        pdf.setFillColor(colors.white)
        pdf.setFont("Helvetica-Bold", 8.5)
        pdf.drawCentredString(page_width / 2, top - 5.25 * mm, "ePACedula | COMMUNITY TAX CERTIFICATE SERVICES | ABORLAN, PALAWAN")

        header_top = top - safety_h
        header_h = 17 * mm
        title_w, type_w = 118 * mm, 49 * mm
        copy_w = form_width - title_w - type_w
        cls._box(pdf, x0, header_top - header_h, title_w, header_h)
        cls._box(pdf, x0 + title_w, header_top - header_h, type_w, header_h, fill=cls.INK)
        cls._box(pdf, x0 + title_w + type_w, header_top - header_h, copy_w, header_h)

        pdf.setFillColor(cls.MUTED)
        pdf.setFont("Helvetica-Bold", 5.8)
        pdf.drawString(x0 + 3 * mm, header_top - 4 * mm, "ABORLAN, PALAWAN - ePACedula")
        pdf.setFillColor(cls.INK)
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(x0 + 3 * mm, header_top - 11.5 * mm, "COMMUNITY TAX CERTIFICATE")
        pdf.setFillColor(colors.white)
        pdf.setFont("Helvetica-Bold", 13)
        pdf.drawCentredString(x0 + title_w + type_w / 2, header_top - 10.5 * mm, "INDIVIDUAL")
        pdf.setFillColor(cls.INK)
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawCentredString(x0 + title_w + type_w + copy_w / 2, header_top - 7 * mm, "TAXPAYER'S")
        pdf.drawCentredString(x0 + title_w + type_w + copy_w / 2, header_top - 11.5 * mm, "COPY")

        cursor = header_top - header_h
        row_h = 13 * mm
        widths = [25 * mm, 92 * mm, 55 * mm, form_width - 172 * mm]
        values = [
            ("YEAR", str(record.issue_date.year)),
            ("PLACE OF ISSUE", f"{record.office.barangay or record.office.municipality}, {record.office.province}"),
            ("DATE ISSUED", record.issue_date.strftime("%m / %d / %Y")),
            ("CEDULA SERIAL NUMBER", record.reference_number),
        ]
        cls._field_row(pdf, x0, cursor - row_h, row_h, widths, values, serial_index=3)
        cursor -= row_h

        row_h = 16 * mm
        name_width = form_width / 3
        cls._field_row(pdf, x0, cursor - row_h, row_h, [name_width] * 3, [
            ("NAME - SURNAME", applicant.last_name.upper()),
            ("FIRST NAME", applicant.first_name.upper()),
            ("MIDDLE NAME", "-"),
        ])
        cursor -= row_h

        row_h = 15 * mm
        full_address = profile.full_address
        cls._field_row(pdf, x0, cursor - row_h, row_h, [form_width * .72, form_width * .28], [
            ("HOME ADDRESS", full_address.upper()),
            ("TIN / ICR NO.", "NOT PROVIDED"),
        ])
        cursor -= row_h

        row_h = 16 * mm
        cls._field_row(pdf, x0, cursor - row_h, row_h, [55 * mm, 57 * mm, 55 * mm, 43 * mm, form_width - 210 * mm], [
            ("CITIZENSHIP", profile.citizenship.upper()),
            ("DATE OF BIRTH", profile.birth_date.strftime("%m / %d / %Y")),
            ("CIVIL STATUS", profile.civil_status.upper()),
            ("SEX", profile.sex.upper()),
            ("VALID UNTIL", record.valid_until.strftime("%m / %d / %Y")),
        ])
        cursor -= row_h

        row_h = 14 * mm
        cls._field_row(pdf, x0, cursor - row_h, row_h, [form_width * .5, form_width * .5], [
            ("PROFESSION / OCCUPATION / BUSINESS", (application.occupation or "NOT SPECIFIED").upper()),
            ("ISSUING OFFICE", record.office.name.upper()),
        ])
        cursor -= row_h

        tax_h = 50 * mm
        cls._draw_tax_table(pdf, x0, cursor - tax_h, form_width, tax_h, application)
        cursor -= tax_h

        signature_h = cursor - y0 - 9 * mm
        cls._draw_signature_area(pdf, x0, y0 + 9 * mm, form_width, signature_h, applicant, record)

        pdf.setFillColor(cls.INK)
        pdf.setFont("Helvetica-Bold", 6.7)
        pdf.drawString(x0 + 2 * mm, y0 + 5.5 * mm, "SERIAL VERIFICATION:")
        pdf.setFont("Helvetica", 6.7)
        verify_url = f"{current_app.config['BASE_URL'].rstrip('/')}/verifier"
        cls._fit_text(pdf, f"Enter {record.reference_number} at {verify_url}", x0 + 34 * mm, y0 + 5.5 * mm, form_width - 38 * mm, 6.7, "Helvetica")
        pdf.setFont("Helvetica-Bold", 6)
        pdf.setFillColor(cls.DANGER)
        pdf.drawCentredString(page_width / 2, y0 + 2.4 * mm, "Issued records are subject to verification by the collecting office. Signature and thumbprint are completed at the issuing office.")

    @classmethod
    def _draw_watermark(cls, pdf, page_width, page_height):
        pdf.saveState()
        pdf.setFillColor(colors.HexColor("#CED8EA"))
        pdf.setStrokeColor(colors.HexColor("#D9E0EC"))
        pdf.setLineWidth(1.25)
        pdf.circle(page_width / 2, page_height / 2 - 3 * mm, 39 * mm, fill=0, stroke=1)
        pdf.circle(page_width / 2, page_height / 2 - 3 * mm, 32 * mm, fill=0, stroke=1)
        pdf.setFont("Helvetica-Bold", 27)
        pdf.drawCentredString(page_width / 2, page_height / 2 + 1 * mm, "ePACedula")
        pdf.setFont("Helvetica-Bold", 13)
        pdf.drawCentredString(page_width / 2, page_height / 2 - 9 * mm, "ABORLAN, PALAWAN")
        pdf.translate(page_width / 2, page_height / 2)
        pdf.rotate(25)
        pdf.setFont("Helvetica-Bold", 34)
        pdf.drawCentredString(0, -2 * mm, "")
        pdf.restoreState()

    @classmethod
    def _draw_tax_table(cls, pdf, x, y, width, height, application):
        label_width = width - 58 * mm
        amount_width = 58 * mm
        row_count = 5
        row_h = height / row_count
        basic = Decimal("5.00")
        additional = max(Decimal(application.assessed_amount) - basic, Decimal("0.00"))
        gross_component = min(Decimal(application.gross_receipts) * Decimal("0.001"), additional)
        remaining = max(additional - gross_component, Decimal("0.00"))
        salary_component = min(Decimal(application.salaries) * Decimal("0.001"), remaining)
        other_component = max(additional - gross_component - salary_component, Decimal("0.00"))
        rows = [
            ("A. BASIC COMMUNITY TAX", "Basic assessment", basic),
            ("B1. GROSS RECEIPTS / EARNINGS", f"Declared basis: PHP {application.gross_receipts:,.2f}", gross_component),
            ("B2. SALARIES OR GROSS RECEIPTS", f"Declared basis: PHP {application.salaries:,.2f}", salary_component),
            ("B3. INCOME FROM REAL PROPERTY / OTHER", f"Declared basis: PHP {application.income_other:,.2f}", other_component),
            ("TOTAL ASSESSMENT", "Assessment recorded by the issuing office", Decimal(application.assessed_amount)),
        ]
        pdf.setStrokeColor(cls.LINE)
        for index, (title, detail, amount) in enumerate(rows):
            row_y = y + height - ((index + 1) * row_h)
            fill = colors.HexColor("#EEF2F8") if index == row_count - 1 else None
            cls._box(pdf, x, row_y, label_width, row_h, fill=fill)
            cls._box(pdf, x + label_width, row_y, amount_width, row_h, fill=fill)
            pdf.setFillColor(cls.INK)
            pdf.setFont("Helvetica-Bold", 7.5 if index < row_count - 1 else 8.5)
            pdf.drawString(x + 2.5 * mm, row_y + row_h - 4.2 * mm, title)
            pdf.setFillColor(cls.MUTED)
            pdf.setFont("Helvetica", 5.8)
            cls._fit_text(pdf, detail, x + 2.5 * mm, row_y + 3 * mm, label_width - 5 * mm, 5.8, "Helvetica")
            pdf.setFillColor(cls.INK)
            pdf.setFont("Helvetica-Bold", 9 if index < row_count - 1 else 10)
            pdf.drawRightString(x + width - 3 * mm, row_y + row_h / 2 - 1.5 * mm, f"PHP {amount:,.2f}")

    @classmethod
    def _draw_signature_area(cls, pdf, x, y, width, height, applicant, record):
        widths = [52 * mm, 80 * mm, 92 * mm, width - 224 * mm]
        labels = ["RIGHT THUMB PRINT", "TAXPAYER'S SIGNATURE", "ISSUING OFFICER", "DOCUMENT STATUS"]
        values = ["", "", record.issuing_officer.full_name.upper(), record.status]
        cursor_x = x
        for index, column_width in enumerate(widths):
            cls._box(pdf, cursor_x, y, column_width, height)
            pdf.setFillColor(cls.MUTED)
            pdf.setFont("Helvetica-Bold", 5.8)
            pdf.drawCentredString(cursor_x + column_width / 2, y + height - 4 * mm, labels[index])
            if index == 0:
                pdf.setStrokeColor(colors.HexColor("#B8BEC7"))
                pdf.setDash(2, 2)
                pdf.rect(cursor_x + 13 * mm, y + 4 * mm, column_width - 26 * mm, height - 10 * mm, fill=0, stroke=1)
                pdf.setDash()
            pdf.setFillColor(cls.INK if index != 3 else (colors.HexColor("#157347") if record.status == "VALID" else cls.DANGER))
            pdf.setFont("Helvetica-Bold", 6.7 if index != 3 else 10)
            cls._fit_text(pdf, values[index], cursor_x + 3 * mm, y + 4 * mm, column_width - 6 * mm, 6.7 if index != 3 else 10, "Helvetica-Bold", centered=True)
            cursor_x += column_width

    @classmethod
    def _field_row(cls, pdf, x, y, height, widths, values, serial_index=None):
        cursor_x = x
        for index, (width, (label, value)) in enumerate(zip(widths, values)):
            fill = colors.HexColor("#EEF2F8") if serial_index == index else None
            cls._box(pdf, cursor_x, y, width, height, fill=fill)
            pdf.setFillColor(cls.MUTED)
            pdf.setFont("Helvetica-Bold", 5.7)
            pdf.drawString(cursor_x + 2 * mm, y + height - 3.6 * mm, label)
            pdf.setFillColor(cls.DANGER if serial_index == index else cls.INK)
            font_size = 10.5 if serial_index == index else 8.5
            font_name = "Helvetica-Bold" if serial_index == index else "Helvetica"
            cls._fit_text(pdf, str(value), cursor_x + 2 * mm, y + 3.2 * mm, width - 4 * mm, font_size, font_name)
            cursor_x += width

    @classmethod
    def _box(cls, pdf, x, y, width, height, fill=None):
        pdf.setStrokeColor(cls.LINE)
        pdf.setLineWidth(.55)
        if fill:
            pdf.setFillColor(fill)
            pdf.rect(x, y, width, height, fill=1, stroke=1)
        else:
            pdf.rect(x, y, width, height, fill=0, stroke=1)

    @staticmethod
    def _fit_text(pdf, text, x, y, max_width, font_size, font_name, centered=False):
        clean = " ".join(str(text).split())
        size = font_size
        while size > 5 and stringWidth(clean, font_name, size) > max_width:
            size -= .35
        if stringWidth(clean, font_name, size) > max_width:
            while clean and stringWidth(f"{clean}...", font_name, size) > max_width:
                clean = clean[:-1]
            clean = f"{clean}..."
        pdf.setFont(font_name, size)
        if centered:
            pdf.drawCentredString(x + max_width / 2, y, clean)
        else:
            pdf.drawString(x, y, clean)
