"""Test setting asset keywords via PhotoKit

The library tests add an asset to the Photos library and delete it when done.
Keywords created by the tests are deleted when the module completes.
"""

from __future__ import annotations

import pathlib
import types
import unicodedata
from typing import Generator

import Photos
import pytest

import photokit
from photokit.photolibrary import PhotoLibrary

PHOTO = pathlib.Path(__file__).parent / "assets" / "edit" / "IMG_4682.HEIC"

# prefix for keywords created by these tests
PREFIX = "photokit-test-kw-"

NFC = unicodedata.normalize("NFC", f"{PREFIX}Cão")
NFD = unicodedata.normalize("NFD", NFC)


def _resolve(existing: list[str], titles: list[str]) -> list[str]:
    """Call PhotoLibrary._resolve_keyword_titles with a stub library"""
    stub = types.SimpleNamespace(
        _photosdb=types.SimpleNamespace(get_keyword_titles=lambda: existing)
    )
    return PhotoLibrary._resolve_keyword_titles(stub, titles)


@pytest.mark.parametrize(
    "existing,titles,expected",
    [
        ([], ["a", "b"], ["a", "b"]),
        (["a"], ["a", "a", "", "b"], ["a", "b"]),
        ([], [NFD], [NFC]),
        ([NFD], [NFC], [NFD]),
        ([NFD], [NFD], [NFD]),
        ([NFC, NFD], [NFD], [NFD]),
        ([NFC, NFD], ["other"], ["other"]),
        (["Test"], ["test"], ["test"]),
    ],
)
def test_resolve_keyword_titles(
    existing: list[str], titles: list[str], expected: list[str]
):
    assert _resolve(existing, titles) == expected


@pytest.fixture(scope="module")
def library() -> photokit.PhotoLibrary:
    return photokit.PhotoLibrary()


@pytest.fixture(scope="module")
def photo(
    library: photokit.PhotoLibrary,
) -> Generator[photokit.PhotoAsset, None, None]:
    asset = library.add_photo(PHOTO)
    yield asset
    library.delete_assets([asset])
    _delete_test_keywords(library)


def _delete_test_keywords(library: photokit.PhotoLibrary):
    """Delete keywords created by these tests"""
    keywords = Photos.PHKeyword.fetchKeywordsWithOptions_(None)
    test_keywords = [
        keywords.objectAtIndex_(idx)
        for idx in range(keywords.count())
        if keywords.objectAtIndex_(idx).title().startswith(PREFIX)
    ]
    if test_keywords:
        library._phphotolibrary.performChangesAndWait_error_(
            lambda: Photos.PHKeywordChangeRequest.deleteKeywords_(test_keywords),
            None,
        )


def test_set_keywords_creates_keywords(photo: photokit.PhotoAsset):
    keywords = [f"{PREFIX}a", f"{PREFIX}b"]
    photo.keywords = keywords
    assert sorted(photo.keywords) == sorted(keywords)


def test_set_keywords_replaces(photo: photokit.PhotoAsset):
    photo.keywords = [f"{PREFIX}a", f"{PREFIX}b"]
    photo.keywords = [f"{PREFIX}b", f"{PREFIX}c"]
    assert sorted(photo.keywords) == [f"{PREFIX}b", f"{PREFIX}c"]


def test_set_keywords_duplicates(photo: photokit.PhotoAsset):
    photo.keywords = [f"{PREFIX}a", f"{PREFIX}a", ""]
    assert photo.keywords == [f"{PREFIX}a"]


@pytest.mark.parametrize("clear_value", [None, []])
def test_clear_keywords(photo: photokit.PhotoAsset, clear_value):
    photo.keywords = [f"{PREFIX}a"]
    assert photo.keywords
    photo.keywords = clear_value
    assert photo.keywords == []


def test_set_keywords_unicode_normalization(
    library: photokit.PhotoLibrary, photo: photokit.PhotoAsset
):
    """A keyword that differs only in normalization reuses the existing keyword"""
    photo.keywords = [NFC]
    assert photo.keywords == [NFC]
    photo.keywords = [NFD]
    assert photo.keywords == [NFC]
    assert NFD not in library._photosdb.get_keyword_titles()


def test_set_keywords_str_raises(photo: photokit.PhotoAsset):
    with pytest.raises(TypeError):
        photo.keywords = f"{PREFIX}a"
