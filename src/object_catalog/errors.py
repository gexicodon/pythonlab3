class ObjectCatalogError(Exception):
    pass

class InvalidItemError(ObjectCatalogError):
    pass

class DuplicateError(ObjectCatalogError):
    pass

class ItemNotFoundError(ObjectCatalogError):
    pass

class CorruptedFileError(ObjectCatalogError):
    pass

class UnsupportedFormatError(ObjectCatalogError):
    pass

class UndoError(ObjectCatalogError):
    pass