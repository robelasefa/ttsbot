import re
from typing import Dict, Pattern

# Chat IDs
ADMIN_CHAT_IDS = (
    5347094985,  # Robel
    # 779154076,  # Habtamu
)
ERROR_CHANNEL_CHAT_ID = -1002005786171
JOB_POST_CHANNEL_CHAT_ID = -1001739930150
JOB_POST_CHANNEL_USERNAME = "temaribet_tutoring"
SUPPORT_GROUP_USERNAME = "temaribet_support"

# Defaults
FIELD_NOT_PROVIDED = "---"

# Regexes and patterns
JOB_POST_PATTERN = r"Job Opportunity"
FIELD_VALIDATORS: Dict[str, Pattern] = {
    "full_name": r"^([A-Za-z]+) ([A-Za-z]+)$",
    "gender": "^(Male|Female)$",
    "date_of_birth": r"\d{4}-\d{2}-\d{2}",
    "phone_1": r"^\+251\d{9}$",
    "phone_2": r"^(?:\+251\d{9}|" + FIELD_NOT_PROVIDED + r")$",
    "email": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
    "tutoring_locations": r"^[\w\s-]+(?:\s*,\s*[\w\s-]+)*$",
    "acadamic_status": "^(College Student|Teacher|Graduate|Postgraduate)$",
    "cgpa": r"^(?:[1-3](?:\.[0-9]{1,2})?|4(?:\.0{1,2})?)$",
    "tutoring_grade_levels": re.compile(r"(KG|\d+)(?:,\s*(KG|\d+))*", re.IGNORECASE),
    "tutoring_subjects": r"^[\w\s-]+(?:\s*,\s*[\w\s-]+)*$",
    "emergency_contact_info": r"^([A-Za-z]+) ([A-Za-z]+) \| ([a-zA-Z]+) \| (\+251\d{9})$",
}

# Rules
SUPPORT_GROUP_RULES = [
    "<b>Welcome to the Temaribet Tutoring Services Support Group!</b>\n\nPlease take a moment to "
    "familiarize yourself with these guidelines for a smooth and helpful experience.",
    "<b>Support Requests</b>\n\nWhen seeking help or asking questions, please provide clear and "
    "detailed information about your issue or inquiry. This will help others assist you more "
    "effectively.",
    "<b>Professional Conduct</b>\n\nMaintain a professional and respectful tone in all "
    "interactions. Avoid offensive or discriminatory language. Be considerate and supportive to "
    "fellow members.",
    "<b>No Spamming!</b>\n\nRefrain from posting irrelevant or promotional content. This "
    "includes excessive self-promotion, advertising, or spamming links. Spamming will result in "
    "a <strong>BAN</strong>.",
    "<b>Agreement</b>\n\nBy clicking the button below, you agree to follow these rules and "
    "guidelines.",
]
