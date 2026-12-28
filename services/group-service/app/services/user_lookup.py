
from datetime import date


# Temporary mock user database
# Replace this with the actual gRPC User Service later.
MOCK_USERS = {
    "student1@gmail.com": {
        "user_id": 101,
        "email": "student1@gmail.com",
        "dob": date(2005, 5, 10),
        "parent_email": None
    },

    "student2@gmail.com": {
        "user_id": 102,
        "email": "student2@gmail.com",
        "dob": date(2010, 8, 15),
        "parent_email": "gdaranya24@gmail.com"
    }
}


def calculate_age(dob: date) -> int:
    today = date.today()

    age = today.year - dob.year

    if (today.month, today.day) < (dob.month, dob.day):
        age -= 1

    return age


def lookup_user_by_email(email: str):
    email = email.strip().lower()

    user = MOCK_USERS.get(email)

    if user is None:
        return None

    age = calculate_age(user["dob"])

    return {
        "user_id": user["user_id"],
        "email": user["email"],
        "age": age,
        "parent_email": user["parent_email"] if age < 18 else None
    }


def lookup_parent_by_email(email: str):
    email = email.strip().lower()

    user = MOCK_USERS.get(email)

    if user is None:
        return None

    return {
        "user_id": user["user_id"],
        "email": user["email"]
    }
