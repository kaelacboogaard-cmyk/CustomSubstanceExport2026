from .validators import validate
from .exceptions import ValidationError

class exceptions:
    ValidationError = ValidationError

__all__ = ["validate", "exceptions"]