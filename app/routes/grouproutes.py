
from fastapi import APIRouter, HTTPException
from database import get_connection
from app.schemas.group import GroupCreate, GroupResponse
from app.config import ADMIN_SETTINGS

router = APIRouter()


# 1. CREATE GROUP
@router.post("/create-group", response_model=GroupResponse)
def create_group(group: GroupCreate):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO groups (group_name, created_by)
            VALUES (%s, %s)
            RETURNING group_id
            """,
            (group.group_name, group.created_by)
        )

        group_id = cursor.fetchone()[0]

        # Automatically add creator as owner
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


# 2. ADD MEMBER
@router.post("/add-member")
def add_member(group_id: int, user_id: int):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Check whether group exists
        cursor.execute(
            """
            SELECT group_id
            FROM groups
            WHERE group_id = %s
            """,
            (group_id,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # Check whether user is already a member
        cursor.execute(
            """
            SELECT id
            FROM group_members
            WHERE group_id = %s AND user_id = %s
            """,
            (group_id, user_id)
        )

        if cursor.fetchone():
            raise HTTPException(
                status_code=400,
                detail="User is already a member"
            )

        # Get maximum members from Admin settings
        max_members = ADMIN_SETTINGS.get("max_group_members", 50)

        # Count current members (including owner)
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM group_members
            WHERE group_id = %s
            """,
            (group_id,)
        )

        current_members = cursor.fetchone()[0]

        # Check member limit
        if current_members >= max_members:
            raise HTTPException(
                status_code=400,
                detail="Group has reached maximum member limit"
            )

        # Add new member
        cursor.execute(
            """
            INSERT INTO group_members (group_id, user_id, role)
            VALUES (%s, %s, %s)
            """,
            (group_id, user_id, "member")
        )

        conn.commit()

        return {
            "message": "Member added successfully",
            "group_id": group_id,
            "user_id": user_id
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()
        print("ADD MEMBER ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail="Unable to add member"
        )

    finally:
        cursor.close()
        conn.close()
