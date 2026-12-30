
from datetime import datetime, timedelta

from app.models.group import Group, GroupMember, GroupSettings, GroupInvitation
from app.core.auth import get_current_user

import app.routes.invitations.send_invitation as send_module
import app.routes.invitations.parent_approval as parent_module


def create_test_group(
    test_db,
    members=((123, "owner"),),
    allow_member_invites=True,
    max_members=10
):
    db = test_db()

    group = Group(
        group_name="Invitation Test Group",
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

    db.add(
        GroupSettings(
            group_id=group.group_id,
            max_members=max_members,
            allow_member_invites=allow_member_invites,
            allow_member_leave=True,
            allow_member_edit_details=True
        )
    )

    db.commit()
    group_id = group.group_id
    db.close()

    return group_id


def create_test_invitation(
    test_db,
    group_id,
    invitee_user_id=456,
    parent_user_id=None,
    parent_status="not_required",
    invitation_status="pending",
    token_hash=None
):
    db = test_db()

    invitation = GroupInvitation(
        group_id=group_id,
        invited_by_user_id=123,
        invitee_user_id=invitee_user_id,
        invitee_email=f"user{invitee_user_id}@example.com",
        parent_user_id=parent_user_id,
        parent_email="parent@example.com" if parent_user_id else None,
        invitation_status=invitation_status,
        parent_approval_status=parent_status,
        parent_approval_token_hash=token_hash,
        parent_approval_expires_at=(
            datetime.utcnow() + timedelta(days=1)
            if token_hash else None
        ),
        invitation_expires_at=datetime.utcnow() + timedelta(days=7)
    )

    db.add(invitation)
    db.commit()
    invitation_id = invitation.invitation_id
    db.close()

    return invitation_id


def set_user(authenticated_client, user_id):
    authenticated_client.app.dependency_overrides[get_current_user] = (
        lambda: {"user_id": user_id}
    )


# SEND INVITATION TESTS


def test_send_invitation_success(authenticated_client, test_db, monkeypatch):
    group_id = create_test_group(test_db)

    monkeypatch.setattr(
        send_module,
        "lookup_user_by_email",
        lambda email: {
            "user_id": 456,
            "email": email,
            "age": 20,
            "parent_email": None
        }
    )

    response = authenticated_client.post(
        "/send-invitation",
        json={
            "group_id": group_id,
            "invitee_email": "user456@example.com"
        }
    )

    assert response.status_code == 200
    assert response.json()["invitee_user_id"] == 456
    assert response.json()["invitation_status"] == "pending"


def test_non_member_cannot_send_invitation(
    authenticated_client, test_db
):
    group_id = create_test_group(test_db)
    set_user(authenticated_client, 789)

    response = authenticated_client.post(
        "/send-invitation",
        json={
            "group_id": group_id,
            "invitee_email": "user456@example.com"
        }
    )

    assert response.status_code == 403


def test_invitation_disabled_for_group(
    authenticated_client, test_db
):
    group_id = create_test_group(
        test_db,
        allow_member_invites=False
    )

    response = authenticated_client.post(
        "/send-invitation",
        json={
            "group_id": group_id,
            "invitee_email": "user456@example.com"
        }
    )

    assert response.status_code == 403


def test_send_invitation_for_unregistered_user(
    authenticated_client, test_db, monkeypatch
):
    group_id = create_test_group(test_db)

    monkeypatch.setattr(
        send_module,
        "lookup_user_by_email",
        lambda email: None
    )

    response = authenticated_client.post(
        "/send-invitation",
        json={
            "group_id": group_id,
            "invitee_email": "unknown@example.com"
        }
    )

    assert response.status_code == 404


def test_duplicate_pending_invitation(
    authenticated_client, test_db, monkeypatch
):
    group_id = create_test_group(test_db)
    create_test_invitation(test_db, group_id, invitee_user_id=456)

    monkeypatch.setattr(
        send_module,
        "lookup_user_by_email",
        lambda email: {
            "user_id": 456,
            "email": email,
            "age": 20,
            "parent_email": None
        }
    )

    response = authenticated_client.post(
        "/send-invitation",
        json={
            "group_id": group_id,
            "invitee_email": "user456@example.com"
        }
    )

    assert response.status_code == 400


# CANCEL INVITATION TESTS


def test_cancel_invitation_success(authenticated_client, test_db):
    group_id = create_test_group(test_db)
    invitation_id = create_test_invitation(test_db, group_id)

    response = authenticated_client.delete(
        f"/cancel-invitation/{invitation_id}"
    )

    assert response.status_code == 200
    assert response.json()["invitation_status"] == "cancelled"


def test_non_member_cannot_cancel_invitation(
    authenticated_client, test_db
):
    group_id = create_test_group(test_db)
    invitation_id = create_test_invitation(test_db, group_id)
    set_user(authenticated_client, 789)

    response = authenticated_client.delete(
        f"/cancel-invitation/{invitation_id}"
    )

    assert response.status_code == 403


# ACCEPT INVITATION TESTS


def test_accept_invitation_success(authenticated_client, test_db):
    group_id = create_test_group(
        test_db,
        members=((456, "owner"),)
    )
    invitation_id = create_test_invitation(
        test_db,
        group_id,
        invitee_user_id=123
    )

    response = authenticated_client.post(
        f"/invitations/{invitation_id}/accept"
    )

    assert response.status_code == 200

    db = test_db()
    try:
        member = db.query(GroupMember).filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == 123
        ).first()

        assert member is not None
        assert member.role == "member"
    finally:
        db.close()


