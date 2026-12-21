class ProcurementError(Exception):
    """Base exception for procurement application failures."""


class ConfigurationError(ProcurementError):
    """Raised when required application configuration is missing."""


class DatabaseError(ProcurementError):
    """Raised when SQL Server access fails."""
