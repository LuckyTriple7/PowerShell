"""Encrypts pictures with AES-256-GCM. Windows encrypts and guards the key, so nothing has to be installed.

An encrypted picture keeps its name: magic, key id (8 bytes), nonce (12), tag (16), then the picture.
"""
import base64
import ctypes
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from ctypes import wintypes

MAGIC = b"KOPFKINO1\0"
HEAD = len(MAGIC) + 8 + 12 + 16
LETTERS = "ABCDEFGHJKMNPQRSTVWXYZ0123456789"  # without I, L, O and U, which are easily misread


class TresorError(Exception):
    pass


class Blob(ctypes.Structure):
    """DATA_BLOB of the Windows API."""
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


class AuthInfo(ctypes.Structure):
    """BCRYPT_AUTHENTICATED_CIPHER_MODE_INFO of the Windows API."""
    _fields_ = [("size", wintypes.ULONG), ("version", wintypes.ULONG), ("nonce", ctypes.c_char_p), ("nonce_size", wintypes.ULONG), ("extra", ctypes.c_char_p), ("extra_size", wintypes.ULONG),
                ("tag", ctypes.c_void_p), ("tag_size", wintypes.ULONG), ("mac", ctypes.c_void_p), ("mac_size", wintypes.ULONG), ("aad", wintypes.ULONG), ("data", ctypes.c_ulonglong), ("flags", wintypes.ULONG)]


bcrypt, crypt32, kernel32 = ctypes.WinDLL("bcrypt"), ctypes.WinDLL("crypt32"), ctypes.WinDLL("kernel32")
HANDLE, ULONG, POINTER = ctypes.c_void_p, wintypes.ULONG, ctypes.c_void_p
bcrypt.BCryptOpenAlgorithmProvider.argtypes = [POINTER, ctypes.c_wchar_p, ctypes.c_wchar_p, ULONG]
bcrypt.BCryptSetProperty.argtypes = [HANDLE, ctypes.c_wchar_p, ctypes.c_wchar_p, ULONG, ULONG]
bcrypt.BCryptGenerateSymmetricKey.argtypes = [HANDLE, POINTER, POINTER, ULONG, ctypes.c_char_p, ULONG, ULONG]
bcrypt.BCryptEncrypt.argtypes = bcrypt.BCryptDecrypt.argtypes = [HANDLE, ctypes.c_char_p, ULONG, POINTER, POINTER, ULONG, POINTER, ULONG, POINTER, ULONG]
bcrypt.BCryptDestroyKey.argtypes = [HANDLE]
crypt32.CryptProtectData.argtypes = crypt32.CryptUnprotectData.argtypes = [POINTER, POINTER, POINTER, POINTER, POINTER, wintypes.DWORD, POINTER]
kernel32.LocalFree.argtypes = [HANDLE]

aes = ctypes.c_void_p()
if bcrypt.BCryptOpenAlgorithmProvider(ctypes.byref(aes), "AES", None, 0) or bcrypt.BCryptSetProperty(aes, "ChainingMode", "ChainingModeGCM", 32, 0):
    raise OSError("Windows offers no AES-GCM")


def gcm(call, key, nonce, data, extra, tag):
    """Runs BCryptEncrypt or BCryptDecrypt; tag is a buffer that is filled or checked."""
    handle, out, size = ctypes.c_void_p(), ctypes.create_string_buffer(max(1, len(data))), ULONG()
    info = AuthInfo(ctypes.sizeof(AuthInfo), 1, nonce, len(nonce), extra, len(extra), ctypes.addressof(tag), 16)
    if bcrypt.BCryptGenerateSymmetricKey(aes, ctypes.byref(handle), None, 0, key, len(key), 0):
        raise TresorError("Windows hat den Schlüssel nicht angenommen.")
    try:
        if call(handle, data, len(data), ctypes.byref(info), None, 0, out, len(data), ctypes.byref(size), 0):
            raise TresorError("Die Datei ist beschädigt oder wurde verändert.")
    finally:
        bcrypt.BCryptDestroyKey(handle)
    return out.raw[:size.value]


