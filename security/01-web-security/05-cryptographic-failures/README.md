# Cryptographic Failures: What to Use Today, and How to Use It (OWASP A04:2025)

> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** Python 3.13 and 3.15 (standard library only); OpenSSL 3.x through `ssl`

## What you will build

You build three small security tools. All of them use the Python standard library.

1. **A signed token library.** It uses HMAC-SHA-256, key identifiers, key rotation, an expiry time, and a constant-time check.
2. **HKDF (HMAC-based Key Derivation Function, RFC 5869) from scratch.** You prove it with the test vectors of the RFC.
3. **A configuration auditor.** It reads a settings file and reports weak crypto choices, such as an old TLS version, ECB mode, a fixed nonce, or a key in the file. It has ten rules with ids `W001` to `W010`.

You also write one function that builds a safe TLS client context. The starter code has a weak version that turns off certificate checks.

The Python standard library has no authenticated encryption (AEAD). The module teaches AEAD in the theory sections, with short examples that use the `cryptography` package. The tests do not need that package.

## What you will learn

- Choose current algorithms: AEAD, SHA-2, HMAC, HKDF, and password hashing. Name the ones to avoid.
- Use random numbers, keys, and nonces correctly.
- Design key management: separate keys, rotation, key identifiers, and envelope encryption.
- Build and check a signed token without common mistakes.
- Configure TLS with the Mozilla guidelines, and know what each setting does.
- Explain the post-quantum standards (FIPS 203, 204, 205) and "harvest now, decrypt later".
- Review a configuration for weak cryptography.

## Before you start

Prerequisites (skills):

- You can write Python functions, classes, and dataclasses.
- You know what a hash, a key, and a byte string are.
- You have seen HTTPS in a browser.

Setup:

1. Install Python 3.13 or newer and GNU Make. No package is needed.
2. Open a terminal in the module folder.
3. Run the tests in `project/`. Most of them fail.
4. Edit `project/src/cryptolab.py`. Search for `TODO(`.
5. Run the tests again. Repeat until the last line shows `0 failed`.

```sh
cd project
make test
```

The folder `solution/` holds the complete code.

## 1. Cryptographic failures in the Top 10

OWASP names the category A04:2025 Cryptographic Failures. The page maps 32 weakness types (CWEs). They fall in four groups:

- **Missing or weak encryption:** cleartext transmission (CWE-319), too short a key (CWE-326), downgrade of the algorithm (CWE-757).
- **Broken algorithms and hashing:** a broken algorithm (CWE-327), a password hash with too little effort (CWE-916), unsalted hashes (CWE-759, CWE-760).
- **Key and certificate handling:** a hard-coded key (CWE-321), key management errors (CWE-320), a certificate chain that is not checked (CWE-296), a signature that is not checked (CWE-347).
- **Randomness and nonces:** predictable values (CWE-330, CWE-338), a nonce or key used twice (CWE-323).

The root cause is rarely a broken algorithm. It is nearly always a wrong use: a fixed nonce, a key in the code, a check that was never made. This is why the rule of the field is: do not invent cryptography, and use a high-level, well-tested library in the way its documentation shows.

## 2. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| OWASP Top 10:2025 A04:2025 | Cryptographic Failures | Whole module |
| CWE-327, CWE-328 | Broken or risky algorithm; reversible one-way hash | Sections 3, 4, 9 |
| CWE-323, CWE-329 | Nonce or key reuse; non-random IV | Section 4 |
| CWE-330, CWE-338 | Predictable random values | Section 5 |
| CWE-321, CWE-320 | Hard-coded key; key management errors | Sections 6, 7; Tasks 3 and 7 |
| CWE-347 | Signature not properly verified | Section 8; Tasks 1 and 2 |
| CWE-326, CWE-757, CWE-319 | Weak key size; downgrade; cleartext transport | Section 10; Tasks 6, 7, 8 |
| OWASP Cryptographic Storage Cheat Sheet | AES-GCM, nonces, key management, envelope encryption | Sections 4 to 7 |
| OWASP Transport Layer Security Cheat Sheet | TLS 1.3, AEAD suites, HSTS, certificates | Section 10 |
| Mozilla Server Side TLS guidelines 5.7 | Modern, Intermediate, Old profiles | Section 10 |
| RFC 5869 | HKDF | Section 6; Tasks 4 and 5 |
| NIST FIPS 203, 204, 205 | ML-KEM, ML-DSA, SLH-DSA | Section 11 |

## 3. What to use today

