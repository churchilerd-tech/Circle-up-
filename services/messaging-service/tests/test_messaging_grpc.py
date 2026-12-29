
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.grpc.messaging_servicer import MessagingServicer
from app.models.message import (
    Conversation as ConversationModel,
    Message as MessageModel,
    MessageReceipt as MessageReceiptModel,
)
from proto.messaging import messaging_pb2


NOW = datetime.now(timezone.utc)


def make_query(first=None, rows=None):
    query = MagicMock()

    query.join.return_value = query
    query.outerjoin.return_value = query
    query.filter.return_value = query
    query.order_by.return_value = query

    query.first.return_value = first
    query.all.return_value = rows or []

    return query


def make_conversation(
    conversation_id=100,
    conversation_type="private",
    group_id=None,
):
    return SimpleNamespace(
        id=conversation_id,
        conversation_type=conversation_type,
        group_id=group_id,
        created_at=NOW,
        updated_at=NOW,
    )


def make_message(
    message_id=200,
    conversation_id=100,
    sender_id=10,
):
    return SimpleNamespace(
        id=message_id,
        conversation_id=conversation_id,
        sender_id=sender_id,
        content="Test message",
        message_type="text",
        created_at=NOW,
        edited_at=None,
        deleted_at=None,
    )


@contextmanager
def mocked_session(*queries):
    db = MagicMock()
    db.query.side_effect = list(queries)

    def add_record(record):
        if isinstance(record, ConversationModel):
            record.id = 100
            record.created_at = NOW
            record.updated_at = NOW

        elif isinstance(record, MessageModel):
            record.id = 200
            record.created_at = NOW
            record.edited_at = None
            record.deleted_at = None
            record.message_type = "text"

        elif isinstance(record, MessageReceiptModel):
            record.id = 300
            record.created_at = NOW

    db.add.side_effect = add_record

    with patch(
        "app.grpc.messaging_servicer.SessionLocal",
        return_value=db,
    ):
        yield db


class MessagingGrpcTests(unittest.TestCase):

    def setUp(self):
        self.servicer = MessagingServicer()
        self.context = MagicMock()

        auth_patch = patch.object(
            self.servicer,
            "_authenticated_user_id",
            return_value=10,
        )
        auth_patch.start()
        self.addCleanup(auth_patch.stop)

    def test_create_private_conversation(self):
        with mocked_session(make_query()):
            result = self.servicer.CreatePrivateConversation(
                messaging_pb2.CreatePrivateConversationRequest(
                    participant_id="20"
                ),
                self.context,
            )

        self.assertEqual(result.id, 100)
        self.assertEqual(result.conversation_type, "private")

    def test_create_group_conversation(self):
        with patch(
            "app.grpc.messaging_servicer.check_group_membership",
            return_value=SimpleNamespace(is_member=True),
        ) as membership_check:
            with mocked_session(make_query()):
                result = self.servicer.CreateGroupConversation(
                    messaging_pb2.CreateGroupConversationRequest(
                        group_id=5,
                        member_ids=["20"],
                    ),
                    self.context,
                )

        self.assertEqual(result.id, 100)
        self.assertEqual(result.group_id, 5)
        self.assertEqual(membership_check.call_count, 2)

    def test_get_user_conversations(self):
        conversation = make_conversation()

        with mocked_session(make_query(rows=[conversation])):
            result = self.servicer.GetUserConversations(
                messaging_pb2.GetUserConversationsRequest(),
                self.context,
            )

        self.assertEqual(len(result.conversations), 1)
        self.assertEqual(result.conversations[0].id, 100)

    def test_get_user_inbox(self):
        with mocked_session(make_query(rows=[])):
            result = self.servicer.GetUserInbox(
                messaging_pb2.GetUserInboxRequest(),
                self.context,
            )

        self.assertEqual(len(result.conversations), 0)

    def test_send_message(self):
        membership = SimpleNamespace(user_id=10)

        with mocked_session(make_query(first=membership)):
            result = self.servicer.SendMessage(
                messaging_pb2.SendMessageRequest(
                    conversation_id=100,
                    content="Hello",
                ),
                self.context,
            )

        self.assertEqual(result.id, 200)
        self.assertEqual(result.content, "Hello")
        self.assertEqual(result.sender_id, "10")

    def test_get_conversation_messages(self):
        membership = SimpleNamespace(user_id=10)
        message = make_message()

        with mocked_session(
            make_query(first=membership),
            make_query(rows=[message]),
        ):
            result = self.servicer.GetConversationMessages(
                messaging_pb2.GetConversationMessagesRequest(
                    conversation_id=100
                ),
                self.context,
            )

        self.assertEqual(len(result.messages), 1)
        self.assertEqual(result.messages[0].content, "Test message")

    def test_edit_message(self):
        message = make_message()
        membership = SimpleNamespace(user_id=10)

        with mocked_session(
            make_query(first=message),
            make_query(first=membership),
        ):
            result = self.servicer.EditMessage(
                messaging_pb2.EditMessageRequest(
                    message_id=200,
                    content="Updated message",
                ),
                self.context,
            )

        self.assertEqual(result.content, "Updated message")
        self.assertIsNotNone(result.edited_at)

    def test_delete_message(self):
        message = make_message()
        membership = SimpleNamespace(user_id=10)

        with mocked_session(
            make_query(first=message),
            make_query(first=membership),
        ):
            result = self.servicer.DeleteMessage(
                messaging_pb2.DeleteMessageRequest(message_id=200),
                self.context,
            )

        self.assertIsNotNone(result.deleted_at)

    def test_mark_message_delivered(self):
        message = make_message(sender_id=20)
        membership = SimpleNamespace(user_id=10)

        with mocked_session(
            make_query(first=message),
            make_query(first=membership),
            make_query(),
        ):
            result = self.servicer.MarkMessageDelivered(
                messaging_pb2.MessageReceiptRequest(message_id=200),
                self.context,
            )

        self.assertEqual(result.id, 300)
        self.assertEqual(result.user_id, "10")
        self.assertIsNotNone(result.delivered_at)

    def test_mark_message_read(self):
        message = make_message(sender_id=20)
        membership = SimpleNamespace(user_id=10)

        with mocked_session(
            make_query(first=message),
            make_query(first=membership),
            make_query(),
        ):
            result = self.servicer.MarkMessageRead(
                messaging_pb2.MessageReceiptRequest(message_id=200),
                self.context,
            )

        self.assertIsNotNone(result.delivered_at)
        self.assertIsNotNone(result.read_at)

    def test_get_conversation_receipts(self):
        membership = SimpleNamespace(user_id=10)

        with mocked_session(
            make_query(first=membership),
            make_query(rows=[]),
        ):
            result = self.servicer.GetConversationReceipts(
                messaging_pb2.GetConversationReceiptsRequest(
                    conversation_id=100
                ),
                self.context,
            )

        self.assertEqual(len(result.receipts), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
