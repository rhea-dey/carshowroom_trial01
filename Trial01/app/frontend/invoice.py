import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tkinter as tk
from decimal import Decimal, InvalidOperation
from tkinter import filedialog, messagebox
from typing import Any, BinaryIO
from urllib.parse import quote, urlencode
import webbrowser
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.frontend.assets.theme import COLORS, FONTS, PDF_FONTS, PDF_FONT_SIZES

def _invoice_price(selection: dict[str, Any]) -> Decimal:
    '''Returns the car price as a Decimal, or raises an error if invalid.'''
    try:
        car_price = Decimal(str(selection["car"].get("price")))
    except (InvalidOperation, ValueError, KeyError) as error:
        raise ValueError("Invalid car price.") from error

    if not car_price.is_finite() or car_price < 0:
        raise ValueError("Invalid car price.")
    return car_price

def _invoice_text(
    selection: dict[str, Any],
    booking_id: str,
    customer_id: str,
    customer_name: str,
    customer_email: str,
    customer_phone: str,
    car_price: Decimal,
) -> str:
    '''Builds the plain-text invoice that is used as the email body.'''
    car = selection["car"]
    return "\n".join(
        (
            "RheaLaysa Cars — Invoice",
            f"Booking ID: {booking_id}",
            f"Customer: {customer_name} (ID: {customer_id})",
            f"Email: {customer_email}",
            f"Phone: {customer_phone}",
            f"Vehicle: {car.get('model', 'N/A')} ({car.get('carId', 'N/A')})",
            f"Exterior: {selection.get('carColour', 'As selected')}",
            f"Interior: {selection.get('seatColour', 'As selected')}",
            f"Wheels: {selection.get('tyreSize', 'As selected')}",
            f"Total: INR {car_price:,.2f}",
            (
                "Customisation charges are included. "
                "Tax calculation is not configured."
            ),
        )
    )

def _write_invoice_pdf(
    destination: str | Path | BinaryIO,
    selection: dict[str, Any],
    booking_id: str,
    customer_id: str,
    customer_name: str,
    customer_email: str,
    customer_phone: str,
    car_price: Decimal,
) -> None:
    '''Writes the invoice as a PDF file or stream using the booking details.'''
    car = selection["car"]
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="InvoiceTitle",
            parent=styles["Title"],
            fontName=PDF_FONTS["bold"],
            fontSize=PDF_FONT_SIZES["title"],
            textColor=colors.HexColor(COLORS["ink"]),
            alignment=TA_CENTER,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="InvoiceHeading",
            parent=styles["Heading2"],
            fontName=PDF_FONTS["bold"],
            fontSize=PDF_FONT_SIZES["heading"],
        )
    )
    styles.add(
        ParagraphStyle(
            name="InvoiceBody",
            parent=styles["Normal"],
            fontName=PDF_FONTS["regular"],
            fontSize=PDF_FONT_SIZES["body"],
        )
    )
    styles.add(
        ParagraphStyle(
            name="InvoiceBodyBold",
            parent=styles["InvoiceBody"],
            fontName=PDF_FONTS["bold"],
        )
    )
    styles.add(
        ParagraphStyle(
            name="InvoiceMuted",
            parent=styles["InvoiceBody"],
            fontSize=PDF_FONT_SIZES["note"],
            textColor=colors.HexColor(COLORS["muted"]),
        )
    )
    styles.add(
        ParagraphStyle(
            name="InvoiceTotal",
            parent=styles["Heading2"],
            fontSize=PDF_FONT_SIZES["total"],
            alignment=TA_RIGHT,
            textColor=colors.HexColor(COLORS["invoice_total"]),
            spaceBefore=12,
        )
    )
    details = [
        ["Booking ID", booking_id, "Customer ID", customer_id],
        ["Customer", customer_name, "Email", customer_email or "Not provided"],
        [
            "Phone",
            customer_phone or "Not provided",
            "Vehicle",
            str(car.get("model", "N/A")),
        ],
        [
            "Car ID",
            str(car.get("carId", "N/A")),
            "Exterior",
            str(selection.get("carColour", "As selected")),
        ],
        [
            "Interior",
            str(selection.get("seatColour", "As selected")),
            "Wheels",
            str(selection.get("tyreSize", "As selected")),
        ],
    ]
    rows = [
        ["Item", "Details", "Amount"],
        [
            "Base car price",
            str(car.get("model", "Vehicle")),
            f"INR {car_price:,.2f}",
        ],
        [
            "Customisation",
            f"{selection.get('carColour', 'As selected')} / "
            f"{selection.get('seatColour', 'As selected')} / "
            f"{selection.get('tyreSize', 'As selected')}",
            "Included",
        ],
        ["Taxes", "Not configured", "—"],
    ]
    story = [
        Paragraph("RheaLaysa Cars", styles["InvoiceTitle"]),
        Paragraph("INVOICE", styles["InvoiceHeading"]),
        Spacer(1, 0.18 * inch),
        Table(
            [
                [
                    Paragraph(
                        escape(str(value)),
                        (
                            styles["InvoiceBodyBold"]
                            if index % 2 == 0
                            else styles["InvoiceBody"]
                        ),
                    )
                    for index, value in enumerate(row)
                ]
                for row in details
            ],
            colWidths=[0.9 * inch, 2.2 * inch, 0.9 * inch, 2.3 * inch],
            style=TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, -1),
                        colors.HexColor(COLORS["background"]),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, -1),
                        colors.HexColor(COLORS["ink"]),
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.4,
                        colors.HexColor(COLORS["line"]),
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            ),
        ),
        Spacer(1, 0.3 * inch),
        Paragraph("BILLING BREAKDOWN", styles["InvoiceHeading"]),
        Spacer(1, 0.1 * inch),
        Table(
            [
                [
                    Paragraph(escape(str(value)), styles["InvoiceBody"])
                    for value in row
                ]
                for row in rows
            ],
            colWidths=[1.6 * inch, 3.6 * inch, 1.1 * inch],
            style=TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor(COLORS["ink"]),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor(COLORS["white"]),
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.4,
                        colors.HexColor(COLORS["line"]),
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (2, 1), (2, -1), "RIGHT"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 9),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ]
            ),
        ),
        Paragraph(f"FINAL TOTAL: INR {car_price:,.2f}", styles["InvoiceTotal"]),
        Spacer(1, 0.2 * inch),
        Paragraph(
            "Customisation charges are included in the displayed price. "
            "Tax calculation is not configured in this demo.",
            styles["InvoiceMuted"],
        ),
    ]
    output = str(destination) if isinstance(destination, Path) else destination
    SimpleDocTemplate(
        output,
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"Invoice {booking_id}",
        author="RheaLaysa Cars",
    ).build(story)

