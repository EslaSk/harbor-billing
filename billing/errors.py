"""Exceptions raised by the billing module.

Separate classes let callers (and tests) tell *why* something was refused.
"""


class BillingError(Exception):
    """Base class for every error this module raises."""


class ValidationError(BillingError):
    """Input is invalid (bad minutes, empty description, bad discount, ...)."""


class InvoiceStateError(BillingError):
    """The action is not allowed in the invoice's current state."""


class AlreadyBilledError(BillingError):
    """The entry (or flat fee) is already on another active invoice."""
