from typing import Pattern, Union

from utils.constants import FIELD_VALIDATORS


def get_validator_pattern(field: str) -> Union[Pattern, str]:
    """
    Retrieves the regex pattern associated with the `field`, resolving any aliases if present.
    """
    if field in FIELD_VALIDATORS:
        return FIELD_VALIDATORS[field]

    field_aliases = {"emergency_contact_information": "emergency_contact_info"}
    if field in field_aliases:
        return field_aliases[field]
    return ".*"


def format_field_name(field: str) -> str:
    """Formats a field name for display."""
    lowercase_words = {"of"}
    uppercase_words = {"id", "cgpa", "sms"}

    return " ".join(
        (
            word.upper()
            if word in uppercase_words
            else (word.lower() if word in lowercase_words else word.title())
        )
        for word in field.replace("_", " ").split()
    )