def _safe_invoice_filename(booking_id: str) -> str:
    '''Returns a PDF file name for the booking with unsafe characters removed.'''
    safe_id = re.sub(r"[^A-Za-z0-9._-]", "_", booking_id)
    return f"invoice-{safe_id or 'booking'}.pdf"

def display_invoice(
    parent: tk.Misc,
    selection: dict[str, Any],
    booking_id: str,
    customer_id: str,
    customer_name: str,
    customer_phone: str,
    customer_email: str = "",
) -> None:
    '''Shows the invoice window with email, print and download buttons.'''
    try:
        car_price = _invoice_price(selection)
    except ValueError:
        messagebox.showerror("Invoice", "Invalid car price.", parent=parent)
        return

    bill_window = tk.Toplevel(parent)
    bill_window.title("RheaLaysa Cars | Invoice")
    bill_window.geometry("820x760")
    bill_window.configure(bg=COLORS["background"])
    bill_window.resizable(False, False)

    header = tk.Frame(bill_window, bg=COLORS["ink"], padx=30, pady=20)
    header.pack(fill="x")
    tk.Label(
        header,
        text="RheaLaysa Cars",
        font=FONTS["invoice_brand"],
        bg=COLORS["ink"],
        fg=COLORS["white"],
    ).pack(anchor="w")
    tk.Label(
        header,
        text="INVOICE",
        font=FONTS["text_bold"],
        bg=COLORS["ink"],
        fg=COLORS["invoice_header_text"],
    ).pack(anchor="w", pady=(5, 0))

    content = tk.Frame(bill_window, bg=COLORS["background"], padx=28, pady=18)
    content.pack(fill="both", expand=True)
    details = tk.Frame(content, bg=COLORS["card"], padx=18, pady=14)
    details.pack(fill="x")
    car = selection["car"]
    detail_rows = (
        ("BOOKING ID", booking_id),
        ("CUSTOMER", f"{customer_name}  ·  ID {customer_id}"),
        ("EMAIL", customer_email or "Not provided"),
        ("PHONE", customer_phone or "Not provided"),
        ("VEHICLE", f"{car.get('model', 'N/A')}  ·  {car.get('carId', 'N/A')}"),
    )
    for label, value in detail_rows:
        row = tk.Frame(details, bg=COLORS["card"])
        row.pack(fill="x", pady=4)
        tk.Label(
            row,
            text=label,
            font=FONTS["label_small"],
            fg=COLORS["muted"],
            bg=COLORS["card"],
            width=14,
            anchor="w",
        ).pack(side="left")
        tk.Label(
            row,
            text=value,
            font=FONTS["text_bold"] if label == "BOOKING ID" else FONTS["text"],
            fg=COLORS["ink"],
            bg=COLORS["card"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

    tk.Label(
        content,
        text="BILLING BREAKDOWN",
        font=FONTS["text_bold"],
        fg=COLORS["accent"],
        bg=COLORS["background"],
    ).pack(anchor="w", pady=(18, 8))
    breakdown = tk.Frame(content, bg=COLORS["card"], padx=16, pady=8)
    breakdown.pack(fill="x")

    def bill_row(label: str, value: str, strong: bool = False) -> None:
        '''Adds one label and value line to the billing breakdown.'''
        row = tk.Frame(breakdown, bg=COLORS["card"])
        row.pack(fill="x", pady=7)
        font = FONTS["text_bold"] if strong else FONTS["text"]
        tk.Label(
            row,
            text=label,
            font=font,
            fg=COLORS["ink"],
            bg=COLORS["card"],
        ).pack(side="left")
        tk.Label(
            row,
            text=value,
            font=font,
            fg=COLORS["ink"],
            bg=COLORS["card"],
        ).pack(side="right")

    bill_row("Base car price", f"₹{car_price:,.2f}")
    bill_row("Exterior colour", str(selection.get("carColour", "As selected")))
    bill_row("Interior colour", str(selection.get("seatColour", "As selected")))
    bill_row("Wheels", str(selection.get("tyreSize", "As selected")))
    bill_row("Customisation charges", "Included")
    bill_row("Taxes", "Not configured")
    tk.Frame(breakdown, bg=COLORS["line"], height=1).pack(fill="x", pady=(5, 8))
    bill_row("FINAL TOTAL", f"₹{car_price:,.2f}", strong=True)

    tk.Label(
        content,
        text=(
            "Customisation charges are included in the displayed price. "
            "Tax calculation is not configured."
        ),
        font=FONTS["text_small"],
        bg=COLORS["background"],
        fg=COLORS["muted"],
        wraplength=740,
        justify="left",
    ).pack(anchor="w", pady=(12, 0))

    footer = tk.Frame(bill_window, bg=COLORS["background"], padx=28)
    footer.pack(fill="x", pady=(0, 20))

    def email_invoice() -> None:
        '''Opens the email app with the invoice text, or shows an error.'''
        if not customer_email:
            messagebox.showerror(
                "Email invoice",
                "No customer email address is available.",
                parent=bill_window,
            )
            return
        email_body = _invoice_text(
            selection,
            booking_id,
            customer_id,
            customer_name,
            customer_email,
            customer_phone,
            car_price,
        )
        email_subject = f"RheaLaysa Cars invoice {booking_id}"
        query = urlencode({"subject": email_subject, "body": email_body})
        mailto = f"mailto:{quote(customer_email, safe='@')}?{query}"
        try:
            opened = webbrowser.open(mailto)
        except webbrowser.Error as error:
            messagebox.showerror(
                "Email invoice",
                f"Could not open an email application:\n{error}",
                parent=bill_window,
            )
            return
        if not opened:
            messagebox.showerror(
                "Email invoice",
                "No email application could be opened.",
                parent=bill_window,
            )

    def download_invoice() -> None:
        '''Asks where to save the invoice and writes it there as a PDF.'''
        path = filedialog.asksaveasfilename(
            parent=bill_window,
            title="Download invoice",
            defaultextension=".pdf",
            filetypes=(("PDF document", "*.pdf"),),
            initialfile=_safe_invoice_filename(booking_id),
        )
        if not path:
            return
        try:
            _write_invoice_pdf(
                path,
                selection,
                booking_id,
                customer_id,
                customer_name,
                customer_email,
                customer_phone,
                car_price,
            )
        except (OSError, ValueError) as error:
            messagebox.showerror(
                "Download invoice",
                f"Could not save the invoice:\n{error}",
                parent=bill_window,
            )
            return
        messagebox.showinfo(
            "Download invoice",
            "Invoice saved successfully.",
            parent=bill_window,
        )

    def print_invoice() -> None:
        '''Saves the invoice as a temporary PDF and sends it to the printer.'''
        path = Path(tempfile.gettempdir()) / _safe_invoice_filename(booking_id)
        try:
            _write_invoice_pdf(
                path,
                selection,
                booking_id,
                customer_id,
                customer_name,
                customer_email,
                customer_phone,
                car_price,
            )
            if sys.platform == "win32":
                startfile = getattr(os, "startfile", None)
                if startfile is None:
                    raise OSError("The system print handler is unavailable.")
                startfile(str(path), "print")
            else:
                subprocess.run(["lp", str(path)], check=True)
        except (OSError, subprocess.CalledProcessError, ValueError) as error:
            messagebox.showerror(
                "Print invoice",
                f"Could not print the invoice:\n{error}",
                parent=bill_window,
            )

    buttons = tk.Frame(footer, bg=COLORS["background"])
    buttons.pack(fill="x")
    for column in range(3):
        buttons.grid_columnconfigure(
            column,
            weight=1,
            uniform="invoice-actions",
        )
    for column, (text, command) in enumerate(
        (
            ("EMAIL INVOICE", email_invoice),
            ("PRINT INVOICE", print_invoice),
            ("DOWNLOAD INVOICE", download_invoice),
        )
    ):
        tk.Button(
            buttons,
            text=text,
            font=FONTS["text_small_bold"],
            fg=COLORS["white"],
            bg=COLORS["ink"],
            activebackground=COLORS["button_active_background"],
            activeforeground=COLORS["white"],
            relief="flat",
            bd=0,
            anchor="center",
            justify="center",
            cursor="hand2",
            pady=12,
            command=command,
        ).grid(
            row=0,
            column=column,
            sticky="ew",
            padx=(0 if column == 0 else 8, 0),
        )