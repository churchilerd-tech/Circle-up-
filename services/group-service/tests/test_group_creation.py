
from app.models.group import Group, GroupMember, GroupSettings



def test_create_group_creates_group_owner_and_settings(authenticated_client,test_db):
    response = authenticated_client.post(
        "/create-group",
        json={
            "group_name": "Test Group",
            "created_by": 999,
            "max_members": 10,
            "allow_member_invites": True,
            "allow_member_leave": True,
            "allow_member_edit_details": True
        }
    )

    assert response.status_code == 200
    group_id = response.json()["group_id"]

    db = test_db()

    try:
        created_group = db.query(Group).filter(
            Group.group_id == group_id
        ).first()

        owner = db.query(GroupMember).filter(
            GroupMember.group_id == group_id
        ).first()

        settings = db.query(GroupSettings).filter(
            GroupSettings.group_id == group_id
        ).first()

        assert created_group is not None
        assert created_group.created_by == 123
        assert owner is not None
        assert owner.user_id == 123
        assert owner.role == "owner"
        assert settings is not None
        assert settings.max_members == 10
    finally:
        db.close()