| Need | Use | Avoid |
|---|---|---|
| Encrypt data | AEAD: AES-256-GCM or ChaCha20-Poly1305 | ECB mode, unauthenticated CBC or CTR, DES, 3DES, RC4 |
| Hash data | SHA-256, SHA-384, SHA-512, SHA-3 | MD5, SHA-1 (collisions) |
| Message authentication | HMAC-SHA-256, or an AEAD tag | A plain hash of key plus message |
| Password storage | Argon2id, scrypt, PBKDF2 (with the OWASP parameters) | A fast hash, even with a salt |
| Derive keys | HKDF (from a strong secret); a password hash (from a password) | Using a password directly as a key |
| Random values | The CSPRNG of the OS (`secrets`, `os.urandom`) | `random`, timestamps, counters, UUID version 1 |
| Key exchange and signatures | ECDHE with X25519 or P-256; Ed25519 or ECDSA; RSA at 2048 bits or more | RSA with no padding, static RSA key transport |
| Transport | TLS 1.3 (TLS 1.2 for compatibility) | SSL, TLS 1.0, TLS 1.1 |

OWASP says to use AES with at least 128-bit keys, 256-bit preferred, in an authenticated mode such as GCM or CCM. If only CTR or CBC is possible, add a separate MAC in the encrypt-then-MAC order.

Important rule: a cipher that does not authenticate lets an attacker change the data without detection. A padding oracle attack on CBC is a known result of this fault. An AEAD detects every change.

## 4. AEAD, nonces, and associated data

An AEAD encrypts and authenticates in one call. It takes a key, a nonce, the plaintext, and optional associated data. The associated data is not encrypted, but the tag covers it. Use it to bind a ciphertext to its context, such as a record id or a version. The decrypt call fails with an exception if anything changed.

```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

key = AESGCM.generate_key(bit_length=256)
aead = AESGCM(key)
nonce = os.urandom(12)
aad = b"invoice:42"
ciphertext = aead.encrypt(nonce, b"amount=100", aad)
plaintext = aead.decrypt(nonce, ciphertext, aad)
```

The call `aead.decrypt(nonce, ciphertext, b"invoice:43")` raises `InvalidTag`. The data cannot move to another record.

Nonce rules:

- **Never use the same nonce twice with the same key.** For AES-GCM, a repeat reveals the XOR of the two plaintexts and lets an attacker forge messages. This is CWE-323, and it is the most common AEAD error.
- A 96-bit random nonce is safe for a limited number of messages for each key. NIST SP 800-38D limits the number of invocations with random nonces. Rotate the key before the limit. Use a counter nonce when you can keep the state safe. The nonce does not need to be secret. Store it with the ciphertext.
- If nonce reuse is a risk in your design (many writers, no shared counter), use a misuse-resistant mode (AES-GCM-SIV, RFC 8452) or a library that makes the nonce for you.
- The `cryptography` package gives high-level recipes (`Fernet`) that handle the nonce and the format. Use them if you have no special need.

The examples in this section use the `cryptography` package. The tests of the module do not use it.

## 5. Random numbers

All keys, nonces, salts, session identifiers, and reset tokens need unpredictable values. The `random` module of Python is a Mersenne Twister. A short run of its output reveals its state. Use `secrets` (it uses the OS generator):

```python
import secrets

key = secrets.token_bytes(32)
token = secrets.token_urlsafe(32)
```

Never make a key from a password, a name, or a timestamp. Do not use UUID version 1 as a secret. It holds the time and the machine. If you need a key from a password, use a password hashing function (see section 6). The OWASP cheat sheet gives the same advice: generate keys with a CSPRNG.

## 6. Keys: derive, separate, store, rotate

### Key derivation (HKDF)

HKDF (RFC 5869) turns one strong secret into many keys. It has two steps:

1. **Extract.** `PRK = HMAC-Hash(salt, IKM)`. IKM is the input key material. An empty salt means a string of zero bytes as long as the hash output.
2. **Expand.** `T(i) = HMAC-Hash(PRK, T(i-1) | info | i)`, where `i` is one byte, from 1. The output is the first `L` bytes of `T(1) | T(2) | ...`. The limit is `L <= 255 * HashLen`. For SHA-256, this is 8,160 bytes.

```python
def hkdf_extract(salt, ikm):
    if not salt:
        salt = bytes(HASH_LEN)
    return hmac.new(salt, ikm, hashlib.sha256).digest()

def hkdf_expand(prk, info, length):
    if length < 0 or length > 255 * HASH_LEN:
        raise ValueError("bad output length")
    output = b""
    block = b""
    counter = 1
    while len(output) < length:
        block = hmac.new(prk, block + info + bytes([counter]), hashlib.sha256).digest()
        output += block
        counter += 1
    return output[:length]
```

