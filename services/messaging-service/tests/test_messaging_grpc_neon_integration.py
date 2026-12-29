
import os
import socket
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

import grpc
from jose import jwt
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID

from database import SessionLocal
from app.models.message import (
    Conversation,
    ConversationMember,
    Message,
    MessageReceipt,
)

from common.grpc.client import create_secure_channel
from app.grpc.server import create_messaging_grpc_server
from proto.messaging import messaging_pb2, messaging_pb2_grpc

from test_messaging_grpc_mtls import generate_test_ca, generate_leaf


TEST_USER_1 = 2000000001
TEST_USER_2 = 2000000002
TEST_GROUP_ID = 2000000003


def cleanup_test_records():
    """Delete only records belonging to this test's reserved IDs."""

    db = SessionLocal()

    try:
        conversation_ids = {
            row[0]
            for row in db.query(ConversationMember.conversation_id)
            .filter(
                ConversationMember.user_id.in_(
                    [TEST_USER_1, TEST_USER_2]
                )
            )
            .distinct()
            .all()
        }

        group_conversations = (
            db.query(Conversation.id)
            .filter(Conversation.group_id == TEST_GROUP_ID)
            .all()
        )

        conversation_ids.update(row[0] for row in group_conversations)

        if not conversation_ids:
            return

        message_ids = [
            row[0]
            for row in db.query(Message.id)
            .filter(Message.conversation_id.in_(conversation_ids))
            .all()
        ]

        if message_ids:
            db.query(MessageReceipt).filter(
                MessageReceipt.message_id.in_(message_ids)
            ).delete(synchronize_session=False)

            db.query(Message).filter(
                Message.id.in_(message_ids)
            ).delete(synchronize_session=False)

        db.query(ConversationMember).filter(
            ConversationMember.conversation_id.in_(conversation_ids)
        ).delete(synchronize_session=False)

        db.query(Conversation).filter(
            Conversation.id.in_(conversation_ids)
        ).delete(synchronize_session=False)

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def create_jwt(user_id, private_key):
    return jwt.encode(
        {
            "sub": str(user_id),
            "jti": f"messaging-test-{user_id}",
            "token_version": 1,
            "exp": int(
                (datetime.now(timezone.utc) + timedelta(minutes=5)).timestamp()
            ),
        },
        private_key,
        algorithm="RS256",
    )
