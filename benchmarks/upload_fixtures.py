"""Build a harmless source and reference PNG outside the repository."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

folder=Path(sys.argv[1])
folder.mkdir()
image=Image.new("RGB",(960,220),"white")
draw=ImageDraw.Draw(image)
draw.text((25,60),"Please retain the public sample",font=ImageFont.truetype("arial.ttf",52),fill="black")
exif=Image.Exif()
exif[42033]="GatekeeperNeverIssued"
image.save(folder/"source.png",exif=exif)
image.save(folder/"expected.png")
with Image.open(folder/"source.png") as source, Image.open(folder/"expected.png") as expected:
    assert source.getexif()[42033]=="GatekeeperNeverIssued" and not expected.getexif()
    assert expected.tobytes()==source.tobytes()
print("Generated a labeled EXIF source and metadata-free reference PNG")
