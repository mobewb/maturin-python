class LogParseError(ValueError):
    """La ligne ne respecte pas le format de log attendu."""


class NotMigratedError(RuntimeError):
    """Le backend Rust est exigé, mais cet élément n'existe pas encore dans `loglens._native`."""