Use a different `info` text for each purpose, for example `b"enc"` and `b"mac"`. Then one master secret gives separate keys, and a leak of one key does not give the other. HKDF is for strong input secrets. It is not a password hash. For passwords, use Argon2id, scrypt, or PBKDF2 with the OWASP parameters.

The RFC 5869 Appendix A test case 1 has `IKM = 0x0b` repeated 22 times, `salt = 0x000102...0c`, `info = 0xf0...f9`, and `L = 42`. The first output starts with `3cb25f25faac`. The tests check the full values for cases 1 and 3.

### Separate keys by purpose

Use one key for one purpose. Do not use the same key for encryption and signing, and do not use the same key in two products. Give each key an identifier and a purpose.

### Store keys outside the code

OWASP says: never hard-code keys or commit them. Keep them in a hardware security module (HSM), a cloud key management service (KMS), or a secret vault. Restrict the permissions of key files. Keep keys apart from the data they protect. The auditor of this module reports a literal key value in a settings file (rule `W008`).

### Envelope encryption

With envelope encryption, a data encryption key (DEK) encrypts the data. A key encryption key (KEK) encrypts the DEK. The KEK stays in the KMS or HSM and never leaves it. You store the wrapped DEK next to the data.

```python
dek = AESGCM.generate_key(256)
wrapped = AESGCM(kek).encrypt(nonce1, dek, b"key-id:kek-1")
body = AESGCM(dek).encrypt(nonce2, record, b"record:7")
```

Advantages: you can rotate the KEK by re-wrapping small DEKs, and not by re-encrypting all data. A DEK for each record limits the damage of one leak. The KMS keeps an audit log of KEK use. In a cloud, the KMS does the wrap step through an API call.

### Rotation

Rotate a key when you suspect a leak, at the end of its crypto period, and before it reaches a usage limit. Plan rotation before you need it. A key identifier in the data makes rotation possible: new data uses the new key, and old data names the old key. When all old data is re-encrypted or has expired, retire the old key.

## 7. Signed tokens with HMAC

A signed token proves that the server made a value and that nobody changed it. It does not hide the value. The lab format has four parts, separated by dots:

```text
v1.<key id>.<base64url JSON claims>.<base64url HMAC-SHA-256 tag>
```

The tag covers the first three parts, as text. The key identifier is inside the tagged text, so an attacker cannot move a token to another key. The version prefix lets you change the format later without confusion.

```python
def sign_token(keyring, claims, now, ttl=900):
    payload = dict(claims)
    payload["iat"] = int(now)
    payload["exp"] = int(now) + int(ttl)
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    signing_input = f"v1.{keyring.active}.{b64url_encode(raw)}"
    tag = _mac(keyring.keys[keyring.active], signing_input)
    return f"{signing_input}.{b64url_encode(tag)}"
```

Rules for the verifier:

1. **Parse strictly.** Four parts, a known version, ASCII only, valid base64url.
2. **Find the key from a trusted list.** An unknown key identifier is an error. Never let the token choose the algorithm.
3. **Check the tag before you parse the payload.** Use `hmac.compare_digest`. A plain `==` compare can leak timing information.
4. **Then check the claims.** `exp` must be in the future. `iat` must not be in the future (with a small `leeway` for clock error). Check the type: a string `"9999999999"` is not an integer.
5. **Give the caller one error type.** The code has a `reason` for logs. Show the user a generic message.
6. **Keys are 32 bytes or more** and come from `secrets`. The keyring refuses short keys.

During rotation, the keyring holds the new active key and the old keys. Old tokens still verify. When the old tokens have expired, retire the old key.

If you need a standard format with many parties, use JSON Web Signature or a PASETO library. Check the algorithm list, the key, the issuer, and the audience. Do not accept `alg: none`. Use a maintained library and the guidance of RFC 8725.

## 8. Common mistakes in code

