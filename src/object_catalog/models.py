import json
from collections.abc import Callable
from dataclasses import MISSING, asdict, dataclass, field, fields
from datetime import date
from json import JSONDecodeError
from re import fullmatch
from typing import ClassVar
from pathlib import Path


HISTORY_DIR = Path(__file__).resolve().parent.parent / "object_catalog/.catalog_history"
HISTORY_FILE = HISTORY_DIR / "contract_history.json"

from src.object_catalog.errors import (
    CorruptedFileError,
    DuplicateError,
    InvalidItemError,
    ItemNotFoundError,
    ObjectCatalogError,
    UndoError,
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
    last_undo: Callable[[], None] | None = field(default=None)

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
    def get_contract_scheme(cls) -> dict[str, dict[str, str]]:
        scheme: dict[str, dict[str, str]] = {}
        for type_name, item_cls in cls.ITEM_TYPES.items():
            scheme[type_name] = {f.name: str(f.type) for f in fields(item_cls)}

        return scheme

    @classmethod
    def migrate_prev_to_curr(cls, data: dict, prev_version: str, target_version: str) -> None:
        if not isinstance(data.get("items"), list):
            raise CorruptedFileError(f"Expected a list of items, got {type(data.get('items'))}")

        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                contract_history = json.load(f)
        except (FileNotFoundError, JSONDecodeError) as e:
            raise UnsupportedFormatError("Contract history not found for migration") from e

        schemes_by_ver = {str(revision["version"]): revision["scheme"] for revision in contract_history}
        if prev_version not in schemes_by_ver or target_version not in schemes_by_ver:
            raise UnsupportedFormatError(f"Missing schema definition for migration {prev_version} -> {target_version}")

        prev_scheme = schemes_by_ver[prev_version]
        target_scheme = schemes_by_ver[target_version]

        migrated_items = []
        for raw_item in data["items"]:
            if not isinstance(raw_item, dict) or "type" not in raw_item:
                raise CorruptedFileError("Invalid item structure during migration")

            item_copy = dict(raw_item)
            item_type = item_copy["type"]

            if item_type not in cls.ITEM_TYPES or item_type not in target_scheme:
                raise UnsupportedFormatError(f"Unknown item type \"{item_type}\" in target version")

            item_cls = cls.ITEM_TYPES[item_type]
            cls_fields = {f.name: f for f in fields(item_cls)}

            old_fields = set(prev_scheme.get(item_type, {}).keys())
            new_fields = set(target_scheme[item_type].keys())

            for removed_field in old_fields - new_fields:
                item_copy.pop(removed_field, None)

            for added_field in new_fields - old_fields:
                if added_field in item_copy:
                    continue
                f_obj = cls_fields[added_field]
                if f_obj.default is not MISSING:
                    item_copy[added_field] = f_obj.default
                elif f_obj.default_factory is not MISSING:
                    item_copy[added_field] = f_obj.default_factory()
                else:
                    raise UnsupportedFormatError(
                        f"Cannot auto-migrate {item_type}: new field \"{added_field}\" has no default value"
                    )

            migrated_items.append(item_copy)

        data["format_version"] = target_version
        data["items"] = migrated_items


    @classmethod
    def get_format_version(cls) -> str:
        current_scheme = cls.get_contract_scheme()
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                contract_history = json.load(f)
        except (FileNotFoundError, JSONDecodeError):
            contract_history = []

        if contract_history:
            last_entry = contract_history[-1]
            if last_entry.get('scheme') == current_scheme:
                return str(last_entry["version"])

            current_version = int(last_entry["version"]) + 1
        else:
            current_version = 1

        payload = {
            "version": str(current_version),
            "scheme": current_scheme,
        }
        contract_history.append(payload)

        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(contract_history, f, ensure_ascii=False, indent=4)

        return str(current_version)


    def add(self, item: MediaItem) -> None:
        if not isinstance(item, MediaItem):
            raise InvalidItemError("Trying to insert not a MediaItem in catalog")

        if self.__contains__(item.id):
            raise DuplicateError(f"Trying to insert object with existing id \"{item.id}\" in catalog")

        self.insert(item)

        self.last_undo = lambda: self.delete(item.id)

    def undo(self) -> None:
        if self.last_undo is None:
            raise UndoError("Nothing to undo!")

        action = self.last_undo
        self.last_undo = None
        action()

    def get(self, item_id: str) -> MediaItem:
        found = self.data.get(item_id)
        if found is None:
            raise ItemNotFoundError(f"Item with id \"{item_id}\" not found in catalog")
        else:
            return found

    def remove(self, item_id: str) -> None:
        if item_id not in self.data:
            raise ItemNotFoundError(f"Item with id \"{item_id}\" not found in catalog")

        removed_item = self.delete(item_id)

        self.last_undo = lambda: self.insert(removed_item)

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
        if not isinstance(version, str):
            raise UnsupportedFormatError(f"Unsupported format version: \"{version}\" (expected \"{expected_version}\")")

        if version != expected_version:
            if version.isdigit() and expected_version.isdigit():
                self.migrate_prev_to_curr(data=export_data, prev_version=version, target_version=expected_version)
            else:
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

    def insert(self, item: MediaItem) -> None:
        self.data[item.id] = item
        self.categories.setdefault(item.category, []).append(item.id)
        self.names.setdefault(item.name.lower(), []).append(item.id)

    def delete(self, item_id: str) -> MediaItem:
        item = self.data.pop(item_id)

        self.categories[item.category].remove(item.id)
        if not self.categories[item.category]:
            self.categories.pop(item.category)

        self.names[item.name.lower()].remove(item.id)
        if not self.names[item.name.lower()]:
            self.names.pop(item.name.lower())

        return item


