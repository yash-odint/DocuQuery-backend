class DocuQueryError(Exception):
    status_code: int = 500
    message: str

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)