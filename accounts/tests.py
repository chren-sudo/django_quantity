from django.test import TestCase

from .hashers import LegacyBCryptPasswordHasher


class LegacyPasswordHasherTests(TestCase):
    def test_spring_bcrypt_password_is_verified(self):
        hasher = LegacyBCryptPasswordHasher()
        encoded = hasher.encode("Legacy123!", hasher.salt())
        self.assertTrue(hasher.verify("Legacy123!", encoded))
        self.assertFalse(hasher.verify("wrong", encoded))

