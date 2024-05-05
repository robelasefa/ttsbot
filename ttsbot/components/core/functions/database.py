from typing import Any, Dict, List, Optional, Union

from components.core.clients.mongodb import connect_to_mongodb
from components.utils.util import get_dtm_str

client = connect_to_mongodb()
db = client["ttsbot_db"]
collection = db["applied_tutors"]


async def get_tutor(tutor_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve tutor data from the database based on a unique tutor ID."""
    tutor = await collection.find_one({"tutor_id": tutor_id})
    return tutor


async def get_all_tutors() -> List[Dict[str, Any]]:
    """Retrieve all tutors' data from the database collection."""
    all_tutors = await collection.find().to_list(length=None)
    return all_tutors


async def register_tutor(tutor_data: Dict[str, Any]) -> None:
    """Register a tutor in the database using the tutor's data."""
    new_tutor = {
        "tutor_id": tutor_data["tutor_id"],
        "first_name": tutor_data["first_name"],
        "last_name": tutor_data["last_name"],
        "username": tutor_data["username"],
        "phone_numbers": tutor_data["phone_numbers"],
        "email": tutor_data["email"],
        "gender": tutor_data["gender"],
        "date_of_birth": tutor_data["date_of_birth"],
        "location": tutor_data["location"],
        "dormitory": tutor_data["dormitory"],
        "tutoring_locations": tutor_data["tutoring_locations"],
        "acadamic_status": tutor_data["acadamic_status"],
        "cgpa": tutor_data["cgpa"],
        "field_of_study": tutor_data["field_of_study"],
        "college": tutor_data["college"],
        "tutoring_grade_levels": tutor_data["tutoring_grade_levels"],
        "tutoring_subjects": tutor_data["tutoring_subjects"],
        "emergency_contact_info": tutor_data["emergency_contact_info"],
        "self_introduction_essay": tutor_data["self_introduction_essay"],
        "created_at": get_dtm_str().split(",")[0],
        "updated_at": get_dtm_str().split(",")[0],
        "job_notifications_sent": {"telegram": 0, "sms": 0},
    }

    await collection.insert_one(new_tutor)


async def update_tutor_field(
    tutor_id: int,
    field_key: str,
    new_value: Union[str, Any],
    operator: str = "$set",
) -> None:
    """
    Update a specific field in a tutor's document in the database
    and set the `updated_at` timestamp.
    """
    update_data = {operator: {field_key: new_value}}
    update_data["$set"] = {
        "updated_at": get_dtm_str().split(",")[0]
    }  # Always use `$set` for `updated_at`

    await collection.update_one(
        {"tutor_id": tutor_id},
        update_data,
    )


async def check_unique_fields(tutor_data: Dict[str, Any]) -> bool:
    """Check the uniqueness of specified fields for a new tutor."""
    # Aggregation pipeline to check if the provided phone or email already exists
    match_pipeline = [
        {
            "$match": {
                "$or": [
                    {"tutor_id": tutor_data["tutor_id"]},
                    {"phone_numbers.0": tutor_data["phone_numbers"][0]},
                    {"phone_numbers.1": tutor_data["phone_numbers"][1]},
                    {"email": tutor_data["email"]},
                    {
                        "emergency_contact_info.phone": tutor_data["emergency_contact_info"][
                            "phone"
                        ]
                    },
                ]
            }
        },
        {"$group": {"_id": None, "count": {"$sum": 1}}},
    ]

    result = await collection.aggregate(match_pipeline).to_list(length=1)

    # If any documents are found, the specified fields are not unique
    if not result or result[0]["count"] == 0:
        return True
    return False
