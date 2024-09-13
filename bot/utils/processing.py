import html
import re
from typing import Any, Dict, List, Optional, cast

from utils.shortcuts import truncate_str
from utils.validations import format_field_name


def split_list_field(  # pylint: disable=inconsistent-return-statements
    tutor_data: Dict[str, Any] = None, field_name: str = None, field_value: str = None
) -> Optional[List[str]]:
    """
    Splits and normalizes a list-valued field in a dictionary containing tutor data, with
    duplicate handling.
    """
    if field_name not in tutor_data:
        return

    value_str = field_value if field_value else cast(str, tutor_data[field_name])

    if field_name == "tutoringGradeLevels":
        value_list = [
            int(level) if level.isdigit() else 0 for level in re.split(r",\s*", value_str.strip())
        ]
    else:
        value_list = re.split(r",\s*", value_str.strip())

    if field_value:
        return list(set(value_list))
    tutor_data[field_name] = list(set(value_list))


def join_list_field(  # pylint: disable=inconsistent-return-statements
    tutor_data: Dict[str, Any] = None, field_name: str = None, field_value: List[str] = None
) -> Optional[str]:
    """
    Joins the elements of a list-valued field in a dictionary containing tutor data with a comma
    and space.
    """
    if field_name not in tutor_data:
        return

    value_list = field_value if field_value else tutor_data.get(field_name)

    if field_name == "tutoringGradeLevels":
        # If strings, handle mapping for tutoringGradeLevels only
        processed_list = [str(val) if val != 0 else "KG" for val in value_list]
    else:
        # No mapping for other fields
        processed_list = value_list

    if field_value:
        return ", ".join(processed_list)
    tutor_data[field_name] = ", ".join(processed_list)


def format_tutor_data(tutor_data: Dict[str, Any]) -> str:
    """Formats a dictionary containing tutor data into a user-friendly string."""
    escaped_dict = {}
    for key, value in tutor_data.items():
        if isinstance(value, str):
            escaped_dict[key] = html.escape(value)
        else:
            escaped_dict[key] = value
    escaped_dict["essay"] = truncate_str(escaped_dict["essay"], 30)

    facts = []
    for key, value in escaped_dict.items():
        if isinstance(value, (str, int, float)):
            facts.append(f"• <b>{format_field_name(key)}</b>: {value}")

    return "\n\n".join(facts)
