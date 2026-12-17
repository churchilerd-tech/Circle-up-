
from fastapi import APIRouter, HTTPException
from database import get_connection
from app.schemas.group import AddMember

router = APIRouter()

@router.post("/add-member")
def add_member(member: AddMember):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # 1. Check whether group exists
        cursor.execute(
            "SELECT group_id FROM groups WHERE group_id = %s",
            (member.group_id,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # 2. Check duplicate member
        cursor.execute(
            """
            SELECT id FROM group_members
            WHERE group_id = %s AND user_id = %s
            """,
            (member.group_id, member.user_id)
        )

        if cursor.fetchone() is not None:
            raise HTTPException(
                status_code=400,
                detail="User is already a member"
            )

        # 3. Insert new member
        cursor.execute(
            """
            INSERT INTO group_members (group_id, user_id, role)
            VALUES (%s, %s, %s)
            """,
            (member.group_id, member.user_id, "member")
        )

        conn.commit()

        return {
            "message": "Member added successfully",
            "group_id": member.group_id,
            "user_id": member.user_id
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
