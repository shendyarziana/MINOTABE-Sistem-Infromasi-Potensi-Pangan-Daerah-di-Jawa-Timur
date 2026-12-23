"""Skrip admin: menambah email pihak SPPG yang diizinkan memakai MINOTABE.
Pakai:  python kelola_email_sppg.py
"""
from services import UserService
from utils import Database

service = UserService(Database())

while True:
    email = input("Email SPPG baru (kosong = selesai): ").strip()
    if not email:
        break
    ket = input("Keterangan (nama/jabatan)       : ").strip() or None
    try:
        service.tambah_email_sppg(email, ket)
        print("Berhasil ditambahkan.\n")
    except ValueError as error:
        print("Gagal:", error, "\n")
