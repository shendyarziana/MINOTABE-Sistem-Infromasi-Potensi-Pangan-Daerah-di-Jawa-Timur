import hashlib
import secrets


class User:
    def __init__(self, id, nama, email, password_hash):
        self.__id = id                          # private
        self.nama = nama
        self.email = email
        self.__password_hash = password_hash    # private

    @property
    def id(self):
        return self.__id

    def cek_password(self, password):
        garam = self.__password_hash.split("$")[0]
        return secrets.compare_digest(self.hash_password(password, garam), self.__password_hash)

    @staticmethod
    def hash_password(password, garam=None):
        garam = garam or secrets.token_hex(8)
        hasil = hashlib.pbkdf2_hmac("sha256", password.encode(), garam.encode(), 100000)
        return f"{garam}${hasil.hex()}"

    @classmethod
    def dari_baris(cls, baris):
        return cls(baris["id"], baris["nama"], baris["email"], baris["password_hash"])
