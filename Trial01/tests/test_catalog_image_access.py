from io import BytesIO

from PIL import Image

from Trial01.app.frontend import catalog_assets


def _load_image(monkeypatch, car):
    image_references = []
    monkeypatch.setattr(
        catalog_assets.ImageTk,
        "PhotoImage",
        lambda image, master: image,
    )
    photo = catalog_assets.load_car_image(
        car,
        size=(230, 125),
        master=None,
        image_references=image_references,
    )
    return photo, image_references


def test_catalog_loads_images_from_bytes(monkeypatch):
    image = Image.new("RGB", (4, 4), "red")
    image_data = BytesIO()
    image.save(image_data, format="PNG")

    photo, image_references = _load_image(
        monkeypatch,
        {"images": [image_data.getvalue()]},
    )

    assert photo is not None
    assert photo.size == (4, 4)
    assert image_references == [photo]


def test_catalog_does_not_open_image_paths(monkeypatch):
    image_opened = False

    def fail_if_opened(*_args, **_kwargs):
        nonlocal image_opened
        image_opened = True
        raise AssertionError("Catalog must not open image paths")

    monkeypatch.setattr(catalog_assets.Image, "open", fail_if_opened)
    photo, _image_references = _load_image(
        monkeypatch,
        {"images": ["images/panther-gls-130.png"]},
    )

    assert photo is None
    assert not image_opened
