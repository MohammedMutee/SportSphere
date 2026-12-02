class ApiError(Exception):
    """Raise anywhere in services; the app turns it into a JSON error response."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status
