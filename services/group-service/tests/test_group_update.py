
from app.models.group import Group, GroupMember, GroupSettings


def create_test_group(test_db, allow_member_edit_details=True):
    db = test_db()

    group = Group(
        group_name="Original Group",
        created_by=123,
        description="Original description",
        profile_image_url=None
    )
    db.add(group)
    db.flush()

    db.add_all([
        GroupMember(
            group_id=group.group_id,
            user_id=123,
            role="owner"
        ),
        GroupMember(
            group_id=group.group_id,
            user_id=456,
            role="member"
        ),
    ])

    db.add(GroupSettings(
        group_id=group.group_id,
        max_members=10,
        allow_member_invites=True,
        allow_member_leave=True,
        allow_member_edit_details=allow_member_edit_details
    ))

    db.commit()
    group_id = group.group_id
    db.close()

    return group_id


def test_owner_can_update_group(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.put(
        f"/update-group/{group_id}",
        json={"group_name": "Updated Group"}
    )

    assert response.status_code == 200
    assert response.json()["group_name"] == "Updated Group"


def test_member_can_update_when_permission_enabled(
    authenticated_client, test_db
):
    group_id = create_test_group(test_db)

    from app.core.auth import get_current_user
    authenticated_client.app.dependency_overrides[get_current_user] = (
        lambda: {"user_id": 456}
    )

    response = authenticated_client.put(
        f"/update-group/{group_id}",
        json={"description": "Updated description"}
    )

    assert response.status_code == 200
    assert response.json()["description"] == "Updated description"


def test_member_cannot_update_when_permission_disabled(
    authenticated_client, test_db
):
    group_id = create_test_group(
        test_db,
        allow_member_edit_details=False
    )

    from app.core.auth import get_current_user
    authenticated_client.app.dependency_overrides[get_current_user] = (
        lambda: {"user_id": 456}
    )

    response = authenticated_client.put(
        f"/update-group/{group_id}",
        json={"group_name": "Unauthorized Update"}
    )

    assert response.status_code == 403


def test_non_member_cannot_update_group(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    from app.core.auth import get_current_user
    authenticated_client.app.dependency_overrides[get_current_user] = (
        lambda: {"user_id": 789}
    )

    response = authenticated_client.put(
        f"/update-group/{group_id}",
        json={"group_name": "Unauthorized Update"}
    )

    assert response.status_code == 403


def test_update_group_requires_at_least_one_field(
    authenticated_client, test_db
):
    group_id = create_test_group(test_db)

    response = authenticated_client.put(
        f"/update-group/{group_id}",
        json={}
    )

    assert response.status_code == 400


def test_update_nonexistent_group(authenticated_client):
    response = authenticated_client.put(
        "/update-group/999999",
        json={"group_name": "New Name"}
    )

    assert response.status_code == 404
