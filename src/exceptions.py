class FoundationError(Exception):
    """Base exception for FoundationControl."""
    pass

class RecoverableError(FoundationError):
    """Error that can be recovered from via retry or action."""
    pass

class WindowLostError(RecoverableError):
    """The game window was lost or can't be found."""
    pass

class TransientOCRFailureError(RecoverableError):
    """OCR failed temporarily."""
    pass

class ProcessUnresponsiveError(RecoverableError):
    """The game process is not responding."""
    pass

class UnexpectedPopUpError(RecoverableError):
    """An unexpected window/popup appeared."""
    pass

class ConnectionError(RecoverableError):
    """Connection issues detected."""
    pass

class SheetsError(RecoverableError):
    """Errors related to Google Sheets."""
    pass

class FatalError(FoundationError):
    """Error that requires manual intervention."""
    pass

class ConfigurationError(FatalError):
    """Invalid configuration."""
    pass

class InvalidCredentialsError(FatalError):
    """Invalid credentials provided."""
    pass

class PermanentProcessCrashError(FatalError):
    """The game process crashed and won't restart."""
    pass
