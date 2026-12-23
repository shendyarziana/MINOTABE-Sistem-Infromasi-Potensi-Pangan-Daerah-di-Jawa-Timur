import re


def valid_nama(nama):
    return 2 <= len(nama.strip()) <= 100


def valid_email(email):
    return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) is not None


def valid_password(password):
    return len(password) >= 6