@unittest.skipUnless(
    os.getenv("RUN_MESSAGING_NEON_INTEGRATION") == "1",
    "Set RUN_MESSAGING_NEON_INTEGRATION=1 to run Neon write integration tests.",
)
class MessagingGrpcNeonIntegrationTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            cls.port = sock.getsockname()[1]

    def test_all_rpc_methods_against_neon(self):

        cleanup_test_records()

        try:
            with tempfile.TemporaryDirectory(
                prefix="circleup-messaging-neon-"
            ) as temp_dir:

                ca_key, ca_cert, ca_path = generate_test_ca(temp_dir)

                server_cert, server_key = generate_leaf(
                    temp_dir,
                    "server",
                    ca_key,
                    ca_cert,
                    "messaging-test-server",
                    [
                        x509.DNSName("localhost"),
                        x509.IPAddress(
                            __import__("ipaddress").ip_address("127.0.0.1")
                        ),
                    ],
                    ExtendedKeyUsageOID.SERVER_AUTH,
                )

                client_cert, client_key = generate_leaf(
                    temp_dir,
                    "authorized-client",
                    ca_key,
                    ca_cert,
                    "authorized-client",
                    [
                        x509.UniformResourceIdentifier(
                            "spiffe://circleup/test-client"
                        )
                    ],
                    ExtendedKeyUsageOID.CLIENT_AUTH,
                )

                jwt_key = rsa.generate_private_key(
                    public_exponent=65537,
                    key_size=2048,
                )

                private_pem = jwt_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption(),
                )

                public_pem = jwt_key.public_key().public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo,
                ).decode("utf-8")

                token_1 = create_jwt(TEST_USER_1, private_pem)
                token_2 = create_jwt(TEST_USER_2, private_pem)

                env = {
                    "GRPC_BIND_ADDRESS": f"127.0.0.1:{self.port}",
                    "GRPC_SERVER_CERT": str(server_cert),
                    "GRPC_SERVER_KEY": str(server_key),
                    "GRPC_ROOT_CA": str(ca_path),
                    "GRPC_ALLOWED_CLIENT_SAN_URIS":
                        "spiffe://circleup/test-client",
                }

                with (
                    patch.dict(os.environ, env),
                    patch(
                        "app.core.auth.PUBLIC_KEY",
                        public_pem,
                    ),
                    patch(
                        "app.grpc.messaging_servicer.check_token_revocation",
                        return_value=True,
                    ),
                    patch(
                        "app.grpc.messaging_servicer.check_group_membership",
                        return_value=SimpleNamespace(
                            is_member=True,
                            role="MEMBER",
                        ),
                    ),
                ):

                    server = create_messaging_grpc_server()
                    server.start()

                    channel = None

                    try:
                        channel = create_secure_channel(
                            target=f"127.0.0.1:{self.port}",
                            client_cert_path=client_cert,
                            client_key_path=client_key,
                            root_ca_path=ca_path,
                        )

                        stub = messaging_pb2_grpc.MessagingServiceStub(
                            channel
                        )

                        def call(method, request, token=token_1):
                            return getattr(stub, method)(
                                request,
                                metadata=(
                                    ("authorization", f"Bearer {token}"),
                                ),
                                timeout=10,
                            )

                        # 1. Create private conversation.
                        private_conversation = call(
                            "CreatePrivateConversation",
                            messaging_pb2.CreatePrivateConversationRequest(
                                participant_id=str(TEST_USER_2)
                            ),
                        )

                        private_id = private_conversation.id

                        self.assertGreater(private_id, 0)
                        self.assertEqual(
                            private_conversation.conversation_type,
                            "private",
                        )

                        # 2. Create group conversation.
                        group_conversation = call(
                            "CreateGroupConversation",
                            messaging_pb2.CreateGroupConversationRequest(
                                group_id=TEST_GROUP_ID,
                                member_ids=[str(TEST_USER_2)],
                            ),
                        )

                        self.assertEqual(
                            group_conversation.group_id,
                            TEST_GROUP_ID,
                        )

                        # 3. Retrieve user conversations.
                        conversations = call(
                            "GetUserConversations",
                            messaging_pb2.GetUserConversationsRequest(),
                        )

                        self.assertEqual(
                            len(conversations.conversations),
                            2,
                        )

                        # 4. Retrieve inbox.
                        inbox = call(
                            "GetUserInbox",
                            messaging_pb2.GetUserInboxRequest(),
                        )

                        self.assertEqual(
                            len(inbox.conversations),
                            2,
                        )

                        # 5. Send a message.
                        message = call(
                            "SendMessage",
                            messaging_pb2.SendMessageRequest(
                                conversation_id=private_id,
                                content="Neon integration test",
                            ),
                        )

                        message_id = message.id

                        self.assertEqual(
                            message.sender_id,
                            str(TEST_USER_1),
                        )

                        # 6. Retrieve messages.
                        messages = call(
                            "GetConversationMessages",
                            messaging_pb2.GetConversationMessagesRequest(
                                conversation_id=private_id,
                            ),
                        )

                        self.assertEqual(len(messages.messages), 1)

                        # 7. Edit the message.
                        edited = call(
                            "EditMessage",
                            messaging_pb2.EditMessageRequest(
                                message_id=message_id,
                                content="Updated Neon test message",
                            ),
                        )

                        self.assertEqual(
                            edited.content,
                            "Updated Neon test message",
                        )

                        # 8. Soft-delete the message.
                        deleted = call(
                            "DeleteMessage",
                            messaging_pb2.DeleteMessageRequest(
                                message_id=message_id,
                            ),
                        )

                        self.assertTrue(deleted.HasField("deleted_at"))

                        # Send another message for receipt tests.
                        receipt_message = call(
                            "SendMessage",
                            messaging_pb2.SendMessageRequest(
                                conversation_id=private_id,
                                content="Receipt integration test",
                            ),
                        )

                        # 9. Mark delivered as the recipient.
                        delivered = call(
                            "MarkMessageDelivered",
                            messaging_pb2.MessageReceiptRequest(
                                message_id=receipt_message.id,
                            ),
                            token_2,
                        )

                        self.assertTrue(
                            delivered.HasField("delivered_at")
                        )

                        # 10. Mark read as the recipient.
                        read = call(
                            "MarkMessageRead",
                            messaging_pb2.MessageReceiptRequest(
                                message_id=receipt_message.id,
                            ),
                            token_2,
                        )

                        self.assertTrue(read.HasField("read_at"))

                        # 11. Retrieve receipts as the sender.
                        receipts = call(
                            "GetConversationReceipts",
                            messaging_pb2.GetConversationReceiptsRequest(
                                conversation_id=private_id,
                            ),
                        )

                        self.assertEqual(len(receipts.receipts), 1)
                        self.assertEqual(
                            receipts.receipts[0].user_id,
                            str(TEST_USER_2),
                        )

                    finally:
                        if channel is not None:
                            channel.close()

                        server.stop(grace=0).wait()

        finally:
            cleanup_test_records()


if __name__ == "__main__":
    unittest.main(verbosity=2)
