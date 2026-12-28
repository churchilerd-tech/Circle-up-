import grpc

from database import SessionLocal
from app.models.group import Group, GroupMember, GroupInvitation
from proto.group import group_pb2, group_pb2_grpc


def _parse_id(value, field, context):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        context.abort(
            grpc.StatusCode.INVALID_ARGUMENT,
            f"Invalid {field}"
        )

    if parsed <= 0:
        context.abort(
            grpc.StatusCode.INVALID_ARGUMENT,
            f"{field} must be greater than zero"
        )

    return parsed


def _group_message(group):
    return group_pb2.Group(
        group_id=group.group_id,
        group_name=group.group_name,
        description=group.description or "",
        created_by=str(group.created_by)
    )


def _member_message(member):
    roles = {
        "member": group_pb2.MEMBER,
        "admin": group_pb2.ADMIN,
        "owner": group_pb2.OWNER
    }

    return group_pb2.GroupMember(
        user_id=str(member.user_id),
        role=roles.get(
            (member.role or "").lower(),
            group_pb2.MEMBER_ROLE_UNSPECIFIED
        )
    )


def _invitation_status(value):
    statuses = {
        "pending": group_pb2.PENDING,
        "accepted": group_pb2.ACCEPTED,
        "declined": group_pb2.REJECTED,
        "rejected": group_pb2.REJECTED,
        "expired": group_pb2.EXPIRED
    }

    return statuses.get(
        (value or "").lower(),
        group_pb2.INVITATION_STATUS_UNSPECIFIED
    )


def _approval_status(value):
    statuses = {
        "pending": group_pb2.WAITING,
        "approved": group_pb2.APPROVED,
        "rejected": group_pb2.DENIED
    }

    return statuses.get(
        (value or "").lower(),
        group_pb2.APPROVAL_STATUS_UNSPECIFIED
    )


class GroupServicer(group_pb2_grpc.GroupServiceServicer):

    def GetUserGroups(self, request, context):
        user_id = _parse_id(request.user_id, "user_id", context)
        db = SessionLocal()

        try:
            groups = (
                db.query(Group)
                .join(
                    GroupMember,
                    Group.group_id == GroupMember.group_id
                )
                .filter(GroupMember.user_id == user_id)
                .all()
            )

            return group_pb2.GetUserGroupsResponse(
                groups=[_group_message(group) for group in groups]
            )
        finally:
            db.close()

    def GetGroupDetails(self, request, context):
        group_id = _parse_id(request.group_id, "group_id", context)
        db = SessionLocal()

        try:
            group = db.query(Group).filter(
                Group.group_id == group_id
            ).first()

            if group is None:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Group not found"
                )

            members = db.query(GroupMember).filter(
                GroupMember.group_id == group_id
            ).all()

            return group_pb2.GetGroupDetailsResponse(
                group=_group_message(group),
                members=[_member_message(member) for member in members]
            )
        finally:
            db.close()

    def GetGroupMembers(self, request, context):
        group_id = _parse_id(request.group_id, "group_id", context)
        db = SessionLocal()

        try:
            group = db.query(Group).filter(
                Group.group_id == group_id
            ).first()

            if group is None:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Group not found"
                )

            members = db.query(GroupMember).filter(
                GroupMember.group_id == group_id
            ).all()

            return group_pb2.GetGroupMembersResponse(
                members=[_member_message(member) for member in members]
            )
        finally:
            db.close()

    def CheckGroupMembership(self, request, context):
        group_id = _parse_id(request.group_id, "group_id", context)
        user_id = _parse_id(request.user_id, "user_id", context)
        db = SessionLocal()

        try:
            member = db.query(GroupMember).filter(
                GroupMember.group_id == group_id,
                GroupMember.user_id == user_id
            ).first()

            if member is None:
                return group_pb2.CheckGroupMembershipResponse(
                    is_member=False,
                    role=group_pb2.MEMBER_ROLE_UNSPECIFIED
                )

            return group_pb2.CheckGroupMembershipResponse(
                is_member=True,
                role=_member_message(member).role
            )
        finally:
            db.close()

    def GetUserInvitations(self, request, context):
        user_id = _parse_id(request.user_id, "user_id", context)
        db = SessionLocal()

        try:
            invitations = (
                db.query(GroupInvitation, Group)
                .join(
                    Group,
                    GroupInvitation.group_id == Group.group_id
                )
                .filter(
                    GroupInvitation.invitee_user_id == user_id
                )
                .all()
            )

            response = group_pb2.GetUserInvitationsResponse()

            for invitation, group in invitations:
                response.invitations.add(
                    invitation_id=invitation.invitation_id,
                    group_id=invitation.group_id,
                    group_name=group.group_name,
                    invited_by=str(invitation.invited_by_user_id),
                    status=_invitation_status(
                        invitation.invitation_status
                    )
                )

            return response
        finally:
            db.close()

    def GetParentApprovalRequests(self, request, context):
        parent_user_id = _parse_id(
            request.parent_user_id,
            "parent_user_id",
            context
        )
        db = SessionLocal()

        try:
            requests = (
                db.query(GroupInvitation, Group)
                .join(
                    Group,
                    GroupInvitation.group_id == Group.group_id
                )
                .filter(
                    GroupInvitation.parent_user_id == parent_user_id,
                    GroupInvitation.parent_approval_status == "pending",
                    GroupInvitation.invitation_status == "pending"
                )
                .all()
            )

            response = group_pb2.GetParentApprovalRequestsResponse()

            for invitation, group in requests:
                response.requests.add(
                    invitation_id=invitation.invitation_id,
                    child_user_id=str(invitation.invitee_user_id),
                    group_id=invitation.group_id,
                    group_name=group.group_name,
                    approval_status=_approval_status(
                        invitation.parent_approval_status
                    )
                )

            return response
        finally:
            db.close()
