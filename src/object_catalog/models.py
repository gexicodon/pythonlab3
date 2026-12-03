import hashlib
import json
from dataclasses import MISSING, asdict, dataclass, field, fields
from datetime import date
from re import fullmatch
from typing import ClassVar

from src.object_catalog.errors import (
    CorruptedFileError,
    DuplicateError,
    InvalidItemError,
    ItemNotFoundError,
    ObjectCatalogError,
    UnsupportedFormatError,
)
from src.object_catalog.utils import time_format


@dataclass(frozen=True)
class MediaItem:
    id: str
    name: str
    category: str
    date: date
    source: str

    @staticmethod
    def str_validate(value: str, field_name: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise InvalidItemError(f"{field_name} must be a non-empty string")

    @staticmethod
    def int_validate(value: int, field_name: str) -> None:
        if not isinstance(value, int) or isinstance(value, bool):
            raise InvalidItemError(f"{field_name} must be an integer")

    def __post_init__(self):
        self.str_validate(value=self.id, field_name="ID")
        self.str_validate(value=self.name, field_name="Name")
        self.str_validate(value=self.category, field_name="Category")
        self.str_validate(value=self.source, field_name="Source")

        if not isinstance(self.date, date):
            raise InvalidItemError("Date must be a datetime.date instance")

    def __str__(self) -> str:
        return f"| ID: {self.id} | Name: {self.name} | Category: {self.category} | Source: {self.source} | Date: {self.date} |"


@dataclass(frozen=True)
class VideoItem(MediaItem):
    duration_seconds: int
    resolution: str

    def __post_init__(self):
        super().__post_init__()

        self.int_validate(value=self.duration_seconds, field_name="Duration")

        if self.duration_seconds < 0:
            raise InvalidItemError("Duration must be a not negative integer")

        if not isinstance(self.resolution, str) or fullmatch(r"[1-9][0-9]*[xX][1-9][0-9]*", self.resolution) is None:
            raise InvalidItemError("Resolution must be a string like \"[WIDTH]x[HEIGHT]\"")

    def __str__(self) -> str:
        base_str = super().__str__()
        return f"{base_str} Duration: {time_format(self.duration_seconds)} | Resolution: {self.resolution} |"


@dataclass(frozen=True)
class AudioItem(MediaItem):
    duration_seconds: int
    artist: str | None = None
    album: str | None = None


    def __post_init__(self):
        super().__post_init__()

        self.int_validate(value=self.duration_seconds, field_name="Duration")

        if self.duration_seconds < 0:
            raise InvalidItemError("Duration must be a not negative integer")

        if self.artist is not None:
            self.str_validate(value=self.artist, field_name="Artist")

        if self.album is not None:
            self.str_validate(value=self.album, field_name="Album")

    def  __str__(self) -> str:
        base_str = super().__str__()
        parts = [base_str, f" Duration: {time_format(self.duration_seconds)} |"]

        if self.artist is not None:
            parts.append(f" Artist: {self.artist} |")

        if self.album is not None:
            parts.append(f" Album: {self.album} |")

        return "".join(parts)


@dataclass
class MediaCatalog:
    data: dict[str, MediaItem] = field(default_factory=dict)
    categories: dict[str, list[str]] = field(default_factory=dict)
    names: dict[str, list[str]] = field(default_factory=dict)

    ITEM_TYPES: ClassVar[dict[str, type[MediaItem]]] = {
        "MediaItem": MediaItem,
        "VideoItem": VideoItem,
        "AudioItem": AudioItem,
    }

    def __len__(self) -> int:
        return len(self.data)
    
    def __iter__(self):
        return iter(self.data.values())

    def __contains__(self, item_id: str) -> bool:
        return item_id in self.data

    @classmethod
    def get_json_schema(cls) -> dict:
        schema = {}

        for type_name, item_cls in cls.ITEM_TYPES.items():
            schema[type_name] = {}

            for f in fields(item_cls):
                schema[type_name][f.name] = {
                    "type": str(f.type),
                    "required": (
                            f.default is MISSING and f.default_factory is MISSING
                    ),
                }

        schema["serialization"] = {
            "date": "isoformat",
            "type": "class-name",
        }

        return schema

    @classmethod
    def get_format_version(cls) -> str:
        schema = json.dumps(
            cls.get_json_schema(),
            sort_keys=True,
            ensure_ascii=False
        )
        return hashlib.sha256(schema.encode("utf-8")).hexdigest()


    def add(self, item: MediaItem) -> None:
        if not isinstance(item, MediaItem):
            raise InvalidItemError("Trying to insert not a MediaObject in catalog")

        if self.__contains__(item.id):
            raise DuplicateError(f"Trying to insert object with existing id \"{item.id}\" in catalog")

        self.data[item.id] = item

        if item.category not in self.categories:
            self.categories[item.category] = []
        self.categories[item.category].append(item.id)

        if item.name.lower() not in self.names:
            self.names[item.name.lower()] = []
        self.names[item.name.lower()].append(item.id)

    def get(self, item_id: str) -> MediaItem:
        found = self.data.get(item_id)
        if found is None:
            raise ItemNotFoundError(f"Item with id \"{item_id}\" not found in catalog")
        else:
            return found

    def remove(self, item_id: str) -> None:
        if item_id not in self.data:
            raise ItemNotFoundError(f"Item with id \"{item_id}\" not found in catalog")

        item = self.data.pop(item_id)

        self.categories[item.category].remove(item.id)
        if not self.categories[item.category]:
            self.categories.pop(item.category)

        self.names[item.name.lower()].remove(item.id)
        if not self.names[item.name.lower()]:
            self.names.pop(item.name.lower())

    def find_by_category(self, category: str) -> list[MediaItem]:
        item_ids = self.categories.get(category, [])
        return [self.data[item_id] for item_id in item_ids]

    def find_by_name(self, name: str) -> list[MediaItem]:
        item_ids = self.names.get(name.lower(), [])
        return [self.data[item_id] for item_id in item_ids]

    def save_to_json(self, filepath:str) -> None:
        items_to_save = []
        for item in self.data.values():
            item_dict = asdict(item)
            item_dict["type"] = item.__class__.__name__
            item_dict["date"] = item.date.isoformat()
            items_to_save.append(item_dict)

        export_data = {
            "format_version": self.get_format_version(),
            "items": items_to_save,
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(export_data, f, ensure_ascii=False, indent=4)

    def load_from_json(self, filepath:str) -> None:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                export_data = json.load(f)
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as e:
            raise CorruptedFileError(f"Failed to read JSON from file: {e}") from e

        if not isinstance(export_data, dict):
            raise CorruptedFileError("Root of the catalog must be an object")

        if "format_version" not in export_data:
            raise CorruptedFileError("Missing format version in catalog")

        if "items" not in export_data:
            raise CorruptedFileError("Missing items in catalog")

        expected_version = self.get_format_version()
        version = export_data["format_version"]
        if not isinstance(version, str) or version != expected_version:
            raise UnsupportedFormatError(f"Unsupported format version: \"{version}\" (expected \"{expected_version}\")")

        raw_items = export_data["items"]
        if not isinstance(raw_items, list):
            raise CorruptedFileError(f"Expected a list of items, got {type(raw_items)}")

        catalog = MediaCatalog()

        for raw in raw_items:
            if not isinstance(raw, dict):
                raise CorruptedFileError("Each item in \"items\" must be a JSON object")

            raw_copy = dict(raw)

            if "type" not in raw_copy:
                raise CorruptedFileError("Missing \"type\" field")

            item_type = raw_copy.pop("type")

            if not isinstance(item_type, str):
                raise CorruptedFileError("Item type must be a string")

            item_cls = self.ITEM_TYPES.get(item_type)
            if item_cls is None:
                raise CorruptedFileError(f"Unknown item type: {item_type}")

            if "date" not in raw_copy or not isinstance(raw_copy["date"], str):
                raise CorruptedFileError("Missing or invalid \"date\" field")

            try:
                raw_copy["date"] = date.fromisoformat(raw_copy["date"])
                item = item_cls(**raw_copy)
                catalog.add(item)
            except (ValueError, TypeError, ObjectCatalogError) as e:
                raise CorruptedFileError(f"Invalid item data in JSON: {e}") from e

        self.data = catalog.data
        self.categories = catalog.categories
        self.names = catalog.names





