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


async def check_unique_fields(tutor: Dict[str, Any]) -> bool:
    """Check the uniqueness of specified fields for a new tutor."""
    # Aggregation pipeline to check if the provided phone or email already exists
    match_pipeline = [
        {
            "$match": {
                "$or": [
                    {"tutor_id": tutor["tutor_id"]},
                    {"phone_numbers.0": tutor["phone_numbers"][0]},
                    {"phone_numbers.1": tutor["phone_numbers"][1]},
                    {
                        "phone_numbers.1": {
                            "$exists": True,  # Check if phone.1 exists
                            "$eq": tutor["phone_numbers"][1]  # Compare value if it exists
                        }
                    },
                    {"email": tutor["email"]},
                    {"emergency_contact_info.phone": tutor["emergency_contact_info"]["phone"]},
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