def guard(call, data, entropy):
    """CryptProtectData or CryptUnprotectData: only this Windows user can read the result again, and only with the same entropy."""
    def blob(x):
        return Blob(len(x), ctypes.cast(ctypes.c_char_p(x), ctypes.c_void_p))
    source, extra, out = blob(data), blob(entropy), Blob()
    if not call(ctypes.byref(source), None, ctypes.byref(extra), None, None, 1, ctypes.byref(out)):  # 1 = never show a window
        return None
    try:
        return ctypes.string_at(out.data, out.size)
    finally:
        kernel32.LocalFree(out.data)


def derive(secret, purpose):
    return hmac.digest(secret, b"kopfkino " + purpose, "sha256")


def id_of(secret):
    return derive(secret, b"id")[:8]


def code_of(secret):
    """The key for people: 28 letters and digits in groups of four; the last ones catch typing errors."""
    number = int.from_bytes(secret + derive(secret, b"code")[:1] + b"\0", "big") >> 4  # 140 bits
    text = "".join(LETTERS[number >> 5 * i & 31] for i in range(27, -1, -1))
    return "-".join(text[i:i + 4] for i in range(0, 28, 4))


def secret_of(code):
    text = "".join(x for x in code.upper() if x.isalnum()).translate(str.maketrans("ILO", "110"))
    if len(text) != 28 or any(x not in LETTERS for x in text):
        raise TresorError("Der Schlüssel hat 28 Buchstaben und Ziffern in sieben Vierergruppen.")
    number = 0
    for x in text:
        number = number << 5 | LETTERS.index(x)
    secret = (number << 4).to_bytes(18, "big")[:16]
    if code_of(secret).replace("-", "") != text:
        raise TresorError("Da ist ein Tippfehler im Schlüssel.")
    return secret


def key_id(path):
    """The id of the key a file was encrypted with, or None for a normal file."""
    with open(path, "rb") as file:
        head = file.read(len(MAGIC) + 8)
    return head[len(MAGIC):] if head.startswith(MAGIC) and len(head) == len(MAGIC) + 8 else None


