class ProcurementError(Exception):
    """Base exception for procurement application failures."""


class ConfigurationError(ProcurementError):
    """Raised when required application configuration is missing."""


class DatabaseError(ProcurementError):
    """Raised when SQL Server access fails."""


class AuthorizationError(ProcurementError):
    """Raised when a user cannot perform the requested operation."""


class ValidationError(ProcurementError):
    """Raised when procurement data violates business rules."""
