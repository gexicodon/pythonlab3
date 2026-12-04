from dataclasses import FrozenInstanceError
from datetime import date

from src.object_catalog.errors import ObjectCatalogError
from src.object_catalog.models import AudioItem, MediaCatalog, MediaItem, VideoItem


def print_catalog(catalog: MediaCatalog) -> None:
    for item in catalog:
        print(item.__str__())

def main() -> None:
    catalog = MediaCatalog()
    print("=== Demonstration of catalog ===")
    while True:
        choice = input("1 - Print catalog\n2 - Add item to catalog\n3 - Delete item from catalog\n4 - Get item by ID\n5 - Find items by category\n6 - Find items by name\n7 - export catalog to JSON\n8 - import catalog from JSON\n9 - undo last operation\n0 - exit\nYour choice:")
        try:
            match int(choice):
                case 1:
                    print_catalog(catalog)
                case 2:
                    type_of_media = input("Please enter your type of media\n1 - Audio\n2 - Video\n3 - Other\nYour choice:")
                    match int(type_of_media):
                        case 1:
                            artist = input("Artist (or press Enter to skip): ").strip() or None
                            album = input("Album (or press Enter to skip): ").strip() or None
                            catalog.add(AudioItem(category=input("Please enter category of audio:"), name=input("Please enter name of audio:"), date=date.fromisoformat(input("Please enter date of audio in YYYY-MM-DD format:")), duration_seconds=int(input("Please enter duration of audio in seconds:")), id=input("Please enter an ID of audio:"), source=input("Please input a source of your audio:"), artist=artist, album=album))
                        case 2:
                            catalog.add(VideoItem(category=input("Please enter category of video:"),name=input("Please enter name of video:"), date=date.fromisoformat(input("Please enter date of video in YYYY-MM-DD format:")), duration_seconds=int(input("Please enter duration of video in seconds:")), id=input("Please enter an ID of video:"), source=input("Please input a source of your video:"), resolution=input("Please enter resolution of your video in format [WIDTH]x[HEIGHT]:")))
                        case 3:
                            catalog.add(MediaItem(category=input("Please enter category of media:"), name=input("Please enter name of media:"), date=date.fromisoformat(input("Please enter date of media in YYYY-MM-DD format:")), id=input("Please enter an ID of media:"), source=input("Please input a source of your media:")))
                    print("Item successfully added!")
                case 3:
                    item_id = input("Input ID to delete:")
                    catalog.remove(item_id)
                    print("Item successfully removed!")
                case 4:
                    item_id = input("Input ID to find:")
                    result = catalog.get(item_id)
                    print(result.__str__())
                case 5:
                    category = input("Enter your category:")
                    items = catalog.find_by_category(category)
                    print("\n".join(str(i) for i in items) if items else "Nothing found.")
                case 6:
                    name = input("Enter your name:")
                    items = catalog.find_by_name(name)
                    print("\n".join(str(i) for i in items) if items else "Nothing found.")

                case 7:
                    catalog.save_to_json(input("Please enter path to save a JSON file:"))

                case 8:
                    catalog.load_from_json(input("Please input the filepath of JSON file:"))
                    print(f"(Current version of JSON contract: {catalog.get_format_version()})")

                case 9:
                    catalog.undo()

                case 0:
                    print("Goodbye!")
                    break

                case _:
                    print("Invalid input")

        except (ValueError, ObjectCatalogError, FileNotFoundError, FrozenInstanceError) as e:
                    print(f"{e.__class__.__name__}: {e}")

if __name__ == "__main__":
    main()