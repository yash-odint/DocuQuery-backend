"""Domain exceptions. Each carries its HTTP status; one handler in main.py translates them."""


class DocuQueryError(Exception):
    status_code: int = 500

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class UnsupportedFileTypeError(DocuQueryError):
    status_code = 415


class FileTooLargeError(DocuQueryError):
    status_code = 413


class DocumentParseError(DocuQueryError):
    """The file is of a supported type but could not be read."""

    status_code = 422


class EmptyDocumentError(DocuQueryError):
    """The file was read but contains no extractable text (e.g. a scanned PDF)."""

    status_code = 422


class SessionNotFoundError(DocuQueryError):
    """Missing, unknown, or expired session token."""

    status_code = 401


class DocumentNotFoundError(DocuQueryError):
    status_code = 404
