from app.models.group import Group, GroupMember, GroupSettings


def create_test_group(
    test_db,
    allow_member_leave=True,
    owner_count=1
):
    db = test_db()

    group = Group(
        group_name="Leave Test Group",
        created_by=123
    )
    db.add(group)
    db.flush()

    members = [
        GroupMember(
            group_id=group.group_id,
            user_id=123,
            role="owner"
        )
    ]

    if owner_count > 1:
        members.append(
            GroupMember(
                group_id=group.group_id,
                user_id=456,
                role="owner"
            )
        )
    else:
        members.append(
            GroupMember(
                group_id=group.group_id,
                user_id=456,
                role="member"
            )
        )

    db.add_all(members)

    db.add(
        GroupSettings(
            group_id=group.group_id,
            max_members=10,
            allow_member_invites=True,
            allow_member_leave=allow_member_leave,
            allow_member_edit_details=True
        )
    )

    db.commit()
    group_id = group.group_id
    db.close()

    return group_id


def test_member_can_leave_group(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    from app.core.auth import get_current_user
    authenticated_client.app.dependency_overrides[get_current_user] = (
        lambda: {"user_id": 456}
    )

    response = authenticated_client.delete(
        f"/leave-group/{group_id}"
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == 456

    db = test_db()
    try:
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == 456
        ).first()

        assert member is None
    finally:
        db.close()


def test_non_member_cannot_leave_group(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    from app.core.auth import get_current_user
    authenticated_client.app.dependency_overrides[get_current_user] = (
        lambda: {"user_id": 789}
    )

    response = authenticated_client.delete(
        f"/leave-group/{group_id}"
    )

    assert response.status_code == 404


def test_leaving_disabled_group(authenticated_client, test_db):
    group_id = create_test_group(
        test_db,
        allow_member_leave=False
    )

    from app.core.auth import get_current_user
    authenticated_client.app.dependency_overrides[get_current_user] = (
        lambda: {"user_id": 456}
    )

    response = authenticated_client.delete(
        f"/leave-group/{group_id}"
    )

    assert response.status_code == 403


def test_last_owner_cannot_leave_group(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.delete(
        f"/leave-group/{group_id}"
    )

    assert response.status_code == 400


def test_owner_can_leave_when_another_owner_exists(
    authenticated_client, test_db
):
    group_id = create_test_group(
        test_db,
        owner_count=2
    )

    response = authenticated_client.delete(
        f"/leave-group/{group_id}"
    )

    assert response.status_code == 200

    db = test_db()
    try:
        owner = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == 123
        ).first()

        assert owner is None
    finally:
        db.close()