import pytest

from datetime import date

from src.object_catalog.models import MediaItem, VideoItem, AudioItem, MediaCatalog
from src.object_catalog.errors import InvalidItemError, ItemNotFoundError, DuplicateError

def test_add_video_item():
    catalog = MediaCatalog()
    video = VideoItem(category='cats', date=date(2020, 1, 1), id="cat1", name="cat1", source="Internet", duration_seconds=67, resolution="1920x1080")
    catalog.add(video)
    assert len(catalog) == 1
    assert catalog.get("cat1") == video

def test_add_audio_item():
    catalog = MediaCatalog()
    audio = AudioItem(category='Rock', name="The fight song", date=date(2001, 2, 2), id="song1", source="Internet", artist="Marilyn Manson", album="The fight song", duration_seconds=173)
    catalog.add(audio)
    assert len(catalog) == 1
    assert catalog.get("song1") == audio

def test_add_media_item():
    catalog = MediaCatalog()
    item = MediaItem(category="Books", date=date(2020, 1, 1), id="book1", name="Book 1", source="Internet")
    catalog.add(item)
    assert len(catalog) == 1
    assert catalog.get("book1") == item

def test_add_not_a_media_item():
    with pytest.raises(InvalidItemError, match="not a MediaItem"):
        catalog = MediaCatalog()
        catalog.add(1)

def test_remove_media_item():
    catalog = MediaCatalog()
    item = MediaItem(category="Books", date=date(2020, 1, 1), id="book1", name="Book 1", source="Internet")
    catalog.add(item)
    assert len(catalog) == 1
    assert catalog.get("book1") == item
    with pytest.raises(ItemNotFoundError, match="not found"):
        catalog.remove("book1")
        catalog.get("book1")
        assert len(catalog) == 0

def test_remove_not_existing_media_item():
    catalog = MediaCatalog()
    with pytest.raises(ItemNotFoundError, match="not found"):
        catalog.remove("book1")

def test_duplicate_id():
    catalog = MediaCatalog()
    item = MediaItem(category="Books", date=date(2020, 1, 1), id="kms", name="Book 1", source="Internet")
    audio = AudioItem(category='Rock', name="The fight song", date=date(2001, 2, 2), id="kms", source="Internet", artist="Marilyn Manson", album="The fight song", duration_seconds=173)
    with pytest.raises(DuplicateError, match="existing id"):
        catalog.add(item)
        catalog.add(audio)

def test_search_by_category():
    catalog = MediaCatalog()
    audio1 = AudioItem(category='Rock', name="The fight song", date=date(2001, 2, 2), id="kms", source="Internet", artist="Marilyn Manson", album="The fight song", duration_seconds=173)
    audio2 = AudioItem(category='Rock', name="I don't wanna be me", date=date(2001, 2, 2), id="typeonegative", source="Internet", artist="Type-o-negative", album="Life is killing me", duration_seconds=173)
    audio3 = AudioItem(category='Rap', name="God", date=date(2001, 2, 2), id="edward", source="Internet", artist="Edward Skeletrix", album="I'm a monster", duration_seconds=173)
    catalog.add(audio1)
    catalog.add(audio2)
    catalog.add(audio3)
    found_rock = catalog.find_by_category(category='Rock')
    assert len(found_rock) == 2
    assert found_rock[0].name == "The fight song"
    assert found_rock[1].name == "I don't wanna be me"

def test_search_by_name():
    catalog = MediaCatalog()
    audio1 = AudioItem(category='Rock', name="The fight song", date=date(2001, 2, 2), id="kms", source="Internet", artist="Marilyn Manson", album="The fight song", duration_seconds=173)
    audio2 = AudioItem(category='Rock', name="I don't wanna be me", date=date(2001, 2, 2), id="typeonegative", source="Internet", artist="Type-o-negative", album="Life is killing me", duration_seconds=173)
    audio3 = AudioItem(category='Rap', name="The fight song", date=date(2001, 2, 2), id="edward", source="Internet", artist="Edward Skeletrix", album="I'm a monster", duration_seconds=173)
    catalog.add(audio1)
    catalog.add(audio2)
    catalog.add(audio3)
    found_songs = catalog.find_by_name("The fight song")
    assert len(found_songs) == 2
    assert found_songs[0].name == "The fight song"
    assert found_songs[1].name == "The fight song"

def test_iter():
    catalog = MediaCatalog()
    item1 = MediaItem(id="b_id", name="First", category="Books", date=date(2020, 1, 1), source="Internet")
    item2 = MediaItem(id="a_id", name="Second", category="Books", date=date(2020, 1, 2), source="Internet")
    item3 = MediaItem(id="m_id", name="Third", category="Books", date=date(2020, 1, 3), source="Internet")
    catalog.add(item1)
    catalog.add(item2)
    catalog.add(item3)

    assert list(catalog) == [item1, item2, item3]

    catalog.remove("a_id")
    assert list(catalog) == [item1, item3]