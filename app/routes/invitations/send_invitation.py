
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.models.group import Group, GroupMember, GroupInvitation
from app.schemas.group import InvitationCreate, InvitationResponse

from app.services.user_lookup import (
    lookup_user_by_email,
    lookup_parent_by_email
)

from app.services.parent_approval import (
    generate_parent_approval_token,
    get_token_expiry
)

from app.services.email_service import send_parent_approval_email

router = APIRouter(tags=["Group Invitations"])


@router.post(
    "/send-invitation/{owner_id}",
    response_model=InvitationResponse
)
def send_invitation(
    owner_id: int,
    invitation: InvitationCreate,
    db: Session = Depends(get_db)
):

    # 1. Check group
    group = db.query(Group).filter(
        Group.group_id == invitation.group_id
    ).first()

    if not group:
        raise HTTPException(404, "Group not found")

    # 2. Check group owner
    if group.created_by != owner_id:
        raise HTTPException(
            403,
            "Only the group owner can send invitations"
        )

    # 3. Look up invited child/user
    user = lookup_user_by_email(str(invitation.invitee_email))

    if user is None:
        raise HTTPException(
            404,
            "This email is not registered in CircleUp"
        )

    invitee_id = user["user_id"]
    invitee_email = user["email"]
    age = user["age"]
    parent_email = user["parent_email"]

    if invitee_id == owner_id:
        raise HTTPException(400, "You cannot invite yourself")

    # 4. Check existing membership
    existing_member = db.query(GroupMember).filter(
        GroupMember.group_id == invitation.group_id,
        GroupMember.user_id == invitee_id
    ).first()

    if existing_member:
        raise HTTPException(
            400,
            "User is already a group member"
        )

    # 5. Check pending invitation
    existing_invitation = db.query(GroupInvitation).filter(
        GroupInvitation.group_id == invitation.group_id,
        GroupInvitation.invitee_user_id == invitee_id,
        GroupInvitation.invitation_status == "pending"
    ).first()

    if existing_invitation:
        raise HTTPException(
            400,
            "An invitation is already pending for this user"
        )

    # 6. Parent approval details
    parent_user_id = None
    parent_token = None
    parent_token_hash = None
    parent_token_expiry = None

    if age < 18:

        if not parent_email:
            raise HTTPException(
                400,
                "Parent email is required for users under 18"
            )

        parent = lookup_parent_by_email(parent_email)

        parent_approval_status = "pending"

        if parent is not None:
            # Registered parent
            parent_user_id = parent["user_id"]

        else:
            # Unregistered parent
            parent_token, parent_token_hash = (
                generate_parent_approval_token()
            )

            parent_token_expiry = get_token_expiry()

    else:
        parent_email = None
        parent_approval_status = "not_required"

    # 7. Create invitation
    new_invitation = GroupInvitation(
        group_id=invitation.group_id,
        invited_by_user_id=owner_id,
        invitee_user_id=invitee_id,
        invitee_email=invitee_email,
        parent_email=parent_email,
        parent_user_id=parent_user_id,
        invitation_status="pending",
        parent_approval_status=parent_approval_status,
        parent_approval_token_hash=parent_token_hash,
        parent_approval_expires_at=parent_token_expiry,
        invitation_expires_at=(
            datetime.utcnow() + timedelta(days=7)
        )
    )

    try:
        db.add(new_invitation)
        db.commit()
        db.refresh(new_invitation)

    except Exception:
        db.rollback()
        raise HTTPException(
            500,
            "Failed to create invitation"
        )

    # 8. Send email to unregistered parent
    if age < 18 and parent_user_id is None:

        try:
            send_parent_approval_email(
                parent_email=parent_email,
                group_name=group.group_name,
                approval_token=parent_token
            )

        except Exception as e:
            print(f"Parent approval email failed: {e}")

    return new_invitation

@router.delete("/cancel-invitation/{invitation_id}/{owner_id}")
def cancel_invitation(
    invitation_id: int,
    owner_id: int,
    db: Session = Depends(get_db)
):
    # 1. Find invitation
    invitation = db.query(GroupInvitation).filter(
        GroupInvitation.invitation_id == invitation_id
    ).with_for_update().first()

    if not invitation:
        raise HTTPException(
            status_code=404,
            detail="Invitation not found"
        )

    # 2. Verify group owner
    group = db.query(Group).filter(
        Group.group_id == invitation.group_id
    ).first()

    if not group:
        raise HTTPException(
            status_code=404,
            detail="Group not found"
        )

    if group.created_by != owner_id:
        raise HTTPException(
            status_code=403,
            detail="Only the group owner can cancel this invitation"
        )

    # 3. Check invitation status
    if invitation.invitation_status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Only pending invitations can be cancelled"
        )

    try:
        # 4. Cancel invitation
        invitation.invitation_status = "cancelled"

        # 5. Invalidate parent approval link
        invitation.parent_approval_token_hash = None
        invitation.parent_approval_expires_at = None

        db.commit()

        return {
            "message": "Invitation cancelled successfully",
            "invitation_id": invitation_id,
            "invitation_status": "cancelled"
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to cancel invitation"
        )
