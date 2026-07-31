class ScriptSenseError(Exception):
    def __init__(self, message: str, code: str, status_code: int = 400, detail: str = None):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.detail = detail or message
