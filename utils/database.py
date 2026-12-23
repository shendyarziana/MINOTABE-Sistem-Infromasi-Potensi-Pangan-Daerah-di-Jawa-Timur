import os
import pymysql


class Database:
    """Mengurus koneksi dan perintah ke MySQL."""

    def __init__(self):
        # private: pengaturan koneksi tidak bisa diubah dari luar class
        self.__pengaturan = {
            "host": os.getenv("DB_HOST", "localhost"),
            "user": os.getenv("DB_USER", "root"),
            "password": os.getenv("DB_PASSWORD", "Shendy267"),
            "database": os.getenv("DB_NAME", "minotabe"),
        }

    def __koneksi(self):
        return pymysql.connect(**self.__pengaturan, charset="utf8mb4",
                               cursorclass=pymysql.cursors.DictCursor, autocommit=True)

    def ambil_semua(self, sql, param=()):
        koneksi = self.__koneksi()
        try:
            with koneksi.cursor() as cur:
                cur.execute(sql, param)
                return list(cur.fetchall())
        finally:
            koneksi.close()

    def ambil_satu(self, sql, param=()):
        hasil = self.ambil_semua(sql, param)
        return hasil[0] if hasil else None

    def jalankan(self, sql, param=()):
        """Untuk INSERT, UPDATE, dan DELETE."""
        koneksi = self.__koneksi()
        try:
            with koneksi.cursor() as cur:
                cur.execute(sql, param)
                return cur.lastrowid
        finally:
            koneksi.close()
