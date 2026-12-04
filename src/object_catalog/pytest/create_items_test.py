from datetime import date

import pytest

from src.object_catalog.errors import InvalidItemError
from src.object_catalog.models import AudioItem, MediaItem, VideoItem


def test_create_valid_media():
    item = MediaItem(category="Books", date=date(2020, 1,1), id="book1", name="Book 1", source="Internet")
    assert item.id == "book1"

@pytest.mark.parametrize(
    ("kwargs", "match_text"),
    [
        (
            {"category": "Books", "date": "2026-04-12", "id": "book1", "name": "Book 1", "source": "Internet"},
            "Date",
        ),
        (
            {"category": 67, "date": date(2020, 1, 1), "id": "book1", "name": "Book 1", "source": "Internet"},
            "Category",
        ),
        (
            {"category": "Books", "date": date(2020, 1, 1), "id": 52, "name": "Book 1", "source": "Internet"},
            "ID",
        ),
        (
            {"category": "Books", "date": date(2020, 1, 1), "id": "book1", "name": 567, "source": "Internet"},
            "Name",
        ),
        (
            {"category": "Books", "date": date(2020, 1, 1), "id": "book1", "name": "Book 1", "source": 123},
            "Source",
        ),
    ],
)
def test_create_invalid_media_types(kwargs, match_text):
    with pytest.raises(InvalidItemError, match=match_text):
        MediaItem(**kwargs)

def test_create_valid_audio():
    audio = AudioItem(category='Rock', name="The fight song", date=date(2001, 2, 2), id="song1", source="Internet", artist="Marilyn Manson", album="The fight song", duration_seconds=173)
    assert audio.id == "song1"

@pytest.mark.parametrize(
    ("kwargs", "match_text"),
    [
        (
            {"category": "Rock", "date": date(2001, 2, 2), "id": "song1", "name": "song 1", "source": "Internet", "duration_seconds": "string"},
            "Duration",
        ),
        (
            {"category": "Rock", "date": date(2020, 1, 1), "id": "song1", "name": "song 1", "source": "Internet", "duration_seconds": 50, "album": 1, "artist": "someone"},
            "Album",
        ),
        (
                {"category": "Rock", "date": date(2020, 1, 1), "id": "song1", "name": "song 1", "source": "Internet",
                 "duration_seconds": 50, "artist": 1, "album":"album"},
                "Artist",
        ),
    ])
def test_create_invalid_audio_types(kwargs, match_text):
    with pytest.raises(InvalidItemError, match=match_text):
        AudioItem(**kwargs)

def test_create_valid_video():
    video = VideoItem(category='cats', date=date(2020, 1, 1), id="cat1", name="cat1", source="Internet", duration_seconds=67, resolution="1920x1080")
    assert video.id == "cat1"

@pytest.mark.parametrize(
    ("kwargs", "match_text"),
    [
        (
            {"category": "cats", "date": date(2020, 1, 1), "id": "cat1", "name": "cat1", "source": "Internet", "duration_seconds": "string", "resolution": "1920x1080"},
            "Duration",
        ),
        (
                {"category": "cats", "date": date(2020, 1, 1), "id": "cat1", "name": "cat1", "source": "Internet",
                 "duration_seconds": 67, "resolution": "1920x"},
                "Resolution",
        ),
    ]
)
def test_create_invalid_video_formats(kwargs, match_text):
    with pytest.raises(InvalidItemError, match=match_text):
        VideoItem(**kwargs)