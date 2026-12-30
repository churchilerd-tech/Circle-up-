from app.models.group import Group, GroupMember
from app.core.auth import get_current_user


def create_test_group(test_db, members=None):
    if members is None:
        members = [
            (123, "owner"),
            (456, "member")
        ]

    db = test_db()

    group = Group(
        group_name="Member Management Test",
        created_by=123
    )
    db.add(group)
    db.flush()

    for user_id, role in members:
        db.add(
            GroupMember(
                group_id=group.group_id,
                user_id=user_id,
                role=role
            )
        )

    db.commit()
    group_id = group.group_id
    db.close()

    return group_id


def set_user(authenticated_client, user_id):
    authenticated_client.app.dependency_overrides[get_current_user] = (
        lambda: {"user_id": user_id}
    )


# REMOVE MEMBER TESTS


def test_owner_can_remove_member(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.delete(
        f"/remove-member/{group_id}/456"
    )

    assert response.status_code == 200

    db = test_db()
    try:
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == 456
        ).first()

        assert member is None
    finally:
        db.close()


def test_non_owner_cannot_remove_member(authenticated_client, test_db):
    group_id = create_test_group(test_db)
    set_user(authenticated_client, 456)

    response = authenticated_client.delete(
        f"/remove-member/{group_id}/123"
    )

    assert response.status_code == 403


def test_owner_cannot_remove_self(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.delete(
        f"/remove-member/{group_id}/123"
    )

    assert response.status_code == 400


def test_remove_nonexistent_member(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.delete(
        f"/remove-member/{group_id}/999"
    )

    assert response.status_code == 404


def test_remove_member_from_nonexistent_group(authenticated_client):
    response = authenticated_client.delete(
        "/remove-member/99999/456"
    )

    assert response.status_code == 404


# PROMOTE MEMBER TESTS


def test_owner_can_promote_member(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.put(
        f"/promote-member/{group_id}/456"
    )

    assert response.status_code == 200
    assert response.json()["new_role"] == "owner"

    db = test_db()
    try:
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == 456
        ).first()

        assert member.role == "owner"
    finally:
        db.close()


def test_non_owner_cannot_promote_member(authenticated_client, test_db):
    group_id = create_test_group(test_db)
    set_user(authenticated_client, 456)

    response = authenticated_client.put(
        f"/promote-member/{group_id}/123"
    )

    assert response.status_code == 403


def test_cannot_promote_existing_owner(authenticated_client, test_db):
    group_id = create_test_group(
        test_db,
        members=[
            (123, "owner"),
            (456, "owner")
        ]
    )

    response = authenticated_client.put(
        f"/promote-member/{group_id}/456"
    )

    assert response.status_code == 400


def test_promote_nonexistent_member(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.put(
        f"/promote-member/{group_id}/999"
    )

    assert response.status_code == 404


def test_promote_member_in_nonexistent_group(authenticated_client):
    response = authenticated_client.put(
        "/promote-member/99999/456"
    )

    assert response.status_code == 404


# DEMOTE OWNER TESTS


def test_owner_can_demote_another_owner(authenticated_client, test_db):
    group_id = create_test_group(
        test_db,
        members=[
            (123, "owner"),
            (456, "owner")
        ]
    )

    response = authenticated_client.put(
        f"/demote-owner/{group_id}/456"
    )

    assert response.status_code == 200
    assert response.json()["new_role"] == "member"

    db = test_db()
    try:
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == 456
        ).first()

        assert member.role == "member"
    finally:
        db.close()


def test_non_owner_cannot_demote_owner(authenticated_client, test_db):
    group_id = create_test_group(
        test_db,
        members=[
            (123, "owner"),
            (456, "owner"),
            (789, "member")
        ]
    )
    set_user(authenticated_client, 789)

    response = authenticated_client.put(
        f"/demote-owner/{group_id}/456"
    )

    assert response.status_code == 403


def test_owner_cannot_demote_self(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.put(
        f"/demote-owner/{group_id}/123"
    )

    assert response.status_code == 400


def test_cannot_demote_regular_member(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.put(
        f"/demote-owner/{group_id}/456"
    )

    assert response.status_code == 400


def test_demote_nonexistent_member(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.put(
        f"/demote-owner/{group_id}/999"
    )

    assert response.status_code == 404


def test_demote_owner_in_nonexistent_group(authenticated_client):
    response = authenticated_client.put(
        "/demote-owner/99999/456"
    )

    assert response.status_code == 404