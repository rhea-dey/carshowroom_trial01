from io import BytesIO

from PIL import Image

from app.frontend.assets import catalog_assets


def test_default_car_colours_match_each_car():
    '''Checks that each car id has its expected default colour.'''
    assert catalog_assets.DEFAULT_CAR_COLOURS == {
        "CR-101": "Purple",
        "CR-102": "Red",
        "CR-103": "Black",
        "CR-104": "Blue",
        "CR-105": "White",
        "CR-106": "Silver",
    }


def _load_image(monkeypatch, car):
    '''Loads a car image using a fake photo maker and returns it with the saved
       references.'''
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
    '''Checks that an image is built from raw image bytes.'''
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
    '''Checks that the catalog does not try to open image file paths.'''
    image_opened = False

    def fail_if_opened(*_args, **_kwargs):
        '''Records that it was called and raises an error to fail the test.'''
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


def test_custom_car_image_crops_colour_and_fits_size(monkeypatch):
    '''Checks that the custom image is cropped to the chosen colour and
       resized.'''
    image = Image.new("RGB", (60, 60), "white")
    colours = [
        (0, 0, 0),
        (255, 0, 0),
        (128, 128, 128),
        (128, 0, 128),
        (255, 192, 203),
        (0, 0, 255),
    ]
    for index, colour in enumerate(colours):
        x, y = (index % 2) * 30, (index // 2) * 20
        image.paste(colour, (x, y, x + 30, y + 20))
    image_data = BytesIO()
    image.save(image_data, format="PNG")

    monkeypatch.setattr(
        catalog_assets.ImageTk,
        "PhotoImage",
        lambda image, master: image,
    )
    image_references = []
    photo = catalog_assets.load_car_image(
        {"carId": "CR-101", "customImages": [image_data.getvalue()]},
        size=(15, 10),
        master=None,
        image_references=image_references,
        colour="Blue",
    )

    assert photo is not None
    assert photo.size == (15, 10)
    assert photo.getpixel((7, 5)) == (0, 0, 255)
    assert image_references == [photo]
