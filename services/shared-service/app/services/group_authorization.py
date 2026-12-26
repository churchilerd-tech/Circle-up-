import grpc

from fastapi import HTTPException, status

from app.grpc_client.group_client import GroupServiceClient


def verify_group_membership(group_id: int, user_id: str) -> None:
    client = None

    try:
        client = GroupServiceClient()

        response = client.check_membership(
            group_id=group_id,
            user_id=user_id
        )

        if not response.is_member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this group"
            )

    except HTTPException:
        raise

    except (grpc.RpcError, RuntimeError, FileNotFoundError, OSError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify group membership"
        ) from error

    finally:
        if client is not None:
            client.close()