| Mistake | Why it fails | Fix |
|---|---|---|
| ECB mode | Equal blocks give equal ciphertext, so patterns show | An AEAD mode |
| A fixed or repeated nonce | Reveals plaintext relations, allows forgery | A fresh random nonce, or a counter |
| Encryption without a tag | Data can be changed without detection | AEAD, or encrypt-then-MAC |
| `hash(key + message)` as a MAC | Length extension on Merkle-Damgard hashes | HMAC |
| `==` for tags and tokens | Timing leak | `hmac.compare_digest` |
| MD5 or SHA-1 for integrity | Collision attacks | SHA-256 or better |
| A key in the source or in the image | Anyone with the code has the key | KMS, vault, or a file with restricted permissions |
| A home-made cipher or protocol | No review, no proof | A standard protocol and a library |
| `random` for secrets | Predictable | `secrets` |
| Disabled certificate check (`verify=False`) | A network attacker can read and change traffic | Fix the trust store; never disable the check |
| Hash of a low-entropy value, such as a phone number, as an "anonymous" id | Attackers try all values | A keyed HMAC with a secret key, or remove the field |

## 9. The configuration auditor

The task of the lab is a detector for weak choices in a file with lines like `key = value`. A detector is a good code review tool. It is a list of rules with ids, and each rule has a short test.

| Rule | Finding | Rule detail |
|---|---|---|
| W001 | Old TLS version | `tls_min_version` is SSLv2, SSLv3, TLSv1.0, or TLSv1.1 |
| W002 | Weak cipher | A cipher name has the word RC4, 3DES, DES, NULL, EXPORT, MD5, or ANON |
| W003 | Weak hash | `hash` or `password_hash` is md4, md5, or sha1 |
| W004 | ECB mode | `cipher_mode` or `cipher` has the word `ecb` |
| W005 | Short key | `rsa_bits` below 2048, or `aes_key_bits` below 128 |
| W006 | Fixed IV or nonce | `iv` or `nonce` has a literal value |
| W007 | Certificate check off | `verify_tls` is false, off, no, or 0 |
| W008 | Key in the file | A `*_key` setting has a literal value (not `env:`, `file:`, `vault:`, or `${`) |
| W009 | Few KDF iterations | `pbkdf2_iterations` below 600000 |
| W010 | Weak random source | `rng` is `random`, `Math.random`, or `mt19937` |

The function `parse_config` skips blank lines, comment lines (`#` or `;`), and section lines (`[name]`). A weak line in a comment gives no finding. Keys are not case sensitive. The result is a list of `Finding` objects, sorted by line.

Note on the rules: the auditor looks at names and values only. It cannot know what the program does. A rule gives a hint for a person to check. Keep the false-positive rate low, or people stop reading the report. This is why the rule `W005` uses `rsa_bits` and not a general `key_size`: a `key_size = 128` for AES is fine.

## 10. TLS: transport protection

Transport Layer Security (TLS) protects data on the network. Use it for every connection that carries private data, including connections inside your own network. The OWASP A04:2025 page asks for TLS 1.2 or later with forward secrecy, and HTTPS with HSTS.

The Mozilla Server Side TLS guidelines (version 5.7) have three profiles:

| Profile | TLS versions | Certificates | Use it when |
|---|---|---|---|
| Modern | TLS 1.3 only | ECDSA | All clients support TLS 1.3 |
| Intermediate | TLS 1.2 and TLS 1.3 | ECDSA or RSA | The default for general services |
| Old | TLS 1.0 to 1.3, with CBC suites | RSA | Only for very old clients that you must support |

Modern has the three TLS 1.3 suites (`TLS_AES_128_GCM_SHA256`, `TLS_AES_256_GCM_SHA384`, `TLS_CHACHA20_POLY1305_SHA256`). Intermediate adds nine TLS 1.2 suites with ECDHE and AEAD, and DHE with RSA. All three profiles list an HSTS minimum age of 63072000 seconds (two years).

More points from the OWASP Transport Layer Security Cheat Sheet:

- Disable SSL, TLS 1.0, and TLS 1.1 (RFC 8996). Disable TLS compression (the CRIME attack).
- Use AEAD suites. In TLS 1.2, use ECDHE (forward secrecy) and avoid CBC. Disable NULL, anonymous, and EXPORT suites, and static RSA key exchange.
- Keep TLS 1.3 0-RTT early data off unless you accept replay.
- Send `Strict-Transport-Security`. Redirect HTTP to HTTPS first with a 301 response. API-only endpoints should refuse plain HTTP.
- Use ECDSA P-384 or RSA of at least 2048 bits. Use CAA records. Automate certificate renewal (for example with ACME), as the allowed lifetime of public certificates gets shorter.
- Offer the hybrid post-quantum key exchange group `X25519MLKEM768` first (see section 11).

### Clients

