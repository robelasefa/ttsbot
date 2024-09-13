from typing import Any, Dict, List

from utils.constants import FIELD_NOT_PROVIDED
from utils.database import get_tutor


async def load_tutor(value: Any, field: str = "tutorId") -> Dict[str, Any]:
    """
    Loads tutor data from the database and performs data transformations
    to make it more convenient to work with.
    """
    tutor = await get_tutor(value, field)

    # Transform data for a more convenient format
    full_name = f"{tutor['firstName']} {tutor['lastName']}"
    phone_1, phone_2 = tutor["phones"]
    phone_2 = phone_2 or FIELD_NOT_PROVIDED
    dormitory = tutor["dormitory"] or FIELD_NOT_PROVIDED
    tutoring_locations = ", ".join(tutor["tutoringLocations"])
    tutoring_grade_levels = ", ".join(tutor["tutoringGradeLevels"])
    tutoring_subjects = ", ".join(tutor["tutoringSubjects"])
    emergency_contact_info = (
        f"{tutor['emergencyContactInfo']['firstName']} "
        f"{tutor['emergencyContactInfo']['lastName']} | "
        f"{tutor['emergencyContactInfo']['relation']} | "
        f"{tutor['emergencyContactInfo']['phone']}"
    )

    # Create a dict with transformed data
    transformed_data = {
        "full_name": full_name,
        "phone_1": phone_1,
        "phone_2": phone_2,
        "dormitory": dormitory,
        "tutoring_locations": tutoring_locations,
        "tutoring_grade_levels": tutoring_grade_levels,
        "tutoring_subjects": tutoring_subjects,
        "emergency_contact_information": emergency_contact_info,
    }

    # Prepare a dict with potentially useful original data points
    original_data = {
        "tutor_id": tutor["tutorId"],
        "username": tutor["username"],
        "email": tutor["email"],
        "gender": tutor["gender"],
        "date_of_birth": tutor["dateOfBirth"],
        "location": tutor["location"],
        "acadamic_status": tutor["acadamicStatus"],
        "cgpa": tutor["cgpa"],
        "field_of_study": tutor["fieldOfStudy"],
        "college": tutor["college"],
        "essay": tutor["essay"],
        "created_at": tutor["createdAt"],
        "updated_at": tutor["updatedAt"],
        "job_notifications_sent": tutor["jobNotificationsSent"],
        "notification_preferences": tutor["notificationPreferences"],
    }

    return {**transformed_data, **original_data}


def get_editable_fields() -> List[str]:
    """Returns a list of field names that a user can edit in their profile."""
    return [
        "full_name",
        "phone_1",
        "phone_2",
        "email",
        "gender",
        "date_of_birth",
        "location",
        "dormitory",
        "tutoring_locations",
        "acadamic_status",
        "cgpa",
        "field_of_study",
        "college",
        "tutoring_grade_levels",
        "tutoring_subjects",
        "emergency_contact_information",
        "essay",
    ]
