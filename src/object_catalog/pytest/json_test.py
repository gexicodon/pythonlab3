from datetime import date

from src.object_catalog.models import MediaItem, VideoItem, AudioItem, MediaCatalog
from src.object_catalog.errors import CorruptedFileError, UnsupportedFormatError
import json
import pytest

def test_json_round_trip(tmp_path):
    catalog = MediaCatalog()
    audio = AudioItem(category='Rock', name="The fight song", date=date(2001, 2, 2), id="kms", source="Internet", artist="Marilyn Manson", album="The fight song", duration_seconds=173)
    item = MediaItem(id="b_id", name="First", category="Books", date=date(2020, 1, 1), source="Internet")
    video = VideoItem(category='cats', date=date(2020, 1, 1), id="cat1", name="cat1", source="Internet", duration_seconds=67, resolution="1920x1080")
    catalog.add(audio)
    catalog.add(item)
    catalog.add(video)

    file_path = tmp_path / "catalog.json"
    catalog.save_to_json(str(file_path))

    raw_data = json.loads(file_path.read_text(encoding="utf-8"))
    assert "format_version" in raw_data

    loaded_catalog = MediaCatalog()
    loaded_catalog.load_from_json(str(file_path))

    assert len(loaded_catalog) == 3
    assert list(loaded_catalog) == [audio, item, video]
    assert type(loaded_catalog.get("kms")) is AudioItem
    assert type(loaded_catalog.get("b_id")) is MediaItem
    assert type(loaded_catalog.get("cat1")) is VideoItem

def test_load_corrupted_syntax_json(tmp_path):
    bad_file = tmp_path / "bad.json"
    bad_file.write_text('{"format_version": "1", "items": [', encoding="utf-8")
    catalog = MediaCatalog()
    with pytest.raises(CorruptedFileError, match="Failed to read JSON"):
        catalog.load_from_json(str(bad_file))

def test_load_corrupted_version_json_file(tmp_path):
    bad_file = tmp_path / "bad.json"
    bad_file.write_text(
        '''{
    "format_version": 67,
    "items": [
        {
            "id": "dsfhkjhkjdfs",
            "name": "dfsjfldjk",
            "category": "jdfljkd",
            "date": "2020-01-01",
            "source": "fdshjklfdshlkj",
            "duration_seconds": 67,
            "artist": null,
            "album": null,
            "type": "AudioItem"
        }
    ]
}''',encoding="utf-8")

    catalog = MediaCatalog()
    with pytest.raises(UnsupportedFormatError, match="Unsupported format version"):
        catalog.load_from_json(str(bad_file))

