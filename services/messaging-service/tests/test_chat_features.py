
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.routes import conversation, message
from app.models.message import (
    Conversation,
    ConversationMember,
    Message,
    MessageDeletion,
)


class FakeDB:
    def __init__(self, results):
        self.results = results
        self.commits = 0
        self.rollbacks = 0
        self.added = []

    def query(self, model):
        query = MagicMock()
        query.filter.return_value = query
        query.first.return_value = self.results.get(model)
        return query

    def add(self, item):
        self.added.append(item)

    def commit(self):
        self.commits += 1

    def refresh(self, item):
        pass

    def rollback(self):
        self.rollbacks += 1


def run_async(coro):
    return asyncio.run(coro)


def test_clear_chat_updates_only_membership():
    membership = SimpleNamespace(cleared_at=None)
    db = FakeDB({ConversationMember: membership})

    with patch.object(conversation.manager, "broadcast_user", new_callable=AsyncMock):
        result = run_async(
            conversation.clear_chat(10, {"user_id": 3}, db)
        )

    assert result["detail"] == "Chat cleared successfully."
    assert membership.cleared_at is not None
    assert db.commits == 1


def test_clear_chat_rejects_non_member():
    db = FakeDB({ConversationMember: None})

    with pytest.raises(HTTPException) as exc:
        run_async(conversation.clear_chat(10, {"user_id": 99}, db))

    assert exc.value.status_code == 403


def test_delete_personal_chat():
    chat = SimpleNamespace(conversation_type="private")
    membership = SimpleNamespace(hidden_at=None)
    db = FakeDB({
        Conversation: chat,
        ConversationMember: membership,
    })

    with patch.object(conversation.manager, "broadcast_user", new_callable=AsyncMock):
        result = run_async(
            conversation.delete_chat(10, {"user_id": 3}, db)
        )

    assert result["detail"] == "Chat deleted successfully."
    assert membership.hidden_at is not None
    assert db.commits == 1


def test_delete_group_chat_rejected():
    chat = SimpleNamespace(conversation_type="group")
    db = FakeDB({Conversation: chat})

    with pytest.raises(HTTPException) as exc:
        run_async(conversation.delete_chat(10, {"user_id": 3}, db))

    assert exc.value.status_code == 400


def test_delete_message_for_me():
    msg = SimpleNamespace(
        id=20,
        conversation_id=10,
        deleted_at=None,
    )
    membership = SimpleNamespace(user_id=3)

    db = FakeDB({
        Message: msg,
        ConversationMember: membership,
        MessageDeletion: None,
    })

    with patch.object(message.manager, "broadcast_user", new_callable=AsyncMock):
        result = run_async(
            message.delete_message_for_me(20, {"user_id": 3}, db)
        )

    assert result["detail"] == "Message deleted for you."
    assert len(db.added) == 1
    assert isinstance(db.added[0], MessageDeletion)
    assert db.commits == 1


def test_personal_message_sender_can_delete_for_everyone():
    msg = SimpleNamespace(
    id=20,
    conversation_id=10,
    sender_id=3,
    content="Hello",
    message_type="text",
    created_at=None,
    edited_at=None,
    deleted_at=None,
    )
    membership = SimpleNamespace(user_id=3)
    chat = SimpleNamespace(conversation_type="private")

    db = FakeDB({
        Message: msg,
        ConversationMember: membership,
        Conversation: chat,
    })

    with patch.object(message.manager, "broadcast", new_callable=AsyncMock):
        result = run_async(
            message.delete_message_for_everyone(20, {"user_id": 3}, db)
        )

    assert msg.deleted_at is not None
    assert db.commits == 1


def test_personal_message_other_member_cannot_delete_for_everyone():
    msg = SimpleNamespace(
        id=20,
        conversation_id=10,
        sender_id=3,
        deleted_at=None,
    )
    membership = SimpleNamespace(user_id=7)
    chat = SimpleNamespace(conversation_type="private")

    db = FakeDB({
        Message: msg,
        ConversationMember: membership,
        Conversation: chat,
    })

    with pytest.raises(HTTPException) as exc:
        run_async(
            message.delete_message_for_everyone(20, {"user_id": 7}, db)
        )

    assert exc.value.status_code == 403
    assert msg.deleted_at is None
    assert db.commits == 0

def test_group_owner_can_delete_another_members_message():
    msg = SimpleNamespace(
        id=20,
        conversation_id=10,
        sender_id=3,
        content="Hello",
        message_type="text",
        created_at=None,
        edited_at=None,
        deleted_at=None,
    )
    membership = SimpleNamespace(user_id=7)
    chat = SimpleNamespace(
        conversation_type="group",
        group_id=100,
    )

    db = FakeDB({
        Message: msg,
        ConversationMember: membership,
        Conversation: chat,
    })

    owner = SimpleNamespace(
        is_member=True,
        role=message.group_pb2.OWNER,
    )

    with (
        patch.object(message, "check_group_membership", return_value=owner),
        patch.object(message.manager, "broadcast", new_callable=AsyncMock),
    ):
        result = run_async(
            message.delete_message_for_everyone(20, {"user_id": 7}, db)
        )

    assert msg.deleted_at is not None
    assert db.commits == 1


def test_group_member_cannot_delete_another_members_message():
    msg = SimpleNamespace(
        id=20,
        conversation_id=10,
        sender_id=3,
        content="Hello",
        message_type="text",
        created_at=None,
        edited_at=None,
        deleted_at=None,
    )
    membership = SimpleNamespace(user_id=7)
    chat = SimpleNamespace(
        conversation_type="group",
        group_id=100,
    )

    db = FakeDB({
        Message: msg,
        ConversationMember: membership,
        Conversation: chat,
    })

    member = SimpleNamespace(
        is_member=True,
        role=-1,
    )

    with patch.object(
        message,
        "check_group_membership",
        return_value=member,
    ):
        with pytest.raises(HTTPException) as exc:
            run_async(
                message.delete_message_for_everyone(
                    20, {"user_id": 7}, db
                )
            )

    assert exc.value.status_code == 403
    assert msg.deleted_at is None
    assert db.commits == 0
