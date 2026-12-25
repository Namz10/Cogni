import io

import pytest
from PIL import Image

from app.errors import AppError
from app.services import uploads
from app.services.uploads import check, clean_image, sniff


def photo(size=(800, 600), fmt="JPEG", **kw):
    out = io.BytesIO()
    Image.new("RGB", size, "white").save(out, fmt, **kw)
    return out.getvalue()


def test_types_come_from_bytes_not_names():
    assert [sniff(b) for b in (photo(), photo(fmt="PNG"), b"%PDF-1.7", b"RIFF\0\0\0\0WAVEfmt ")] == ["jpeg", "png", "pdf", "wav"]
    assert sniff(b"RIFF\0\0\0\0WEBP") is None


@pytest.mark.parametrize("fake", [b"<html><script>", b"MZ\x90\0", b"GIF89a"])
def test_fake_jpg_is_refused(fake):
    with pytest.raises(AppError) as e:
        check([fake], {"jpeg", "png"})
    assert e.value.status == 415


def test_jpeg_header_with_garbage_is_refused():
    data = b"\xff\xd8\xff\xe0" + b"not an image" * 50
    assert check([data], {"jpeg"}) == ["jpeg"]
    with pytest.raises(AppError) as e:
        clean_image(data)
    assert e.value.code == "unreadable_image"


def test_total_size_empty_and_wrong_kind():
    for files, code in (([b"%PDF-" + b"0" * 2_100_000] * 2, "upload_too_large"), ([b""], "empty_upload"), ([], "empty_upload"),
                        ([b"%PDF-"], "unsupported_file")):
        with pytest.raises(AppError) as e:
            check(files, {"pdf"} if code != "unsupported_file" else {"jpeg"})
        assert e.value.code == code


def test_exif_and_hidden_data_are_removed():
    exif = Image.Exif()
    exif[0x010F] = "SecretCamera"
    exif.get_ifd(0x8825)[1] = "N"
    dirty = photo(exif=exif, comment=b"SecretComment") + b"SecretTrailer"
    assert b"SecretCamera" in dirty and b"SecretComment" in dirty
    clean = clean_image(dirty)
    assert b"Secret" not in clean
    with Image.open(io.BytesIO(clean)) as img:
        assert not img.getexif() and "exif" not in img.info


def test_rotation_is_applied_before_exif_is_dropped():
    exif = Image.Exif()
    exif[0x0112] = 6
    with Image.open(io.BytesIO(clean_image(photo((800, 600), exif=exif)))) as img:
        assert img.size == (600, 800)


@pytest.mark.parametrize(("size", "expected"), [((3000, 1500), (1400, 700)), ((800, 600), (800, 600))])
def test_long_edge_is_capped_and_small_images_are_not_enlarged(size, expected):
    with Image.open(io.BytesIO(clean_image(photo(size)))) as img:
        assert img.size == expected and img.format == "JPEG"


def test_pixel_bombs_are_refused(monkeypatch):
    monkeypatch.setattr(uploads, "MAX_PIXELS", 1000)
    with pytest.raises(AppError) as e:
        clean_image(photo())
    assert e.value.status == 413


async def test_storage_is_private_and_unguessable(monkeypatch):
    from vercel import blob

    saved, deleted = [], []

    async def put(path, body, **kw):
        saved.append((path, kw))
        return type("R", (), {"pathname": path})()

    async def delete(path):
        deleted.append(path)

    monkeypatch.setattr(blob, "put_blob", put)
    monkeypatch.setattr(blob, "delete_blob", delete)
    a, b = [await uploads.store(b"x", "pdf", "application/pdf") for _ in range(2)]
    assert a != b and len(a) > 36 and all(kw["access"] == "private" for _, kw in saved)
    await uploads.discard(a)
    assert deleted == [a]