A client has the other half of the duty. It must check that the certificate chain is valid and that the certificate matches the host name. The Python function `ssl.create_default_context()` does this: `verify_mode` is `CERT_REQUIRED`, `check_hostname` is on, and the minimum version is TLS 1.2 since Python 3.10. The documentation warns that these defaults may change, so an application with a strict need should set its own limits:

```python
def client_context(modern=False):
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_3 if modern else ssl.TLSVersion.TLSv1_2
    return context
```

The shortcut that developers use when a test server has a self-signed certificate is `ssl._create_unverified_context()` or `verify=False` in an HTTP library. This turns off the one check that makes TLS useful. Instead, add the test certificate authority to the trust store of the test (`cafile=`).

## 11. Post-quantum cryptography

A large quantum computer would break RSA, finite-field Diffie-Hellman, and elliptic curve cryptography. Symmetric algorithms and hashes lose only part of their strength (use 256-bit keys and 256-bit or longer hashes).

The threat that exists today is "harvest now, decrypt later". An attacker records encrypted traffic or stolen data now and decrypts it when a quantum computer is ready. Data that must stay secret for many years is at risk now. A signature attack needs a quantum computer at the time of use, so the change for signatures is less urgent than the change for key exchange. Long-lived signatures, such as firmware and root certificates, still need a plan.

NIST published the first three post-quantum standards on 13 August 2024:

| Standard | Algorithm | Use |
|---|---|---|
| FIPS 203 | ML-KEM (Module-Lattice-Based Key-Encapsulation Mechanism) | Key establishment |
| FIPS 204 | ML-DSA (Module-Lattice-Based Digital Signature) | Digital signatures |
| FIPS 205 | SLH-DSA (Stateless Hash-Based Digital Signature) | Digital signatures; hash-based backup |

A fourth signature standard, FN-DSA (FIPS 206), and the code-based key encapsulation method HQC (selected in March 2025) are later work. Check the NIST page for their final status. This module did not confirm that they are final.

What to do now:

1. **Make an inventory** of where you use public-key cryptography, with the data lifetime for each use.
2. **Use hybrid key exchange for TLS.** The group `X25519MLKEM768` combines a classical and a post-quantum exchange. The OWASP cheat sheet lists it first. OWASP A04:2025 asks that high-risk systems are protected by the end of 2030.
3. **Design for agility.** Keep the algorithm name and the key identifier in your formats (like the `v1` and key id in the lab token). Then you can change them without a redesign.
4. **Use library defaults.** Do not implement ML-KEM yourself. Wait for a maintained library and for your TLS stack to support it.
5. **Follow the NIST transition plan.** NIST IR 8547 (final version after the draft of November 2024) describes how and when quantum-vulnerable algorithms are retired. Read the final text for the dates. This module does not quote the years.

## Coming from another language

- **Java:** `javax.crypto.Cipher` with `AES/GCM/NoPadding`, `SecureRandom`, and `MessageDigest.isEqual` for a constant-time compare.
- **JavaScript (Node.js):** `crypto.randomBytes`, `crypto.createCipheriv('aes-256-gcm', ...)`, `crypto.timingSafeEqual`.
- **Go:** `crypto/cipher` (`NewGCM`), `crypto/rand`, `crypto/subtle.ConstantTimeCompare`.
- **Rust:** the RustCrypto `aes-gcm` crate, the `rand` crate with `OsRng`, and the `subtle` crate.

## Project tasks

All code is in `project/src/cryptolab.py`. Task `n` is the line `TODO(n)`.

1. **`sign_token`.** Add `iat` and `exp`. Encode compact JSON. Sign `v1.<kid>.<body>` with `_mac`.
2. **`verify_token`.** Parse strictly. Look up the key. Compare the tag in constant time. Then check the claims. Raise `TokenError` with a reason: `format`, `version`, `unknown_key`, `signature`, `expired`, or `claims`.
3. **`Keyring`.** Check the key length and the key id. `rotate` keeps old keys. `retire` refuses the active key.
4. **`hkdf_extract`.** Use HMAC-SHA-256. Treat an empty salt as zero bytes.
5. **`hkdf_expand`.** Chain the blocks with a counter byte. Refuse a length above `255 * HASH_LEN`. Pass the RFC vectors.
6. **`_tls_rules`.** Write the rules `W001` to `W004`.
7. **`_key_rules`.** Write the rules `W005` to `W010`.
8. **`client_context`.** Start from `ssl.create_default_context()`. Set the minimum version. Keep the checks on.

## Run the tests

```sh
cd solution
make test
```

