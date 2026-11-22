"""Domain-specific errors surfaced by the file-processing engine."""


class FileEngineError(Exception):
    """Base class for expected processing failures."""


class UnsupportedFileTypeError(FileEngineError):
    """Raised when no registered reader supports the input extension."""


class InvalidInputError(FileEngineError):
    """Raised when the supplied path or file content is invalid."""


class ExportError(FileEngineError):
    """Raised when standard output cannot be written."""
