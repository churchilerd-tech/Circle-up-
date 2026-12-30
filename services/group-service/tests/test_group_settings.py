
from app.models.group import Group, GroupMember, GroupSettings


def create_test_group(test_db, member_count=1):
    db = test_db()

    group = Group(
        group_name="Settings Test Group",
        created_by=123
    )
    db.add(group)
    db.flush()

    for user_id in range(123, 123 + member_count):
        db.add(
            GroupMember(
                group_id=group.group_id,
                user_id=user_id,
                role="owner" if user_id == 123 else "member"
            )
        )

    db.add(
        GroupSettings(
            group_id=group.group_id,
            max_members=50,
            allow_member_invites=True,
            allow_member_leave=True,
            allow_member_edit_details=True
        )
    )

    db.commit()
    group_id = group.group_id
    db.close()

    return group_id


def test_owner_can_update_group_settings(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.put(
        f"/groups/{group_id}/settings",
        json={
            "max_members": 20,
            "allow_member_invites": False,
            "allow_member_leave": True,
            "allow_member_edit_details": False
        }
    )

    assert response.status_code == 200

    db = test_db()
    try:
        settings = db.query(GroupSettings).filter_by(
            group_id=group_id
        ).first()

        assert settings.max_members == 20
        assert settings.allow_member_invites is False
        assert settings.allow_member_leave is True
        assert settings.allow_member_edit_details is False
    finally:
        db.close()

def test_non_owner_cannot_update_group_settings(
    authenticated_client,
    test_db
):
    group_id = create_test_group(test_db)

    from main import app
    from app.core.auth import get_current_user

    app.dependency_overrides[get_current_user] = lambda: {"user_id": 456}

    response = authenticated_client.put(
        f"/groups/{group_id}/settings",
        json={
            "max_members": 20,
            "allow_member_invites": True,
            "allow_member_leave": True,
            "allow_member_edit_details": True
        }
    )

    assert response.status_code == 403

def test_owner_cannot_reduce_limit_below_member_count(
    authenticated_client,
    test_db
):
    group_id = create_test_group(test_db, member_count=3)

    response = authenticated_client.put(
        f"/groups/{group_id}/settings",
        json={
            "max_members": 2,
            "allow_member_invites": True,
            "allow_member_leave": True,
            "allow_member_edit_details": True
        }
    )

    assert response.status_code == 400
