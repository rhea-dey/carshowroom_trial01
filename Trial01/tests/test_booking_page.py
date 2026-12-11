from decimal import Decimal
from types import SimpleNamespace

from app.frontend import booking_page
from app.frontend.booking_page import BookingPage


class FakeWidget:
    def __init__(self, *_args, **_kwargs):
        pass

    def pack(self, **_kwargs):
        return self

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

    monkeypatch.setattr(booking_page.tk, "Toplevel", FakeWidget)
    monkeypatch.setattr(booking_page.tk, "Frame", FakeWidget)
    monkeypatch.setattr(
        booking_page.tk,
        "Label",
        lambda _parent, **options: labels.append(options) or FakeWidget(),
    )
    monkeypatch.setattr(booking_page.tk, "Button", lambda *_args, **_kwargs: FakeWidget())

    BookingPage.show_bill(
        SimpleNamespace(
            customer_id="42",
            customer_name="Alex Morgan",
            customer_phone="555-0101",
        ),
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
    )

    rendered_text = [label.get("text") for label in labels]
    assert "Customer ID: 42 (Alex Morgan, 555-0101)" in rendered_text
    assert "Car ID: CR-101" in rendered_text
    assert "Base car price" in rendered_text
    assert "₹1,234.50" in rendered_text
    assert "FINAL TOTAL: ₹1,234.50" in rendered_text


def test_show_bill_rejects_missing_or_invalid_price(monkeypatch):
    errors = []
    monkeypatch.setattr(
        booking_page.messagebox,
        "showerror",
        lambda title, message: errors.append((title, message)),
    )

    BookingPage.show_bill(
        SimpleNamespace(
            customer_id="42",
            customer_name="Alex Morgan",
            customer_phone="555-0101",
        ),
        {"car": {"displayPrice": "₹1,234.50"}},
        "booking-007",
    )

    assert errors == [("Error", "Invalid car price.")]
