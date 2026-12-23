
from datetime import datetime
from html import escape

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from database import get_db
from app.models.group import GroupInvitation
from app.services.parent_approval import (
    hash_approval_token,
    is_token_expired
)

router = APIRouter(tags=["Parent Approval"])


def result_page(heading: str, message: str, success: bool = True):
    icon = "&#10004;" if success else "&#10006;"
    color = "#198754" if success else "#dc3545"

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>CircleUp - Parent Approval</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
    </head>
    <body style="
        font-family: Arial, sans-serif;
        background: #f5f6fa;
        text-align: center;
        padding: 50px 20px;
    ">
        <div style="
            background: white;
            max-width: 450px;
            margin: auto;
            padding: 35px;
            border-radius: 12px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.1);
        ">
            <h1 style="color: {color}; font-size: 45px;">{icon}</h1>
            <h2>{escape(heading)}</h2>
            <p style="color: #555; line-height: 1.6;">
                {escape(message)}
            </p>
            <p style="margin-top: 30px; color: #777;">
                Thank you for using CircleUp.
            </p>
        </div>
    </body>
    </html>
    """


# GET: Process parent's decision directly from the email button.
@router.get(
    "/parent-approval/{token}/confirm",
    response_class=HTMLResponse
)
def parent_approval_confirmation(
    token: str,
    decision: str,
    db: Session = Depends(get_db)
):
    decision = decision.lower()

    if decision not in ["approve", "reject"]:
        return HTMLResponse(
            result_page(
                "Invalid Request",
                "The approval decision is invalid.",
                False
            ),
            status_code=400
        )

    token_hash = hash_approval_token(token)

    invitation = db.query(GroupInvitation).filter(
        GroupInvitation.parent_approval_token_hash == token_hash
    ).with_for_update().first()

    if not invitation:
        return HTMLResponse(
            result_page(
                "Link Invalid or Already Used",
                "This approval link is invalid or has already been used.",
                False
            ),
            status_code=400
        )

    try:
        if invitation.parent_approval_status != "pending":
            return HTMLResponse(
                result_page(
                    "Already Processed",
                    "This invitation has already been processed.",
                    False
                ),
                status_code=400
            )

        if not invitation.parent_approval_expires_at:
            return HTMLResponse(
                result_page(
                    "Invalid Link",
                    "The approval link expiry information is missing.",
                    False
                ),
                status_code=400
            )

        if is_token_expired(invitation.parent_approval_expires_at):
            return HTMLResponse(
                result_page(
                    "Link Expired",
                    "This approval link has expired. Please request a new invitation.",
                    False
                ),
                status_code=400
            )

        if invitation.invitation_status != "pending":
            return HTMLResponse(
                result_page(
                    "Invitation Unavailable",
                    "This invitation is no longer pending.",
                    False
                ),
                status_code=400
            )

        if decision == "approve":
            invitation.parent_approval_status = "approved"
            invitation.parent_approved_at = datetime.utcnow()

            heading = "Invitation Approved!"
            message = (
                "You have successfully approved your child's "
                "request. Your child can now log in and accept "
                "the group invitation."
            )

        else:
            invitation.parent_approval_status = "rejected"
            invitation.invitation_status = "rejected"

            heading = "Invitation Rejected"
            message = (
                "You have successfully rejected your child's "
                "group invitation request."
            )

        # Invalidate the approval link after processing.
        invitation.parent_approval_token_hash = None
        invitation.parent_approval_expires_at = None

        db.commit()

        return HTMLResponse(
            result_page(heading, message, True)
        )

    except Exception:
        db.rollback()

        return HTMLResponse(
            result_page(
                "Something Went Wrong",
                "We could not process your decision. Please try again later.",
                False
            ),
            status_code=500
        )


# POST: Keep this endpoint for compatibility with direct API calls.
@router.post("/parent-approval/{token}")
def parent_approval(
    token: str,
    decision: str,
    db: Session = Depends(get_db)
):
    decision = decision.lower()

    if decision not in ["approve", "reject"]:
        raise HTTPException(
            status_code=400,
            detail="Decision must be approve or reject"
        )

    token_hash = hash_approval_token(token)

    invitation = db.query(GroupInvitation).filter(
        GroupInvitation.parent_approval_token_hash == token_hash
    ).with_for_update().first()

    if not invitation:
        raise HTTPException(
            status_code=404,
            detail="Invalid approval link"
        )

    try:
        if invitation.parent_approval_status != "pending":
            raise HTTPException(
                status_code=400,
                detail="Approval link already used"
            )

        if not invitation.parent_approval_expires_at:
            raise HTTPException(
                status_code=400,
                detail="Approval expiry is missing"
            )

        if is_token_expired(invitation.parent_approval_expires_at):
            raise HTTPException(
                status_code=400,
                detail="Approval link has expired"
            )

        if invitation.invitation_status != "pending":
            raise HTTPException(
                status_code=400,
                detail="Invitation is no longer pending"
            )

        if decision == "approve":
            invitation.parent_approval_status = "approved"
            invitation.parent_approved_at = datetime.utcnow()
            message = "Parent approved successfully."

        else:
            invitation.parent_approval_status = "rejected"
            invitation.invitation_status = "rejected"
            message = "Parent rejected the invitation."

        invitation.parent_approval_token_hash = None
        invitation.parent_approval_expires_at = None

        db.commit()

        return {"message": message}

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to process parent approval"
        )


# Registered parent's approval endpoint.
@router.post(
    "/parent-approval-requests/{invitation_id}/{parent_user_id}"
)
def registered_parent_approval(
    invitation_id: int,
    parent_user_id: int,
    decision: str,
    db: Session = Depends(get_db)
):
    decision = decision.lower()

    if decision not in ["approve", "reject"]:
        raise HTTPException(
            status_code=400,
            detail="Decision must be approve or reject"
        )

    invitation = db.query(GroupInvitation).filter(
        GroupInvitation.invitation_id == invitation_id
    ).with_for_update().first()

    if not invitation:
        raise HTTPException(404, "Invitation not found")

    if invitation.parent_user_id != parent_user_id:
        raise HTTPException(
            403,
            "You are not authorized to approve this request"
        )

    if invitation.parent_approval_status != "pending":
        raise HTTPException(
            400,
            "Parent approval is no longer pending"
        )

    if invitation.invitation_status != "pending":
        raise HTTPException(
            400,
            "Invitation is no longer pending"
        )

    try:
        if decision == "approve":
            invitation.parent_approval_status = "approved"
            invitation.parent_approved_at = datetime.utcnow()
            message = "Parent approved successfully."

        else:
            invitation.parent_approval_status = "rejected"
            invitation.invitation_status = "rejected"
            message = "Parent rejected the invitation."

        db.commit()

        return {"message": message}

    except Exception:
        db.rollback()
        raise HTTPException(
            500,
            "Failed to process parent approval"
        )
