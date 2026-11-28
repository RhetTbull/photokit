"""Test setting asset description (caption) via PhotoKit

These tests add an asset to the Photos library and delete it when done.
"""

from __future__ import annotations

import pathlib
from typing import Generator

import pytest

import photokit
import photokit.asset

PHOTO = pathlib.Path(__file__).parent / "assets" / "edit" / "IMG_4682.HEIC"


@pytest.fixture(scope="module")
def library() -> photokit.PhotoLibrary:
    return photokit.PhotoLibrary()


@pytest.fixture(scope="module")
def photo(library: photokit.PhotoLibrary) -> Generator[photokit.PhotoAsset, None, None]:
    asset = library.add_photo(PHOTO)
    yield asset
    library.delete_assets([asset])


@pytest.fixture
def no_scriptingbridge(monkeypatch):
    """Fail if the ScriptingBridge fallback is used"""

    def _fail(*args, **kwargs):
        raise AssertionError("ScriptingBridge fallback should not be used")

    monkeypatch.setattr(photokit.asset, "photo_set_description", _fail)


@pytest.mark.parametrize(
    "value", ["Test description", "Café 🌅 — naïve ✓", "Line one\nLine two"]
)
def test_set_description(photo: photokit.PhotoAsset, no_scriptingbridge, value: str):
    photo.description = value
    assert photo.description == value


@pytest.mark.parametrize("clear_value", [None, ""])
def test_clear_description(
    photo: photokit.PhotoAsset, no_scriptingbridge, clear_value: str | None
):
    photo.description = "To be cleared"
    assert photo.description == "To be cleared"
    photo.description = clear_value
    assert not photo.description
