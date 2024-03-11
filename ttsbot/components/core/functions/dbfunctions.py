from typing import Any, Dict, List, Union

from components.core.clients.mongodb import mongoclient

db = mongoclient["ttsbot-db"]
collection = db["applied_tutors"]

def get_tutor(tutor_id: int) -> Dict[str, Union[str, int, float, List, Dict]]:
    """Retrieve tutor data from the database based on a unique tutor ID."""
    tutor = collection.find_one({"tutor_id": tutor_id})
    return tutor

def get_all_tutors() -> List[Dict[str, Union[str, int, float, List, Dict]]]:
    """Retrieve all tutors' data from the database collection."""
    tutors = collection.find()
    return tutors
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        
def register_tutor(tutor_data: Dict) -> None:
    """Register a tutor in the database using the tutor's data."""
    doc = {
        "tutor_id": tutor_data["tutor_id"],
        "first_name": tutor_data["first_name"],
        "last_name": tutor_data["last_name"],
        "tg_username": tutor_data["tg_username"],
        "gender": tutor_data["gender"],
        "age": tutor_data["age"],
        "phone": tutor_data["phone"],
        "email": tutor_data["email"],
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
        "notification_preferences": tutor_data["notification_preferences"]
    }
    collection.insert_one(doc)

def update_tutor_field(
    tutor_id: int,
    field_key: str,
    new_value: Union[str, Any],
) -> None:
    """Update any field in a tutor's document in the database."""
    collection.update_one(
        {"tutor_id": tutor_id},
        {"$set": {field_key: new_value}},
    )

def check_unique_fields(tutor_data: Dict) -> bool:
    """Check the uniqueness of specified fields for a new tutor."""

    existing_tutor = collection.find_one(
        {
            "$or": [
                {"tutor_id": tutor_data["tutor_id"]},
                {"phone.0": tutor_data["phone"][0]},
                {"phone.1": tutor_data["phone"][1]},
                {"email": tutor_data["email"]},
                {"emergency_contact_info.phone": tutor_data["emergency_contact_info"]["phone"]},
            ]
        }
    )

    return existing_tutor is None