
from fastapi import APIRouter, HTTPException
from database import get_connection
from app.schemas.group import GroupCreate, GroupResponse

router = APIRouter()

@router.post("/create-group", response_model=GroupResponse)
def create_group(group: GroupCreate):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO groups
            (group_name, created_by, description, profile_image_url)
            VALUES (%s, %s, %s, %s)
            RETURNING group_id
            """,
            (
                group.group_name,
                group.created_by,
                group.description,
                group.profile_image_url
            )
        )

        group_id = cursor.fetchone()[0]

        cursor.execute(
            """
            INSERT INTO group_members (group_id, user_id, role)
            VALUES (%s, %s, %s)
            """,
            (group_id, group.created_by, "owner")
        )

        conn.commit()

        return {
            "message": "Group created successfully",
            "group_id": group_id
        }

    except Exception as e:
        conn.rollback()
        print("CREATE GROUP ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Unable to create group"
        )

    finally:
        cursor.close()
        conn.close()
