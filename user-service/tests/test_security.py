import unittest

from app.utils.security import (
    create_verification_token,
    hash_verification_token,
)


class VerificationTokenTests(unittest.TestCase):
    def test_tokens_are_unique_and_have_sufficient_entropy(self):
        first = create_verification_token()
        second = create_verification_token()

        self.assertGreaterEqual(len(first), 32)
        self.assertNotEqual(first, second)

    def test_verification_token_hash_is_deterministic_and_not_raw(self):
        token = create_verification_token()
        token_hash = hash_verification_token(token)

        self.assertNotEqual(token, token_hash)
        self.assertEqual(token_hash, hash_verification_token(token))
        self.assertEqual(len(token_hash), 64)


if __name__ == "__main__":
    unittest.main()
