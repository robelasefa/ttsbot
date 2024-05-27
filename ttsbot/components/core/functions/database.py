import datetime
from typing import Any, Dict, List, Optional, Union

from components.core.clients.mongodb import connect_to_mongodb
from config import MONGODB_DATABASE

client = connect_to_mongodb()
db = client[MONGODB_DATABASE]
collection = db["applied_tutors"]


async def get_tutor(value: Any, field: str = "tutor_id") -> Optional[Dict[str, Any]]:
    """Retrieve tutor data from the database based on a given field."""
    tutor = await collection.find_one({field: value})
    return tutor


async def get_all_tutors() -> List[Dict[str, Any]]:
    """Retrieve all tutors' data from the database collection."""
    all_tutors = await collection.find().to_list(length=None)
    return all_tutors


async def register_tutor(tutor: Dict[str, Any]) -> None:
    """Register a tutor in the database using the tutor's data."""
    new_tutor = {
        "tutor_id": tutor["tutor_id"],
        "first_name": tutor["first_name"],
        "last_name": tutor["last_name"],
        "username": tutor["username"],
        "phone_numbers": tutor["phone_numbers"],
        "email": tutor["email"],
        "gender": tutor["gender"],
        "date_of_birth": tutor["date_of_birth"],
        "location": tutor["location"],
        "dormitory": tutor["dormitory"],
        "tutoring_locations": tutor["tutoring_locations"],
        "acadamic_status": tutor["acadamic_status"],
        "cgpa": tutor["cgpa"],
        "field_of_study": tutor["field_of_study"],
        "college": tutor["college"],
        "tutoring_grade_levels": tutor["tutoring_grade_levels"],
        "tutoring_subjects": tutor["tutoring_subjects"],
        "emergency_contact_info": tutor["emergency_contact_info"],
        "self_introduction_essay": tutor["self_introduction_essay"],
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d"),
        "updated_at": datetime.datetime.now().strftime("%Y-%m-%d"),
        "job_notifications_sent": {"telegram": 0, "sms": 0},
        "notification_preferences": tutor["notification_preferences"],
    }

    await collection.insert_one(new_tutor)


async def update_tutor_field(
    tutor_id: int,
    field: str,
    new_value: Union[str, Any],
    operator: str = "$set",
) -> None:
    """
    Update a specific field in a tutor's document in the database
    and set the `updated_at` timestamp.
    """
    await collection.update_one({"tutor_id": tutor_id}, {operator: {field: new_value}})
    if operator == "$set":
        await collection.update_one(
            {"tutor_id": tutor_id},
            {operator: {"updated_at": datetime.datetime.now().strftime("%Y-%m-%d")}},
        )


async def check_unique_fields(tutor: Dict[str, Any]) -> bool:
    """Check the uniqueness of specified fields for a new tutor."""
    # Aggregation pipeline to check if the provided phone or email already exists
    pipeline = [
        {
            "$match": {
                "$or": [
                    {"tutor_id": tutor["tutor_id"]},
                    {"phone_numbers.0": tutor["phone_numbers"][0]},
                    {
                        "phone_numbers": {
                            "$in": [p for p in tutor["phone_numbers"] if p is not None]
                        }
                    },
                    {"email": tutor["email"]},
                    {"emergency_contact_info.phone": tutor["emergency_contact_info"]["phone"]},
                ]
            }
        },
        {"$group": {"_id": None, "count": {"$sum": 1}}},
    ]

    result = await collection.aggregate(pipeline).to_list(length=1)

    # If any documents are found, the specified fields are not unique
    if not result or result[0]["count"] == 0:
        return True
    return False
