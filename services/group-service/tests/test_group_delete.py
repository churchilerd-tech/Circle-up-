from app.models.group import Group, GroupMember, GroupSettings


def create_test_group(test_db, owner_user_id=123):
    db = test_db()

    group = Group(
        group_name="Delete Test Group",
        created_by=owner_user_id
    )
    db.add(group)
    db.flush()

    db.add(
        GroupMember(
            group_id=group.group_id,
            user_id=owner_user_id,
            role="owner"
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


def test_owner_can_delete_group(authenticated_client, test_db):
    group_id = create_test_group(test_db)

    response = authenticated_client.delete(
        f"/delete-group/{group_id}"
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Group deleted successfully"

    db = test_db()
    try:
        deleted_group = db.query(Group).filter(
            Group.group_id == group_id
        ).first()

        assert deleted_group is None
    finally:
        db.close()


def test_non_owner_cannot_delete_group(authenticated_client, test_db):
    group_id = create_test_group(test_db, owner_user_id=456)

    response = authenticated_client.delete(
        f"/delete-group/{group_id}"
    )

    assert response.status_code == 403


def test_delete_nonexistent_group_returns_404(authenticated_client):
    response = authenticated_client.delete("/delete-group/99999")

    assert response.status_code == 404