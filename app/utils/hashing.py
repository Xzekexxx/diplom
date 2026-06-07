import bcrypt


def hash_password(password: str):
    salt = bcrypt.gensalt()
    pwd_bytes = password.encode()
    return bcrypt.hashpw(pwd_bytes, salt)

def validate_password(password: str, hashed_password: str):
    return bcrypt.checkpw(password.encode(), hashed_password.encode('utf-8'))