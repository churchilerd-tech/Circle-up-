
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user

from app.models.group import (
    Group,
    GroupMember,
    GroupInvitation,
    GroupSettings
)

from app.schemas.group import (
    InvitationCreate,
    InvitationResponse
)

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


# ==========================================
# SEND GROUP INVITATION
# Any group member can send an invitation
# ==========================================

@router.post(
    "/send-invitation",
    response_model=InvitationResponse
)
def send_invitation(
    invitation: InvitationCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    # 1. Check whether group exists
    group = db.query(Group).filter(
        Group.group_id == invitation.group_id
    ).first()

    if not group:
        raise HTTPException(
            status_code=404,
            detail="Group not found"
        )

    # 2. Check whether inviter is a group member
    inviter = db.query(GroupMember).filter(
        GroupMember.group_id == invitation.group_id,
        GroupMember.user_id == user_id
    ).first()

    if not inviter:
        raise HTTPException(
            status_code=403,
            detail="Only group members can send invitations"
        )

    # 3. Check group invitation settings
    settings = db.query(GroupSettings).filter(
        GroupSettings.group_id == invitation.group_id
    ).first()

    if not settings:
        raise HTTPException(
            status_code=404,
            detail="Group settings not found"
        )

    if not settings.allow_member_invites:
        raise HTTPException(
            status_code=403,
            detail="Group members are not allowed to send invitations"
        )

    # 4. Look up invited user
    user = lookup_user_by_email(
        str(invitation.invitee_email)
    )

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="This email is not registered in CircleUp"
        )

    invitee_id = user["user_id"]
    invitee_email = user["email"]
    age = user["age"]
    parent_email = user["parent_email"]

    # 5. Prevent inviting yourself
    if invitee_id == user_id:
        raise HTTPException(
            status_code=400,
            detail="You cannot invite yourself"
        )

    # 6. Check existing membership
    existing_member = db.query(GroupMember).filter(
        GroupMember.group_id == invitation.group_id,
        GroupMember.user_id == invitee_id
    ).first()

    if existing_member:
        raise HTTPException(
            status_code=400,
            detail="User is already a group member"
        )

    # 7. Check existing pending invitation
    existing_invitation = db.query(GroupInvitation).filter(
        GroupInvitation.group_id == invitation.group_id,
        GroupInvitation.invitee_user_id == invitee_id,
        GroupInvitation.invitation_status == "pending"
    ).first()

    if existing_invitation:
        raise HTTPException(
            status_code=400,
            detail="An invitation is already pending for this user"
        )

    # 8. Parent approval details
    parent_user_id = None
    parent_token = None
    parent_token_hash = None
    parent_token_expiry = None

    if age < 18:

        if not parent_email:
            raise HTTPException(
                status_code=400,
                detail="Parent email is required for users under 18"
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

    # 9. Create invitation
    new_invitation = GroupInvitation(
        group_id=invitation.group_id,
        invited_by_user_id=user_id,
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

    except Exception as e:
        db.rollback()
        print("SEND INVITATION ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Failed to create invitation"
        )

    # 10. Send email to unregistered parent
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


# ==========================================
# CANCEL GROUP INVITATION
# Any group member can cancel an invitation
# ==========================================

@router.delete(
    "/cancel-invitation/{invitation_id}"
)
def cancel_invitation(
    invitation_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    try:
        # 1. Find invitation
        invitation = db.query(GroupInvitation).filter(
            GroupInvitation.invitation_id == invitation_id
        ).with_for_update().first()

        if not invitation:
            raise HTTPException(
                status_code=404,
                detail="Invitation not found"
            )

        # 2. Check group exists
        group = db.query(Group).filter(
            Group.group_id == invitation.group_id
        ).first()

        if not group:
            raise HTTPException(
                status_code=404,
                detail="Group not found"
            )

        # 3. Check whether requester is a group member
        member = db.query(GroupMember).filter(
            GroupMember.group_id == invitation.group_id,
            GroupMember.user_id == user_id
        ).first()

        if not member:
            raise HTTPException(
                status_code=403,
                detail="Only group members can cancel invitations"
            )

        # 4. Check invitation status
        if invitation.invitation_status != "pending":
            raise HTTPException(
                status_code=400,
                detail="Only pending invitations can be cancelled"
            )

        # 5. Cancel invitation
        invitation.invitation_status = "cancelled"

        # 6. Invalidate parent approval link
        invitation.parent_approval_token_hash = None
        invitation.parent_approval_expires_at = None

        db.commit()

        return {
            "message": "Invitation cancelled successfully",
            "invitation_id": invitation_id,
            "invitation_status": "cancelled"
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print("CANCEL INVITATION ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Failed to cancel invitation"
        )
