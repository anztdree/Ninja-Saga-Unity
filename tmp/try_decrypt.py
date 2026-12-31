#!/usr/bin/env python3
"""Try KDF/cipher variations against an OpenSSL 'Salted__' encrypted blob.

Usage: python3 try_decrypt.py <encrypted file> <candidate password> [...]
Tests classic EVP_BytesToKey (md5/sha1/sha256), PBKDF2 variants, and raw-hash
key derivations with AES-256/128-CBC, decrypting just the first blocks and
checking for common archive magic bytes.
"""
import hashlib
import sys

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

MAGICS = {
    b"PK\x03\x04": "ZIP",
    b"PK\x05\x06": "ZIP(empty)",
    b"\x1f\x8b": "GZIP",
    b"7z\xbc\xaf\x27\x1c": "7Z",
    b"BZh": "BZIP2",
    b"\x7fELF": "ELF",
    b"Rar!\x1a\x07": "RAR",
    b"SQLite format 3\x00": "SQLITE",
    b"ustar": "TAR(ustar)",
    b"<!DO": "HTML",
    b"#!/u": "SHEBANG",
    b"NSO": "NSO1?",
}


def evp_bytes_to_key(digest, password, salt, key_len, iv_len):
    d = b""
    prev = b""
    while len(d) < key_len + iv_len:
        prev = hashlib.new(digest, prev + password + salt).digest()
        d += prev
    return d[:key_len], d[key_len:key_len + iv_len]


def check_magic(data):
    for m, name in MAGICS.items():
        if data.startswith(m):
            return name
    if b"ustar" in data[:600]:
        return "TAR(ustar@offset)"
    printable = sum(1 for b in data[:64] if 32 <= b < 127 or b in (9, 10, 13))
    if printable >= 60:
        return f"TEXT({printable}/64 printable)"
    return None


def try_decrypt(blob, password):
    salt = blob[8:16]
    data = blob[16:144]  # first 128 encrypted bytes
    results = []
    for digest in ("md5", "sha1", "sha256", "sha512"):
        for key_len, iv_len, label in ((32, 16, "aes256cbc"), (16, 16, "aes128cbc")):
            # 1. classic EVP_BytesToKey
            key, iv = evp_bytes_to_key(digest, password, salt, key_len, iv_len)
            dec = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
            out = dec.update(data)
            m = check_magic(out)
            if m:
                results.append(f"HIT EVP-KDF {digest} {label}: {m}")
            # 2. PBKDF2 (openssl -pbkdf2), iv derived from same stream
            for iters in (1, 1000, 10000):
                raw = hashlib.pbkdf2_hmac(digest.replace("sha1", "sha1"), password, salt, iters, key_len + iv_len)
                key, iv = raw[:key_len], raw[key_len:]
                dec = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
                out = dec.update(data)
                m = check_magic(out)
                if m:
                    results.append(f"HIT PBKDF2 {digest} {label} iter={iters}: {m}")
    # 3. raw hash key + salted iv combos
    h = hashlib.sha1(password).digest()
    key, iv = h + b"\x00" * 12, salt + b"\x00" * 8
    dec = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    m = check_magic(dec.update(data))
    if m:
        results.append(f"HIT SHA1(pw) key: {m}")
    return results


def main():
    path = sys.argv[1]
    passwords = [p.encode() for p in sys.argv[2:]]
    blob = open(path, "rb").read(1024)
    assert blob.startswith(b"Salted__"), "not salted format"
    for pw in passwords:
        hits = try_decrypt(blob, pw)
        for h in hits:
            print(f"pw={pw.decode()!r}: {h}")
    print("done")


if __name__ == "__main__":
    main()
