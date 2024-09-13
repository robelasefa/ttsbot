import logging
import datetime
from typing import Any, Dict, List, Optional, Union

from clients.mongodb import connect_to_db
from config import MONGODB_DATABASE, MONGODB_COLLECTION

client = connect_to_db()
db = client[MONGODB_DATABASE]
col = db[MONGODB_COLLECTION]

logger = logging.getLogger(__name__)


async def get_tutor(value: Any, field: str = "tutorId") -> Optional[Dict[str, Any]]:
    """Retrieves tutor data from the database based on a given field."""
    try:
        tutor = await col.find_one({field: value})
        return tutor
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.error("Error retrieving tutor with %s: %s.\nException: %s", field, value, exc)
        return None


async def get_all_tutors() -> List[Dict[str, Any]]:
    """Retrieves all tutors' data from the database collection."""
    try:
        tutors = await col.find().to_list(length=None)
        if not tutors:
            logger.warning("No tutors found in the database.")
        return tutors
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.error("Error fetching tutors from the database.\nException: %s", exc)
        return []


async def register_tutor(tutor: Dict[str, Any]) -> None:
    """Registers a tutor in the database using the tutor's data."""
    new_tutor = {
        "tutorId": tutor["tutor_id"],
        "firstName": tutor["first_name"],
        "lastName": tutor["last_name"],
        "username": tutor["username"],
        "phones": tutor["phones"],
        "email": tutor["email"],
        "gender": tutor["gender"],
        "dateOfBirth": tutor["date_of_birth"],
        "location": tutor["location"],
        "dormitory": tutor["dormitory"],
        "tutoringLocations": tutor["tutoring_locations"],
        "acadamicStatus": tutor["acadamic_status"],
        "cgpa": tutor["cgpa"],
        "fieldOfStudy": tutor["field_of_study"],
        "college": tutor["college"],
        "tutoringGradeLevels": tutor["tutoring_grade_levels"],
        "tutoringSubjects": tutor["tutoring_subjects"],
        "emergencyContactInfo": tutor["emergency_contact_info"],
        "essay": tutor["essay"],
        "createdAt": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "updatedAt": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "jobNotificationsSent": {"telegram": 0, "sms": 0},
        "notificationPreferences": tutor["notification_preferences"],
    }

    try:
        await col.insert_one(new_tutor)
        logger.info("Successfully registered tutor with ID: %s", tutor["tutor_id"])
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.error("Error registering tutor with ID: %s.\nException: %s", tutor["tutor_id"], exc)


async def update_tutor_field(
    tutor_id: int,
    field: str,
    new_value: Union[str, Any],
    operator: str = "$set",
) -> None:
    """
    Updates a specific field in a tutor's document in the database
    and sets the `updated_at` timestamp.
    """
    try:
        result = await col.update_one({"tutorId": tutor_id}, {operator: {field: new_value}})
        if result.modified_count == 0:
            return

        if operator == "$set":
            await col.update_one(
                {"tutorId": tutor_id},
                {"$set": {"updatedAt": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S.%fZ")}}
            )
        logger.info("Successfully updated tutor with ID: %s. Field: %s", tutor_id, field)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.error(
            "Error updating tutor with ID: %s. Field: %s.\nException: %s", tutor_id, field, exc
        )


async def check_unique_fields(tutor: Dict[str, Any]) -> bool:
    """Checks the uniqueness of specified fields for a new tutor."""
    # Aggregation pipeline to check if the provided phone or email already exists
    pipeline = [
        {
            "$match": {
                "$or": [
                    {"tutorId": tutor["tutor_id"]},
                    {"phones.0": tutor["phones"][0]},
                    {"phones": {"$in": [p for p in tutor["phones"] if p is not None]}},
                    {"email": tutor["email"]},
                    {"emergencyContactInfo.phone": tutor["emergency_contact_info"]["phone"]},
                ]
            }
        },
        {"$group": {"_id": None, "count": {"$sum": 1}}},
    ]

    try:
        result = await col.aggregate(pipeline).to_list(length=1)
        if not result or result[0]["count"] == 0:
            return True
        return False
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.error(
            "Error checking uniqueness for tutor with ID: %s.\nException: %s",
            tutor["tutor_id"],
            exc,
        )
        return False
