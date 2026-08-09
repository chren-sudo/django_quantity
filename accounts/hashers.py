import bcrypt

from django.contrib.auth.hashers import BasePasswordHasher, mask_hash
from django.utils.crypto import constant_time_compare


class LegacyBCryptPasswordHasher(BasePasswordHasher):
    """验证若依/Spring Security 保存的原始 bcrypt 密码，首次登录后自动升级。"""

    algorithm = "legacy_bcrypt"

    def salt(self):
        return bcrypt.gensalt().decode("ascii")

    def encode(self, password, salt):
        if password is None:
            raise TypeError("password must be provided")
        if not salt:
            salt = self.salt()
        hashed = bcrypt.hashpw(password.encode(), salt.encode()).decode("ascii")
        return f"{self.algorithm}${hashed}"

    def decode(self, encoded):
        algorithm, data = encoded.split("$", 1)
        if algorithm != self.algorithm:
            raise ValueError("密码格式不属于 legacy_bcrypt")
        return {"algorithm": algorithm, "hash": data}

    def verify(self, password, encoded):
        decoded = self.decode(encoded)
        try:
            valid = bcrypt.checkpw(password.encode(), decoded["hash"].encode())
        except ValueError:
            valid = False
        return constant_time_compare(valid, True)

    def safe_summary(self, encoded):
        decoded = self.decode(encoded)
        return {"算法": self.algorithm, "哈希": mask_hash(decoded["hash"])}

    def must_update(self, encoded):
        return True
