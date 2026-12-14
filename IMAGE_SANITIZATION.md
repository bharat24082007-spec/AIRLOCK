# Image metadata and permanent pixel removal

The [visual worker](xray/clean_visual.py) supports single-frame JPEG, PNG, WebP and TIFF decoded as RGB, RGBA or grayscale. Embedded ICC profiles and unsupported modes or frames stop processing. [Pillow orientation normalization](https://pillow.readthedocs.io/en/stable/reference/ImageOps.html#PIL.ImageOps.exif_transpose) runs before dropping metadata. The result is converted to RGB or RGBA. Grayscale becomes RGB. Orientation can swap dimensions. Color appearance can change in managed viewers.

The selected transformation discards all original metadata, including GPS, camera identifiers, comments, timestamps, author, EXIF thumbnails, XMP and IPTC. Only new technical PNG structures are written. There is no source metadata dictionary in the writer output. PNG preserves decoded samples without another lossy JPEG encoding. Size can increase.

Region coordinates are in the normalized raster with exclusive right and bottom edges. Multiple black rectangles overwrite color and alpha permanently in the exported raster. The stippled original preview only illustrates the selection. The second panel decodes the actual candidate. Zoom changes display size only. Tesseract suggests up to 100 word rectangles per page. A suggested box can cut off strokes or include adjacent text. Confirm edges manually.

[Verification](xray/verify_visual.py) independently walks PNG chunks and CRCs, rejects nontechnical chunks and trailing compressed data, checks decoded dimensions, mode, empty metadata and exact pixel equality to a separately painted expected image. Local OCR checks specified targets. A low-confidence result stops export. [ExifTool](https://github.com/exiftool/exiftool) runs separately on synthetic outputs for [independent fidelity evaluation](FIDELITY_REPORT.md).

Metadata removal leaves visible information intact. Unselected pixels, including information hidden in transparent regions, may still contain sensitive material. There is no steganography detection claim.
