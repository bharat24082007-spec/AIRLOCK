# Image privacy

[Reader](xray/media.py) uses [Pillow 13.0.0](https://pillow.readthedocs.io/en/stable/reference/Image.html) in the disposable job. It verifies the expected signature family, reopens the snapshot for decoding and inspects JPEG, PNG, TIFF and WebP frames. It checks dimensions, treats decompression warnings as limits and applies EXIF orientation to a working image before [local OCR](OCR_ENGINE.md).

The reader checks exposed EXIF and selected nested directories, PNG text fields, XMP elements and attributes, and available IPTC records. GPS tags, owner and device or lens serial fields carry high sensitivity. Camera make, model, lens, software, dates, author, copyright, description, comments and metadata containers invite review. Ordinary dimensions do not cause a sensitive finding. GPS flags indicate location-related tags, without revealing coordinates or confirming a valid location. No geocoding occurs. Selected string values go through local detection. A recognized EXIF thumbnail pointer marks an unread thumbnail and partial coverage.

[ExifTool](https://github.com/exiftool/exiftool) has much wider vendor and metadata support. Version 13.64 was used separately to inspect publication images. The Windows distribution adds an executable, runtime files, format handlers and a subprocess boundary. Pillow was already needed for rendering and OCR. Keeping it in one bounded parser avoids staging original files for an external command. This choice misses manufacturer-specific fields, some preview formats and undocumented blocks. There is no equivalent coverage claim.

See [synthetic metadata checks](FILE_BENCHMARK_REPORT.md). The GPS and comment cases establish selected tag recognition. They do not validate every GPS representation or every IPTC or XMP layout.
