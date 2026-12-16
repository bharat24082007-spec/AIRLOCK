"""Reproducible synthetic material for the bundled presentation."""
from io import BytesIO

from PIL import Image, ImageDraw, PngImagePlugin


PHOTO = "expo-photo"
PURIFIED = "expo-clean"
SHARING = "expo-share"
VALUE = "orchid rehearsal"
DRAFT = f"EXPO rehearsal notes\nA fictional participant chose {VALUE} as a private marker.\n"
REGION = (1, 43, 201, 685, 278)


def fixture_png() -> bytes:
    image = Image.new("RGB", (820, 350), "#F0F5EE")
    pen = ImageDraw.Draw(image)
    pen.rectangle((0, 0, 820, 105), fill="#152E3D")
    pen.rectangle((45, 200, 685, 280), fill="white")
    pen.text((43, 27), "Field notes / 01", font_size=40, fill="white")
    pen.text((44, 138), "AIRLOCK college expo · Synthetic exhibit", font_size=28, fill="#142C38")
    pen.text((62, 216), "exhibit@museum.example", font_size=36, fill="#111111")
    pen.text((46, 312), "Fictional record for local inspection", font_size=20, fill="#142C38")
    info = PngImagePlugin.PngInfo()
    info.add_text("Comment", "Fictional staging note for the AIRLOCK exhibit")
    buffer = BytesIO()
    image.save(buffer, format="PNG", pnginfo=info)
    return buffer.getvalue()
