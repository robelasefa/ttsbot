import re
from typing import Dict, Pattern


# Bot data
BOT_DESCRIPTION_TEXT = (
    "Description"
)
BOT_ABOUT_TEXT = (
    "About"
)

# Chat IDs
ADMIN_USER_CHAT_IDS = (
    5347094985, # Robel
    779154076, # Habtamu
)
ERROR_CHANNEL_CHAT_ID = -1002005786171
TUTORS_GROUP_USERNAME = "temaribet_tutors"
TUTORS_GROUP_CHAT_ID = "@" + TUTORS_GROUP_USERNAME
SUPPORT_GROUP_USERNAME = "temaribet_support"
SUPPORT_GROUP_CHAT_ID = "@" + SUPPORT_GROUP_USERNAME
JOB_POST_CHANNEL_CHAT_ID = -1001739930150
COORDINATOR_CHAT_IDS = (
    1451096467, # Mintu
)

# Regexes and patterns
JOB_POST_START = "Job Opportunity"
FIELD_VALIDATORS: Dict[str, Pattern] = {
    "name": r"^([A-Za-z]+) ([A-Za-z]+)$",
    "gender": "^(Male|Female)$",
    "dob": r"\d{4}-\d{2}-\d{2}",
    "phone": r"^\+251\d{9}$",
    "email": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
    "tutoring_locations": r"^[\w\s-]+(?:, [\w\s-]+)*$",
    "acadamic_status": "^(College Student|Teacher|Graduate|Postgraduate)$",
    "cgpa": r"^(?:[1-3](?:\.[0-9]{1,2})?|4(?:\.0{1,2})?)$",
    "tutoring_grade_levels": re.compile(r"^(KG(?:-\d+)?|\d+-\d+)(?:, ?(KG(?:-\d+)?|\d+-\d+))*$", re.IGNORECASE),
    "tutoring_subjects": r"^[\w\s-]+(?:, [\w\s-]+)*$",
    "emergency_contact_info": r"^([A-Za-z]+) ([A-Za-z]+) \| ([a-zA-Z]+) \| (\+251\d{9})$",
}