def test_wrong_user_cannot_accept_invitation(
    authenticated_client, test_db
):
    group_id = create_test_group(test_db)
    invitation_id = create_test_invitation(
        test_db,
        group_id,
        invitee_user_id=456
    )

    response = authenticated_client.post(
        f"/invitations/{invitation_id}/accept"
    )

    assert response.status_code == 403


def test_accept_requires_parent_approval(
    authenticated_client, test_db
):
    group_id = create_test_group(
        test_db,
        members=((456, "owner"),)
    )
    invitation_id = create_test_invitation(
        test_db,
        group_id,
        invitee_user_id=123,
        parent_status="pending"
    )

    response = authenticated_client.post(
        f"/invitations/{invitation_id}/accept"
    )

    assert response.status_code == 403


# DECLINE INVITATION TESTS


def test_decline_invitation_success(authenticated_client, test_db):
    group_id = create_test_group(test_db)
    invitation_id = create_test_invitation(
        test_db,
        group_id,
        invitee_user_id=123
    )

    response = authenticated_client.post(
        f"/invitations/{invitation_id}/decline"
    )

    assert response.status_code == 200
    assert response.json()["message"] == (
        "Invitation declined successfully"
    )


# PARENT APPROVAL LINK TESTS


def test_parent_can_approve_invitation_link(
    authenticated_client, test_db, monkeypatch
):
    group_id = create_test_group(test_db)
    invitation_id = create_test_invitation(
        test_db,
        group_id,
        parent_status="pending",
        token_hash="hashed-test-token"
    )

    monkeypatch.setattr(
        parent_module,
        "hash_approval_token",
        lambda token: f"hashed-{token}"
    )
    monkeypatch.setattr(
        parent_module,
        "is_token_expired",
        lambda expiry: False
    )

    response = authenticated_client.get(
        "/parent-approval/test-token/confirm",
        params={"decision": "approve"}
    )

    assert response.status_code == 200

    db = test_db()
    try:
        invitation = db.query(GroupInvitation).filter(
            GroupInvitation.invitation_id == invitation_id
        ).first()

        assert invitation.parent_approval_status == "approved"
        assert invitation.parent_approval_token_hash is None
    finally:
        db.close()


def test_parent_can_reject_invitation_link(
    authenticated_client, test_db, monkeypatch
):
    group_id = create_test_group(test_db)
    invitation_id = create_test_invitation(
        test_db,
        group_id,
        parent_status="pending",
        token_hash="hashed-reject-token"
    )

    monkeypatch.setattr(
        parent_module,
        "hash_approval_token",
        lambda token: f"hashed-{token}"
    )
    monkeypatch.setattr(
        parent_module,
        "is_token_expired",
        lambda expiry: False
    )

    response = authenticated_client.get(
        "/parent-approval/reject-token/confirm",
        params={"decision": "reject"}
    )

    assert response.status_code == 200

    db = test_db()
    try:
        invitation = db.query(GroupInvitation).filter(
            GroupInvitation.invitation_id == invitation_id
        ).first()

        assert invitation.parent_approval_status == "rejected"
        assert invitation.invitation_status == "rejected"
    finally:
        db.close()


def test_parent_approval_invalid_token(authenticated_client, test_db):
    response = authenticated_client.get(
        "/parent-approval/invalid-token/confirm",
        params={"decision": "approve"}
    )

    assert response.status_code == 400


def test_parent_approval_invalid_decision(authenticated_client):
    response = authenticated_client.get(
        "/parent-approval/any-token/confirm",
        params={"decision": "maybe"}
    )

    assert response.status_code == 400


# REGISTERED PARENT APPROVAL TESTS


def test_registered_parent_can_approve(
    authenticated_client, test_db
):
    group_id = create_test_group(test_db)
    invitation_id = create_test_invitation(
        test_db,
        group_id,
        parent_user_id=123,
        parent_status="pending"
    )

    response = authenticated_client.post(
        f"/parent-approval-requests/{invitation_id}",
        params={"decision": "approve"}
    )

    assert response.status_code == 200

    db = test_db()
    try:
        invitation = db.query(GroupInvitation).filter(
            GroupInvitation.invitation_id == invitation_id
        ).first()

        assert invitation.parent_approval_status == "approved"
    finally:
        db.close()


def test_wrong_parent_cannot_approve(
    authenticated_client, test_db
):
    group_id = create_test_group(test_db)
    invitation_id = create_test_invitation(
        test_db,
        group_id,
        parent_user_id=456,
        parent_status="pending"
    )

    response = authenticated_client.post(
        f"/parent-approval-requests/{invitation_id}",
        params={"decision": "approve"}
    )

    assert response.status_code == 403


# VIEW PARENT REQUESTS TEST


def test_view_parent_approval_requests(
    authenticated_client, test_db
):
    group_id = create_test_group(test_db)

    create_test_invitation(
        test_db,
        group_id,
        invitee_user_id=456,
        parent_user_id=123,
        parent_status="pending"
    )

    response = authenticated_client.get(
        "/parent-approval-requests"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["approval_status"] == "pending"


# VIEW RECEIVED INVITATIONS TEST


def test_view_received_invitations(
    authenticated_client, test_db
):
    group_id = create_test_group(test_db)

    create_test_invitation(
        test_db,
        group_id,
        invitee_user_id=123
    )

    create_test_invitation(
        test_db,
        group_id,
        invitee_user_id=456,
        parent_user_id=123,
        parent_status="pending"
    )

    response = authenticated_client.get(
        "/received-invitations"
    )

    assert response.status_code == 200
    assert len(response.json()) == 2

    invitation_types = {
        item["invitation_type"] for item in response.json()
    }

    assert invitation_types == {
        "self_invitation",
        "child_invitation"
    }



