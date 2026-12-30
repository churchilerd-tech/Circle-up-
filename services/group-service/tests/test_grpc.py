
import pytest
import grpc

from app.models.group import Group, GroupMember, GroupInvitation
from app.grpc import group_servicer
from app.grpc.group_servicer import GroupServicer
from proto.group import group_pb2


class FakeContext:
    def __init__(self):
        self.code = None
        self.details = None

    def abort(self, code, details):
        self.code = code
        self.details = details
        raise RuntimeError(details)


@pytest.fixture
def servicer(test_db, monkeypatch):
    monkeypatch.setattr(group_servicer, "SessionLocal", test_db)
    return GroupServicer()


def create_group(db_factory):
    db = db_factory()
    try:
        group = Group(
            group_name="Test Group",
            created_by=100,
            description="Test description"
        )
        db.add(group)
        db.commit()
        db.refresh(group)
        return group.group_id
    finally:
        db.close()


def add_member(db_factory, group_id, user_id, role="member"):
    db = db_factory()
    try:
        db.add(
            GroupMember(
                group_id=group_id,
                user_id=user_id,
                role=role
            )
        )
        db.commit()
    finally:
        db.close()


def add_invitation(
    db_factory,
    group_id,
    invitee_id,
    parent_id=None,
    status="pending",
    approval_status="pending"
):
    db = db_factory()
    try:
        invitation = GroupInvitation(
            group_id=group_id,
            invited_by_user_id=100,
            invitee_user_id=invitee_id,
            invitee_email=f"user{invitee_id}@test.com",
            parent_user_id=parent_id,
            invitation_status=status,
            parent_approval_status=approval_status
        )
        db.add(invitation)
        db.commit()
        db.refresh(invitation)
        return invitation.invitation_id
    finally:
        db.close()


def test_get_user_groups(servicer, test_db):
    group_id = create_group(test_db)
    add_member(test_db, group_id, 200)

    response = servicer.GetUserGroups(
        group_pb2.GetUserGroupsRequest(user_id="200"),
        FakeContext()
    )

    assert len(response.groups) == 1
    assert response.groups[0].group_id == group_id
    assert response.groups[0].group_name == "Test Group"


def test_get_group_details(servicer, test_db):
    group_id = create_group(test_db)
    add_member(test_db, group_id, 200, "admin")

    response = servicer.GetGroupDetails(
        group_pb2.GetGroupDetailsRequest(group_id=group_id),
        FakeContext()
    )

    assert response.group.group_id == group_id
    assert len(response.members) == 1
    assert response.members[0].user_id == "200"
    assert response.members[0].role == group_pb2.ADMIN


def test_get_group_members(servicer, test_db):
    group_id = create_group(test_db)
    add_member(test_db, group_id, 200, "owner")
    add_member(test_db, group_id, 201, "member")

    response = servicer.GetGroupMembers(
        group_pb2.GetGroupMembersRequest(group_id=group_id),
        FakeContext()
    )

    assert len(response.members) == 2
    assert {member.user_id for member in response.members} == {
        "200", "201"
    }


def test_check_group_membership(servicer, test_db):
    group_id = create_group(test_db)
    add_member(test_db, group_id, 200, "admin")

    response = servicer.CheckGroupMembership(
        group_pb2.CheckGroupMembershipRequest(
            group_id=group_id,
            user_id="200"
        ),
        FakeContext()
    )

    assert response.is_member is True
    assert response.role == group_pb2.ADMIN


def test_check_group_membership_not_member(servicer, test_db):
    group_id = create_group(test_db)

    response = servicer.CheckGroupMembership(
        group_pb2.CheckGroupMembershipRequest(
            group_id=group_id,
            user_id="999"
        ),
        FakeContext()
    )

    assert response.is_member is False
    assert response.role == group_pb2.MEMBER_ROLE_UNSPECIFIED


def test_get_user_invitations(servicer, test_db):
    group_id = create_group(test_db)
    invitation_id = add_invitation(
        test_db, group_id, 200, status="pending"
    )

    response = servicer.GetUserInvitations(
        group_pb2.GetUserInvitationsRequest(user_id="200"),
        FakeContext()
    )

    assert len(response.invitations) == 1
    assert response.invitations[0].invitation_id == invitation_id
    assert response.invitations[0].group_name == "Test Group"
    assert response.invitations[0].status == group_pb2.PENDING


def test_get_parent_approval_requests(servicer, test_db):
    group_id = create_group(test_db)
    invitation_id = add_invitation(
        test_db,
        group_id,
        invitee_id=200,
        parent_id=300
    )

    response = servicer.GetParentApprovalRequests(
        group_pb2.GetParentApprovalRequestsRequest(
            parent_user_id="300"
        ),
        FakeContext()
    )

    assert len(response.requests) == 1
    assert response.requests[0].invitation_id == invitation_id
    assert response.requests[0].child_user_id == "200"
    assert response.requests[0].approval_status == group_pb2.WAITING


@pytest.mark.parametrize(
    "method,rpc_request",
    [
        (
            "GetUserGroups",
            group_pb2.GetUserGroupsRequest(user_id="0")
        ),
        (
            "GetGroupDetails",
            group_pb2.GetGroupDetailsRequest(group_id=0)
        ),
        (
            "GetGroupMembers",
            group_pb2.GetGroupMembersRequest(group_id=0)
        ),
        (
            "CheckGroupMembership",
            group_pb2.CheckGroupMembershipRequest(
                group_id=1,
                user_id="0"
            )
        ),
        (
            "GetUserInvitations",
            group_pb2.GetUserInvitationsRequest(user_id="0")
        ),
        (
            "GetParentApprovalRequests",
            group_pb2.GetParentApprovalRequestsRequest(
                parent_user_id="0"
            )
        )
    ]
)
def test_rpc_rejects_invalid_ids(servicer, method, rpc_request):
    context = FakeContext()

    with pytest.raises(RuntimeError):
        getattr(servicer, method)(rpc_request, context)

    assert context.code == grpc.StatusCode.INVALID_ARGUMENT


@pytest.mark.parametrize(
    "method,rpc_request",
    [
        (
            "GetGroupDetails",
            group_pb2.GetGroupDetailsRequest(group_id=999)
        ),
        (
            "GetGroupMembers",
            group_pb2.GetGroupMembersRequest(group_id=999)
        )
    ]
)
def test_group_rpc_returns_not_found(servicer, method, rpc_request):
    context = FakeContext()

    with pytest.raises(RuntimeError):
        getattr(servicer, method)(rpc_request, context)

    assert context.code == grpc.StatusCode.NOT_FOUND
