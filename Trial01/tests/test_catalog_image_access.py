from io import BytesIO

from PIL import Image

from Trial01.app.frontend import catalog_page


def _catalog_page(monkeypatch):
    page = catalog_page.CatalogPage.__new__(catalog_page.CatalogPage)
    page.image_references = []
    page.winfo_toplevel = lambda: None
    monkeypatch.setattr(catalog_page.ImageTk, "PhotoImage", lambda image, master: image)
    return page


def test_catalog_loads_images_from_bytes(monkeypatch):
    image = Image.new("RGB", (4, 4), "red")
    image_data = BytesIO()
    image.save(image_data, format="PNG")

    photo = _catalog_page(monkeypatch)._load_image(
        {"images": [image_data.getvalue()]},
    )

    assert photo is not None
    assert photo.size == (4, 4)


def test_catalog_does_not_open_image_paths(monkeypatch):
    image_opened = False

    def fail_if_opened(*_args, **_kwargs):
        nonlocal image_opened
        image_opened = True
        raise AssertionError("Catalog must not open image paths")

    monkeypatch.setattr(catalog_page.Image, "open", fail_if_opened)
    photo = _catalog_page(monkeypatch)._load_image(
        {"images": ["images/panther-gls-130.png"]},
    )

    assert photo is None
    assert not image_opened


class _SelectionButton:
    def __init__(self, exists):
        self.exists = exists
        self.configuration = None

    def winfo_exists(self):
        return self.exists

    def configure(self, **options):
        self.configuration = options


def test_selection_button_update_skips_destroyed_widget():
    page = catalog_page.CatalogPage.__new__(catalog_page.CatalogPage)
    page.selections = [{}]
    page.selection_button = _SelectionButton(exists=False)

    page._update_selection_button()

    assert page.selection_button.configuration is None


def test_selection_button_update_uses_current_selection_count():
    page = catalog_page.CatalogPage.__new__(catalog_page.CatalogPage)
    page.selections = [{}, {}]
    page.selection_button = _SelectionButton(exists=True)

    page._update_selection_button()

    assert page.selection_button.configuration == {
        "text": "Compare selection (2/3)",
        "state": "normal",
    }
