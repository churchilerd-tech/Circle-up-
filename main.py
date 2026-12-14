
from fastapi import FastAPI
from database import get_connection
app = FastAPI()
# Home API
@app.get("/")
def home():
    return {"message": "CircleUp Group Management Service"}

# Create Group API
@app.post("/create-group")
def create_group(group_name: str, created_by: int, max_members: int):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO groups (group_name, created_by, max_members)
        VALUES (%s, %s, %s)
        RETURNING group_id
        """,
        (group_name, created_by, max_members)
    )

    group_id = cursor.fetchone()[0]

    conn.commit()
    cursor.close()
    conn.close()

    return {
        "message": "Group created successfully",
        "group_id": group_id
    }


# Add Member API
@app.post("/add-member")
def add_member(group_id: int, user_id: int):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO group_members (group_id, user_id)
        VALUES (%s, %s)
        """,
        (group_id, user_id)
    )

    conn.commit()
    cursor.close()
    conn.close()
    return {"message": "Member added successfully"}

@app.get("/groups")
def view_groups():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM groups")

    groups = cursor.fetchall()

    cursor.close()
    conn.close()

    return {"groups": groups}

