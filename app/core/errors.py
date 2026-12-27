class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message

def not_found(kind="Order"):
    return AppError(404, "NOT_FOUND", f"{kind} not found")

def forbidden():
    return AppError(403, "FORBIDDEN", "Insufficient role or ownership")