class Tresor:
    """The keys and the password in one small file. It is useless on another computer."""

    def __init__(self, path):
        self.path, self.busy = path, threading.RLock()
        self.secrets = {}  # id: secret, only what Windows handed out
        self.saved = {"current": "", "keys": {}, "password": None}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as file:
                self.saved.update(json.load(file))
        self.entropy = b""
        self.locked = bool(self.saved["password"])
        if not self.locked:
            self.fetch()

    def fetch(self):
        for name, value in self.saved["keys"].items():
            secret = guard(crypt32.CryptUnprotectData, base64.b64decode(value), self.entropy)
            if secret and id_of(secret).hex() == name:
                self.secrets[name] = secret

    def save(self):
        for name, secret in self.secrets.items():
            kept = guard(crypt32.CryptProtectData, secret, self.entropy)
            if not kept:
                raise TresorError("Windows hat den Schlüssel nicht gespeichert.")
            self.saved["keys"][name] = base64.b64encode(kept).decode()
        new = self.path + ".neu"
        with open(new, "w", encoding="utf-8") as file:
            json.dump(self.saved, file, indent=1)
            file.flush()
            os.fsync(file.fileno())
        os.replace(new, self.path)

    @property
    def ready(self):
        return self.saved["current"] in self.secrets

    # Keys
    def create(self):
        """A new key, unless there is one already: the pictures encrypted with that one still need it."""
        with self.busy:
            if not self.saved["current"]:
                secret = secrets.token_bytes(16)
                name = id_of(secret).hex()
                self.secrets[name], self.saved["current"] = secret, name
                self.save()
            return self.code()

    def code(self):
        if not self.ready:
            raise TresorError("Der Schlüssel fehlt.")
        return code_of(self.secrets[self.saved["current"]])

    def recover(self, code, wanted):
        """Takes a key typed in again. wanted: ids of keys the pictures need, so no wrong one is accepted."""
        secret = secret_of(code)
        name = id_of(secret).hex()
        with self.busy:
            if name not in self.saved["keys"] and name not in wanted:
                raise TresorError("Dieser Schlüssel gehört nicht zu deinen Bildern.")
            self.secrets[name] = secret
            if not self.ready:
                self.saved["current"] = name
            self.save()

    # Password
    def stretch(self, password, salt):
        return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=2**26)

    def check(self, password):
        kept = self.saved["password"]
        long = self.stretch(password, bytes.fromhex(kept["salt"]))
        return long if hmac.compare_digest(derive(long, b"check").hex(), kept["check"]) else None

    def unlock(self, password):
        with self.busy:
            long = self.check(password)
            if not long:
                return False
            self.entropy, self.locked = derive(long, b"entropy"), False
            self.fetch()
            return True

    def unlock_with_code(self, code):
        """For a forgotten password: whoever has the key could read the pictures anyway. The password is gone afterwards."""
        secret = secret_of(code)
        name = id_of(secret).hex()
        with self.busy:
            if name not in self.saved["keys"]:
                raise TresorError("Dieser Schlüssel gehört nicht zu diesem Kopfkino.")
            self.saved["password"], self.entropy, self.locked = None, b"", False
            self.secrets[name] = secret
            self.save()

    def set_password(self, password):
        """An empty one removes it. With a password Windows only hands out the keys together with it."""
        with self.busy:
            if self.locked:
                raise TresorError("Kopfkino ist gesperrt.")
            before = dict(self.saved), self.entropy
            try:
                if password:
                    salt = secrets.token_bytes(16)
                    long = self.stretch(password, salt)
                    self.saved["password"], self.entropy = {"salt": salt.hex(), "check": derive(long, b"check").hex()}, derive(long, b"entropy")
                else:
                    self.saved["password"], self.entropy = None, b""
                self.save()
            except BaseException:
                self.saved, self.entropy = before
                raise

    # Pictures
    def encrypt(self, data):
        if not self.ready:
            raise TresorError("Der Schlüssel zum Verschlüsseln fehlt.")
        secret = self.secrets[self.saved["current"]]
        # Taken from the content: the same picture gives the same file, so ComfyUI notices that it did not change
        nonce = hmac.digest(derive(secret, b"nonce"), data, "sha256")[:12]
        head, tag = MAGIC + id_of(secret), ctypes.create_string_buffer(16)
        return head + nonce + (lambda body: tag.raw + body)(gcm(bcrypt.BCryptEncrypt, derive(secret, b"aes"), nonce, data, head, tag))

    def decrypt(self, data):
        if not data.startswith(MAGIC):
            return data
        at = len(MAGIC) + 8
        secret = self.secrets.get(data[len(MAGIC):at].hex())
        if not secret:
            raise TresorError("Kopfkino ist gesperrt." if self.locked else "Für dieses Bild fehlt der Wiederherstellungsschlüssel. Das Zahnrad oben rechts fragt danach.")
        return gcm(bcrypt.BCryptDecrypt, derive(secret, b"aes"), data[at:at + 12], data[HEAD:], data[:at], ctypes.create_string_buffer(data[at + 12:HEAD], 16))

    def read(self, path):
        with open(path, "rb") as file:
            return self.decrypt(file.read())

    def convert(self, path, encrypted):
        """Rewrites one file; False if it already is as wanted. The old file is only replaced by a new one that was read back."""
        if bool(key_id(path)) == encrypted:
            return False
        with open(path, "rb") as file:
            old = file.read()
        new = (self.encrypt if encrypted else self.decrypt)(old)
        self.replace(path, new, old if encrypted else new)
        return True

    def replace(self, path, new, plain):
        """Puts new content into a file, which must give plain when read back. Until then the old file stays; its time is kept."""
        times, copy = os.stat(path), path + ".neu"
        try:
            with open(copy, "wb") as file:
                file.write(new)
                file.flush()
                os.fsync(file.fileno())
            with open(copy, "rb") as file:
                back = file.read()
            if back != new or self.decrypt(back) != plain:
                raise TresorError("Die neue Datei ließ sich nicht lesen.")
            os.utime(copy, ns=(times.st_atime_ns, times.st_mtime_ns))  # the page sorts by it
            for attempt in range(10):
                try:
                    os.replace(copy, path)
                    return
                except PermissionError:  # the page is just loading it
                    if attempt == 9:
                        raise
                    time.sleep(.2)
        finally:
            if os.path.exists(copy):
                os.remove(copy)
