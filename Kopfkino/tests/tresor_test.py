"""The vault alone: keys, password, recovery and files. Called by test.py."""
import os
import shutil
import sys
import tempfile

from nachbau import APP, png

sys.path.insert(0, str(APP))
import tresor
from tresor import HEAD, MAGIC, Tresor, TresorError, code_of, derive, key_id, secret_of


def refused(call, *values):
    try:
        call(*values)
    except TresorError:
        return True
    return False


def check():
    folder = tempfile.mkdtemp(prefix="kopfkino-test-")
    try:
        where = os.path.join(folder, "tresor.json")
        t = Tresor(where)
        assert not t.ready and not t.locked and refused(t.encrypt, b"x")
        code = t.create()
        assert t.create() == code, "a second key would make the pictures of the first one unreadable"
        secret = t.secrets[t.saved["current"]]
        assert secret_of(code) == secret == secret_of(code.lower().replace("-", " ").replace("0", "o").replace("1", "l"))
        for i in range(500):
            x = os.urandom(16)
            assert secret_of(code_of(x)) == x
        wrong = code[:-1] + ("A" if code[-1] != "A" else "B")
        assert refused(secret_of, wrong) and refused(secret_of, code[:-1]) and refused(secret_of, "")

        # Files
        picture = png(300, 200, {"geheim": {"inputs": {"text": "Strand"}}})
        for data in (picture, b"", os.urandom(3_000_000)):
            sealed = t.encrypt(data)
            assert t.decrypt(sealed) == data and sealed == t.encrypt(data) and len(sealed) == HEAD + len(data)
        sealed = t.encrypt(picture)
        assert b"Strand" not in sealed and b"PNG" not in sealed
        for at in (len(MAGIC) + 9, HEAD - 1, HEAD, len(sealed) - 1):
            assert refused(t.decrypt, sealed[:at] + bytes([sealed[at] ^ 1]) + sealed[at + 1:]), f"changed at {at}"
        assert refused(t.decrypt, sealed[:HEAD - 3]) and refused(t.decrypt, sealed[:-1])
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            at = len(MAGIC) + 8
            assert AESGCM(derive(secret, b"aes")).decrypt(sealed[at:at + 12], sealed[HEAD:] + sealed[at + 12:HEAD], sealed[:at]) == picture, "not the standard AES-GCM"
        except ImportError:
            pass
        path = os.path.join(folder, "bild.png")
        with open(path, "wb") as file:
            file.write(picture)
        os.utime(path, ns=(10**18, 10**18 + 100))
        assert t.convert(path, True) and not t.convert(path, True) and key_id(path) and t.read(path) == picture
        assert os.stat(path).st_mtime_ns == 10**18 + 100
        # A failing disk must never cost the picture
        real = os.replace
        os.replace = lambda *x: (_ for _ in ()).throw(OSError("voll"))
        try:
            t.convert(path, False)
            raise AssertionError
        except OSError:
            pass
        finally:
            os.replace = real
        assert t.read(path) == picture and sorted(os.listdir(folder)) == ["bild.png", "tresor.json"]
        assert t.convert(path, False) and open(path, "rb").read() == picture and t.read(path) == picture
        t.convert(path, True)

        # Starting again, with and without a password
        assert Tresor(where).read(path) == picture
        t.set_password("Sommer 2026ß")
        t = Tresor(where)
        assert t.locked and not t.secrets and refused(t.read, path) and refused(t.set_password, "x")
        assert not t.unlock("sommer 2026ß") and t.locked and not t.secrets
        assert t.unlock("Sommer 2026ß") and t.read(path) == picture
        t.set_password("neu")
        t = Tresor(where)
        assert not t.unlock("Sommer 2026ß") and t.unlock("neu") and t.ready
        t = Tresor(where)
        assert refused(t.unlock_with_code, code_of(os.urandom(16))) and t.locked
        t.unlock_with_code(code)
        assert t.read(path) == picture and not Tresor(where).locked, "the forgotten password is gone"

        # Another computer: the file is there, but Windows does not know the key
        real = tresor.guard
        tresor.guard = lambda call, *x: None if call is tresor.crypt32.CryptUnprotectData else real(call, *x)
        try:
            t = Tresor(where)
            assert not t.ready and refused(t.read, path) and refused(t.encrypt, b"x")
            assert refused(t.recover, code_of(os.urandom(16)), set())
            t.recover(code, set())
        finally:
            tresor.guard = real
        assert Tresor(where).read(path) == picture
        # Only the pictures came back, and a new key exists already
        os.remove(where)
        t = Tresor(where)
        t.create()
        assert refused(t.read, path) and refused(t.recover, code, set())
        t.recover(code, {key_id(path).hex()})
        t = Tresor(where)
        assert t.read(path) == picture and t.code() != code, "both keys work, the new one stays"
    finally:
        shutil.rmtree(folder)


if __name__ == "__main__":
    check()
    print("ok")
