from pymysql.err import IntegrityError
from models import User
from utils import valid_nama, valid_email, valid_password


class UserService:
    def __init__(self, db):
        self.db = db

    def email_diizinkan(self, email):
        email = email.strip().lower()
        return self.db.ambil_satu(
            "SELECT email FROM email_sppg WHERE email = %s",
            (email,)
        ) is not None

    def tambah_email_sppg(self, email, keterangan=None):
        email = email.strip().lower()
        if not valid_email(email):
            raise ValueError("Format email tidak valid.")
        try:
            self.db.jalankan("INSERT INTO email_sppg (email, keterangan) VALUES (%s, %s)", (email, keterangan))
        except IntegrityError:
            raise ValueError("Email sudah ada di daftar SPPG.")

    def daftar(self, nama, email, password, konfirmasi_password):
        if password != konfirmasi_password:
            raise ValueError("Password dan konfirmasi password tidak sama.")

        nama, email = nama.strip(), email.strip().lower()
        if not valid_nama(nama):
            raise ValueError("Nama harus 2 sampai 100 karakter.")
        if not valid_email(email):
            raise ValueError("Format email tidak valid.")
        if not valid_password(password):
            raise ValueError("Password minimal 6 karakter.")
        if not self.email_diizinkan(email):
            raise ValueError("Email ini tidak terdaftar sebagai pihak SPPG. Hubungi admin.")
        try:
            self.db.jalankan("INSERT INTO users (nama, email, password_hash) VALUES (%s, %s, %s)",
                             (nama, email, User.hash_password(password)))
        except IntegrityError:
            raise ValueError("Email sudah terdaftar.")

    def login(self, email, password):
        if not self.email_diizinkan(email):
            return None
        baris = self.db.ambil_satu("SELECT * FROM users WHERE email = %s", (email.strip().lower(),))
        if baris is None:
            return None
        user = User.dari_baris(baris)
        return user if user.cek_password(password) else None
