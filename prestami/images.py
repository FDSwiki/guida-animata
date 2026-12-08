"""
Loan photos: check the uploaded file, make it smaller, remove the background.

Removing the background uses the "rembg" library, which is OPTIONAL:
- if rembg is installed, the photo becomes a transparent WebP "sticker";
- if it is not installed (or something goes wrong), we keep the normal
  photo, and the page shows it inside a white frame instead.
Either way, the app keeps working.
"""

import os
import uuid

from PIL import Image, ImageOps, UnidentifiedImageError

# Try to load rembg. If it is missing, we simply skip background removal.
# (When rembg is installed without its "cpu" extra, it stops Python with
# SystemExit instead of ImportError: we catch that too, so the app starts.)
try:
    from rembg import new_session, remove
    REMBG_AVAILABLE = True
except (ImportError, SystemExit):
    REMBG_AVAILABLE = False

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_SIDE = 800       # pixels: big enough for a phone screen, small on disk
STICKER_PADDING = 24  # empty pixels kept around a cut-out object

# The AI model is loaded once, the first time it is needed (it is slow to load).
_rembg_session = None


class PhotoError(Exception):
    """The uploaded file cannot be used. The message is shown to the user."""


def save_photo(file_storage, upload_folder):
    """Save an uploaded photo and return (filename, cut_out).

    file_storage  -- the file from request.files["photo"]
    upload_folder -- where to save it (static/uploads)
    cut_out       -- True if the background was removed
    """
    extension = file_storage.filename.rsplit(".", 1)[-1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise PhotoError("Use a JPG, PNG or WebP photo.")

    # Opening the file with Pillow is the real test: it must be an image.
    try:
        image = Image.open(file_storage.stream)
        image.load()
    except (UnidentifiedImageError, OSError):
        raise PhotoError("This file is not a picture.")

    # Phones store rotation as a tag: apply it, then shrink the image.
    image = ImageOps.exif_transpose(image)
    image.thumbnail((MAX_SIDE, MAX_SIDE))

    cut_out_image = remove_background(image)
    name = uuid.uuid4().hex  # random name: no clashes, no user-chosen paths

    if cut_out_image is not None:
        # WebP keeps the transparency and is about 10 times smaller than PNG.
        filename = name + ".webp"
        cut_out_image.save(os.path.join(upload_folder, filename), "WEBP", quality=85)
        return filename, True

    filename = name + ".jpg"
    image.convert("RGB").save(os.path.join(upload_folder, filename), "JPEG", quality=85)
    return filename, False


def remove_background(image):
    """Return the image with a transparent background, or None if not possible."""
    global _rembg_session
    if not REMBG_AVAILABLE:
        return None
    try:
        if _rembg_session is None:
            _rembg_session = new_session("isnet-general-use")
        result = remove(image.convert("RGB"), session=_rembg_session)
    except Exception:
        # Any problem with the AI model: fall back to the normal photo.
        return None

    # Crop the empty space around the object, keeping a small margin.
    box = result.getbbox()
    if box is None:
        return None  # nothing was found in the photo
    left, top, right, bottom = box
    result = result.crop((left, top, right, bottom))
    return ImageOps.expand(result, border=STICKER_PADDING, fill=(0, 0, 0, 0))
