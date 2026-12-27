import base64
import hashlib
import hmac
import secrets

# Versioned scrypt parameters; unique salt for every account.
N, R, P = 32768, 8, 1

def _derive(password, salt):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=N, r=R, p=P, dklen=32, maxmem=64*1024*1024)

def hash_password(password):
    salt=secrets.token_bytes(16)
    digest=_derive(password,salt)
    return "scrypt-v1$"+base64.b64encode(salt).decode()+"$"+base64.b64encode(digest).decode()

def verify_password(password, encoded):
    try:
        version,salt,digest=encoded.split("$")
        if version!="scrypt-v1":
            return False
        salt=base64.b64decode(salt,validate=True)
        expected=base64.b64decode(digest,validate=True)
        if len(salt)!=16 or len(expected)!=32:
            return False
        return hmac.compare_digest(_derive(password,salt),expected)
    except (ValueError,AttributeError,TypeError):
        return False
