ALIASES = {"WARN": "WARNING", "ERR": "ERROR", "FATAL": "CRITICAL"}


# Volontairement absent des exercices, voir MIGRATION.md#a-ne-pas-migrer
def normalize_level(level: str) -> str:
    """Uniformise un niveau de log (`warn` devient `WARNING`)."""
    level = level.upper()
    return ALIASES.get(level, level)
