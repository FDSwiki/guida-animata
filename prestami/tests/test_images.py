"""Tests for photo upload: resizing, wrong files, optional background removal."""

import io
import os

import pytest
from PIL import Image
from werkzeug.datastructures import FileStorage

import images
from db import get_db


def _jpeg_bytes(width=2000, height=1000):
    """A real JPEG image made in memory."""
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), (200, 80, 40)).save(buffer, "JPEG")
    buffer.seek(0)
    return buffer


def test_save_photo_without_rembg(monkeypatch, tmp_path):
    monkeypatch.setattr(images, "REMBG_AVAILABLE", False)
    upload = FileStorage(stream=_jpeg_bytes(), filename="umbrella.jpg")

    filename, cut_out = images.save_photo(upload, str(tmp_path))

    assert cut_out is False
    with Image.open(tmp_path / filename) as saved:
        assert max(saved.size) == 800


def test_save_photo_rejects_non_image(tmp_path):
    fake = FileStorage(stream=io.BytesIO(b"not really a picture"), filename="photo.jpg")
    with pytest.raises(images.PhotoError):
        images.save_photo(fake, str(tmp_path))


def test_save_photo_rejects_wrong_extension(tmp_path):
    upload = FileStorage(stream=_jpeg_bytes(), filename="virus.exe")
    with pytest.raises(images.PhotoError):
        images.save_photo(upload, str(tmp_path))


def _register_friends(client, auth):
    auth.register("fede")
    auth.logout()
    auth.register("giulia")
    auth.logout()
    auth.login("fede")
    client.post("/friends/2/add")


def test_new_loan_with_photo_stores_filename(app, client, auth, monkeypatch):
    monkeypatch.setattr(images, "REMBG_AVAILABLE", False)
    _register_friends(client, auth)

    client.post("/loans/new", content_type="multipart/form-data", data={
        "category": "object", "title": "Umbrella", "quantity": "1",
        "borrower_type": "friend", "friend_id": "2",
        "photo": (_jpeg_bytes(), "umbrella.jpg"),
    })

    with app.app_context():
        loan = get_db().execute("SELECT photo, photo_cut_out FROM loans").fetchone()
    assert loan["photo"] is not None
    assert os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], loan["photo"]))


def test_new_loan_with_bad_photo_shows_error(app, client, auth):
    _register_friends(client, auth)
    response = client.post("/loans/new", content_type="multipart/form-data", data={
        "category": "object", "title": "Umbrella", "quantity": "1",
        "borrower_type": "friend", "friend_id": "2",
        "photo": (io.BytesIO(b"hello"), "photo.jpg"),
    })
    assert response.status_code == 200
    assert b"not a picture" in response.data


def test_upload_too_large_shows_error(client, auth):
    _register_friends(client, auth)
    response = client.post("/loans/new", content_type="multipart/form-data", data={
        "category": "object", "title": "Umbrella",
        "photo": (io.BytesIO(b"0" * (9 * 1024 * 1024)), "huge.jpg"),
    })
    assert response.status_code == 413
    assert b"too large" in response.data
