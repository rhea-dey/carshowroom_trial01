from decimal import Decimal
from io import BytesIO

from app.frontend import invoice


class FakeWidget:
    def __init__(self, *_args, **_kwargs):
        pass

    def pack(self, **_kwargs):
        return self

    def grid(self, **_kwargs):
        return self

    def grid_columnconfigure(self, *_args, **_kwargs):
        pass

    def title(self, _title):
        pass

    def geometry(self, _geometry):
        pass

    def configure(self, **_kwargs):
        pass

    def resizable(self, _width, _height):
        pass

    def destroy(self):
        pass


def test_show_bill_uses_numeric_price_and_current_booking_ids(monkeypatch):
    labels = []
    buttons = []

    monkeypatch.setattr(invoice.tk, "Toplevel", FakeWidget)
    monkeypatch.setattr(invoice.tk, "Frame", FakeWidget)
    monkeypatch.setattr(
        invoice.tk,
        "Label",
        lambda _parent, **options: labels.append(options) or FakeWidget(),
    )
    monkeypatch.setattr(
        invoice.tk,
        "Button",
        lambda _parent, **options: buttons.append(options) or FakeWidget(),
    )

    invoice.display_invoice(
        FakeWidget(),
        {
            "car": {
                "carId": "CR-101",
                "model": "Panther GLS 130",
                "price": Decimal("1234.5"),
                "displayPrice": "₹1,234.50",
            },
            "carColour": "Midnight Blue",
            "seatColour": "Tan",
            "tyreSize": "17 Inch",
        },
        "booking-007",
        "42",
        "Alex Morgan",
        "555-0101",
    )

    rendered_text = [label.get("text") for label in labels]
    assert "Alex Morgan  ·  ID 42" in rendered_text
    assert "Panther GLS 130  ·  CR-101" in rendered_text
    assert "Base car price" in rendered_text
    assert "₹1,234.50" in rendered_text
    assert "FINAL TOTAL" in rendered_text
    assert [button["text"] for button in buttons] == [
        "EMAIL INVOICE",
        "PRINT INVOICE",
        "DOWNLOAD INVOICE",
    ]


def test_show_bill_rejects_missing_or_invalid_price(monkeypatch):
    errors = []
    monkeypatch.setattr(
        invoice.messagebox,
        "showerror",
        lambda title, message, **_kwargs: errors.append((title, message)),
    )

    invoice.display_invoice(
        FakeWidget(),
        {"car": {"displayPrice": "₹1,234.50"}},
        "booking-007",
        "42",
        "Alex Morgan",
        "555-0101",
    )

    assert errors == [("Invoice", "Invalid car price.")]


def test_invoice_pdf_is_generated_for_download():
    output = BytesIO()

    invoice._write_invoice_pdf(
        output,
        {
            "car": {
                "carId": "CR-101",
                "model": "Panther GLS 130",
            },
            "carColour": "Purple",
            "seatColour": "Tan",
            "tyreSize": "17 Inch",
        },
        "booking-007",
        "42",
        "Alex Morgan",
        "alex@example.com",
        "555-0101",
        Decimal("1234.50"),
    )

    assert output.getvalue().startswith(b"%PDF-")


def test_invoice_actions_email_save_and_print(monkeypatch, tmp_path):
    buttons = []
    email_links = []
    print_paths = []
    saved_path = tmp_path / "downloaded-invoice.pdf"
    monkeypatch.setattr(invoice.tk, "Toplevel", FakeWidget)
    monkeypatch.setattr(invoice.tk, "Frame", FakeWidget)
    monkeypatch.setattr(
        invoice.tk,
        "Label",
        lambda *_args, **_kwargs: FakeWidget(),
    )
    monkeypatch.setattr(
        invoice.tk,
        "Button",
        lambda _parent, **options: buttons.append(options) or FakeWidget(),
    )
    monkeypatch.setattr(
        invoice.webbrowser,
        "open",
        lambda url: email_links.append(url) or True,
    )
    monkeypatch.setattr(
        invoice.filedialog,
        "asksaveasfilename",
        lambda **_kwargs: str(saved_path),
    )
    monkeypatch.setattr(
        invoice.messagebox,
        "showinfo",
        lambda *_args, **_kwargs: None,
    )
    monkeypatch.setattr(invoice.tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(invoice.sys, "platform", "win32")
    monkeypatch.setattr(
        invoice.os,
        "startfile",
        lambda path, action: print_paths.append((path, action)),
        raising=False,
    )

    invoice.display_invoice(
        FakeWidget(),
        {
            "car": {
                "carId": "CR-101",
                "model": "Panther GLS 130",
                "price": "1234.50",
            },
            "carColour": "Purple",
            "seatColour": "Tan",
            "tyreSize": "17 Inch",
        },
        "booking-007",
        "42",
        "Alex Morgan",
        "555-0101",
        "alex@example.com",
    )

    commands = {button["text"]: button["command"] for button in buttons}
    commands["EMAIL INVOICE"]()
    commands["DOWNLOAD INVOICE"]()
    commands["PRINT INVOICE"]()

    assert email_links and email_links[0].startswith("mailto:alex@example.com?")
    assert saved_path.read_bytes().startswith(b"%PDF-")
    assert print_paths == [(str(tmp_path / "invoice-booking-007.pdf"), "print")]
    assert (
        tmp_path / "invoice-booking-007.pdf"
    ).read_bytes().startswith(b"%PDF-")