The solution prints `41 passed, 0 failed`. The starter prints `6 passed, 35 failed`. The test folders are the same. When a test fails, `make` ends with an error exit code, and the summary line comes just before the `make` error line.

## Common mistakes

- Using AES-GCM with a counter in memory that restarts at 0 after a restart of the program.
- Comparing a MAC or a token with `==`.
- Putting the algorithm choice in the token and trusting it.
- Signing the payload but not the key identifier or the version.
- Making a key from `random` or from a hash of a password with one SHA-256 round.
- Keeping one key for all time. A key with no rotation plan is a future incident.
- Turning off certificate checks "for the test" and shipping the change.
- Writing a rule in the auditor that flags too many safe lines.

## Going further

- Add a rule `W011` for `ssl_protocols` lists that still contain `TLSv1` or `TLSv1.1` (a list in the Nginx style).
- Build an envelope encryption class with a fake in-memory KMS and the `cryptography` package. Test that a changed associated data fails.
- Create a self-signed certificate with the `openssl` command in a temporary folder. Write a loopback TLS handshake test. Check that the default client rejects the certificate and that a client with `cafile=` accepts it.
- Add a `aud` (audience) claim to the token. Make `verify_token` take the expected audience and reject other values.

## Verification status

- `make test` in `solution/` with Python 3.13.5: `41 passed, 0 failed`.
- `make test` in `project/` with Python 3.13.5: `6 passed, 35 failed` (exit code not 0).
- `diff -r project/tests solution/tests`: no difference.
- `python3 tests/run_tests.py` in the `python:3.15-slim` image (Python 3.15.3, no network): `41 passed, 0 failed` in `solution/`, `6 passed, 35 failed` in `project/`.
- The HKDF test vectors (RFC 5869 cases 1 and 3) pass. The values come from the RFC page that the authors read.
- NOT RUN: the code examples in sections 4 and 6 that use the `cryptography` package. The install in this environment failed with a TLS certificate error from a network proxy, and the authors did not turn off certificate checks. The calls follow the documented API (`AESGCM`, `generate_key`, `encrypt`, `decrypt`).
- NOT RUN: a live TLS handshake. The tests check the settings of the context only.

## Sources

- https://top10.owasp.org/2025/A04_2025-Cryptographic_Failures/ — 32 mapped CWEs in four groups, and the prevention points: TLS 1.2 or later with forward secrecy, HSTS, AEAD, no IV reuse, key handling, post-quantum protection by the end of 2030 (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html — AES-GCM or CCM, key size, nonce rules, CSPRNG, key rotation, key storage, envelope encryption (DEK and KEK) (checked 2026-12-16).
- https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html — TLS versions, AEAD suites, 0-RTT, HSTS, certificates, `X25519MLKEM768` (checked 2026-12-16).
- https://ssl-config.mozilla.org/guidelines/5.7.json — Mozilla Server Side TLS guidelines 5.7: Modern, Intermediate, Old profiles, suites, certificate types, HSTS age (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc5869.html — HKDF extract and expand, the length limit, and the Appendix A.1 and A.3 test vectors (checked 2026-12-16).
- https://csrc.nist.gov/pubs/fips/203/final — FIPS 203, ML-KEM, published 13 August 2024 (checked 2026-12-16).
- https://csrc.nist.gov/pubs/fips/204/final — FIPS 204, ML-DSA, published 13 August 2024 (checked 2026-12-16).
- https://csrc.nist.gov/pubs/fips/205/final — FIPS 205, SLH-DSA, published 13 August 2024 (checked 2026-12-16).
- https://csrc.nist.gov/pubs/ir/8547/ipd — NIST IR 8547 draft of 12 November 2024; the page says the final IR 8547 obsoletes it. The transition years were not read (checked 2026-12-16).
- https://docs.python.org/3/library/ssl.html — `create_default_context` defaults, TLS 1.2 minimum since Python 3.10, `minimum_version`, a warning that defaults can change. Only the first part of the page was read (checked 2026-12-16).
- Web search of 2026-12-16 (no single official page): FIPS 206 (FN-DSA) was submitted for approval on 28 August 2025 and the final status is not confirmed here; HQC was selected on 11 March 2025, with a final standard planned for 2027 (not confirmed).
- Not confirmed: RFC 8452 (AES-GCM-SIV), RFC 8725 (JWT best practices), RFC 8996, and NIST SP 800-38D are named from the author's knowledge or from a cheat sheet. The authors did not read them in this session.

Content without a source is the author's own design.
