# TLS 1.3 and PKI: Handshake, Certificates, Mutual TLS, and Post-Quantum Key Exchange

> **Level:** Intermediate · **Time:** 6-8 hours · **Tested with:** Python 3.13.5 with OpenSSL 3.5.4 on Linux (`ssl` module and the `openssl` command). The code also targets Python 3.15.

## What you will build

You build a TLS 1.3-only server and client with the Python `ssl` module. The server needs a client certificate (mutual TLS). A shell script, run by `make certs`, creates a small certificate authority (CA), a server certificate, a client certificate, and a second, untrusted CA with its own certificates. You write the TLS contexts, a function that reads the name of a peer from a certificate, a function that counts the days left of a certificate, and a client function that resumes a session. The tests start a TLS server on `127.0.0.1` with port 0. They show that a wrong CA, a wrong host name, a missing client certificate, and a TLS 1.2 client all fail.

## What you will learn

- Explain the TLS 1.3 handshake, and what the key exchange, the certificate, and the `Finished` message do.
- Explain Server Name Indication (SNI), Application-Layer Protocol Negotiation (ALPN), session resumption, and 0-RTT.
- Read an X.509 certificate: subject, issuer, Subject Alternative Name, key usage, validity, and the chain to a trust anchor.
- Explain how revocation works today, and why OCSP is going away.
- Use ACME for automatic certificates, and plan for certificates with a very short lifetime (47 days in 2029).
- Configure TLS contexts in Python with a minimum version, strict verification, and mutual TLS.
- Explain Encrypted Client Hello (ECH) and post-quantum hybrid key exchange (X25519MLKEM768).

## Before you start

### Prerequisites (skills)

- You can write Python functions and classes, and use `socket` and `threading` at a basic level.
- You know what a TCP connection is, and what a client and a server are.
- You can use a shell.

### Setup

1. Make sure that Python 3.13 or newer and OpenSSL 3.x are installed: `python3 --version` and `openssl version`.
2. Go to the folder `project/`.
3. Run `make test`. The target creates test keys and certificates in a temporary folder, runs the tests, and deletes the folder. The last line is `N passed, M failed`.
4. To create the certificates in a folder that you can look at, run `make certs`. They go to `certs/`. The `.gitignore` file excludes this folder. Never commit a private key.
5. Run `make clean` to remove `certs/` and the `__pycache__` folders.

The files in `project/`: `tlslab.py` (the library; your tasks are here), `certs.sh` (creates the certificates; given), `tests/test_tls.py` (the tests), `tests/run.py` (the runner).

The keys are not secrets. They live only in the temporary folder for a few seconds. The script uses the curve P-256 and a lifetime of 30 days.

## 1. The standards

1. TLS 1.3 was RFC 8446 (August 2018). On 2026-12-16 the RFC Editor shows that RFC 8446 is obsoleted by RFC 9846 (July 2026). RFC 9846 is the current TLS 1.3 specification.
2. RFC 9846 keeps the same protocol and version number, so it works with TLS 1.3 from before. It tightens some rules. For example, it forbids the reuse of key share values between connections, and it forbids negotiating TLS 1.0 and 1.1. It makes a key update before the usage limit of a cipher a mandatory rule.
3. The RFC Editor page for RFC 9846 also lists RFC 5246 (TLS 1.2) as obsoleted. TLS 1.2 is still used, and it is still a secure protocol with a good configuration. Treat TLS 1.3 as the default, and TLS 1.2 as a fallback for old clients only.
4. RFC 8996 (BCP 195, March 2021) deprecates TLS 1.0, TLS 1.1, and DTLS 1.0. They must not be used. A server must not negotiate them.
5. RFC 5280 (May 2008) defines the X.509 certificate and the revocation list. Many later RFCs update it. It is not obsolete.
6. RFC 9525 (November 2023) defines how a client checks the identity of a server in a certificate. It obsoletes RFC 6125.
7. RFC 8555 (March 2019) defines ACME, the protocol for automatic certificates.
8. RFC 9849 (March 2026) defines Encrypted Client Hello.
9. RFC 10024 (August 2026) defines the hybrid post-quantum key exchange groups for TLS 1.3. RFC 9954 (July 2026, Informational) defines the general design of hybrid key exchange.

## 2. What TLS gives you

1. TLS protects a byte stream between two programs. It gives three properties: confidentiality (nobody else can read the data), integrity (nobody can change the data without detection), and authentication of the server (the client knows who the server is). Authentication of the client is optional.
2. TLS needs a reliable stream. It usually runs on TCP. QUIC includes TLS 1.3 in its own way. DTLS is the variant for UDP.
3. TLS does not hide the IP address of the server. It does not hide the size and the timing of the data. Before ECH, it does not hide the host name (section 7).
4. TLS does not tell you if a server is good. It only tells you that you talk to the holder of a certificate for the name. A phishing site can have a valid certificate.

## 3. The TLS 1.3 handshake (RFC 8446 and RFC 9846)

1. The goal of the handshake: both sides agree on keys, the client checks the server, and the data is protected. TLS 1.3 needs one round trip before the client sends application data.
2. The messages, in order:
   - `ClientHello`: the client sends its random number, the cipher suites that it supports, a list of key exchange groups, and a key share for its first choice (for example `x25519`). It also sends extensions such as SNI, ALPN, and `supported_versions`.
   - `ServerHello`: the server picks a cipher suite and a group, and sends its key share. From here on, all messages are encrypted.
   - `EncryptedExtensions`: the server answers the extensions, for example the ALPN choice.
   - `CertificateRequest` (only for mutual TLS): the server asks for a client certificate.
   - `Certificate` and `CertificateVerify`: the server sends its chain and a signature over the handshake. The signature proves that the server has the private key.
   - `Finished`: each side sends a MAC over the whole handshake. This detects any change by an attacker.
3. The client and server use an ephemeral Diffie-Hellman exchange. They get a shared secret that an eavesdropper cannot compute. Each connection uses a new secret. This is forward secrecy: if a server key leaks later, old recordings stay secret.
4. TLS 1.3 removed the RSA key exchange, so every connection has forward secrecy. It also removed static Diffie-Hellman, compression, renegotiation, and many weak ciphers.
5. If the server does not like the group of the first key share, it sends `HelloRetryRequest` and the client tries again. This costs one more round trip.
6. The key schedule, in overview: the handshake runs HKDF (a key derivation function) in steps. The secrets of the steps are the early secret (from a pre-shared key or zero), the handshake secret (from the key exchange), and the master secret. TLS 1.3 uses separate keys for each direction and each phase. RFC 9846 renames "master" to "main" in the text.
7. TLS 1.3 has five cipher suites: `TLS_AES_128_GCM_SHA256`, `TLS_AES_256_GCM_SHA384`, `TLS_CHACHA20_POLY1305_SHA256`, `TLS_AES_128_CCM_SHA256`, and `TLS_AES_128_CCM_8_SHA256`. All use AEAD ciphers (encryption with built-in integrity). The suite names do not include the key exchange or the signature. These are separate parameters.
8. A server can say the cipher suites that it accepts, but you should keep the default list of the library. The defaults of OpenSSL 3.5 are good.

## 4. SNI and ALPN

1. One IP address can serve many names. In `ClientHello`, the client sends the Server Name Indication (SNI) extension with the name. The server uses it to pick the certificate.
2. With the Python `ssl` module, a client passes `server_hostname`. This sets SNI and also the name that the client checks in the certificate.
3. ALPN lets the client and server agree on the protocol inside TLS. The client sends a list, for example `["h2", "http/1.1"]`. The server picks one. HTTP/2 over TLS needs ALPN to see `h2`.
4. In this module the server offers `["http/1.1", "echo/1"]` and the client offers `["h2", "echo/1"]`. The common value is `echo/1`. The test checks it.
5. If the lists have no common value, the behavior depends on the library. OpenSSL by default continues without ALPN. A strict server can send the alert `no_application_protocol`.

## 5. Contexts in Python

1. An `ssl.SSLContext` holds the configuration: the versions, the certificates, the trust store, and the verification rules. Build one context and reuse it for many connections.
2. Use `ssl.create_default_context()` for a client. It turns on certificate checks and host name checks. Do not build a client context from `ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)` and then turn the checks off.
3. Never set `verify_mode = ssl.CERT_NONE` or `check_hostname = False` in production code. Many security bugs come from this one line.
4. Set `minimum_version`. Python lets you set it to `ssl.TLSVersion.TLSv1_3`. The server then refuses TLS 1.2 clients, and the client refuses TLS 1.2 servers.

```python
def server_context(cert, key, ca, require_client_cert=True):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.load_cert_chain(cert, key)
    context.set_alpn_protocols(SERVER_ALPN)
    if require_client_cert:
        context.verify_mode = ssl.CERT_REQUIRED
        context.load_verify_locations(ca)
    return context
```

5. With `cafile=` in `create_default_context`, the client trusts only that CA, not the system store. This is the right choice for a private service.
6. Python 3.13 turns on the flag `VERIFY_X509_STRICT` in the default context. It rejects a certificate that breaks some rules of RFC 5280, for example a CA certificate with no `keyUsage` or an end certificate with no authority key identifier. `certs.sh` makes certificates that pass.
7. In TLS 1.3, a client that has no certificate can finish its handshake before the server rejects it. The client sees the error at its first read, not at connect time. The test accepts an error from any step.
8. `tls.getpeercert()` returns a dictionary with `subject`, `issuer`, `notBefore`, `notAfter`, and `subjectAltName`. The subject is a tuple of tuples. `ssl.cert_time_to_seconds()` converts the date text into seconds.

## 6. Certificates and PKI

1. A certificate (X.509, RFC 5280) binds a public key to a name. A CA signs it. The main fields: subject, issuer, validity (`notBefore` and `notAfter`), the public key, and extensions.
2. The extensions that matter:
   - `subjectAltName` (SAN): the DNS names and IP addresses that the certificate is valid for. A client checks the SAN. RFC 9525 says that a client must not use the common name (CN) for a DNS name check when a SAN exists, and modern clients ignore the CN.
   - `basicConstraints`: `CA:TRUE` for a CA. `pathlen` limits the chain length below it.
   - `keyUsage`: for example `digitalSignature` for a TLS server, and `keyCertSign` for a CA.
   - `extendedKeyUsage`: `serverAuth` or `clientAuth`. A certificate for one purpose must not work for the other.
3. A chain: the server sends its own certificate and the intermediate CA certificates. The root certificate is not sent. The client finds a path from the server certificate to a root in its trust store (the trust anchor). Each certificate in the path must be valid, signed by the next one, and allowed to sign.
4. Trust stores are lists of root CAs. Each operating system and browser has one, and the CA/Browser Forum sets the rules for the CAs in it. A private CA is added only to the stores that you control.
5. A root key is kept offline. An intermediate CA signs the end certificates. A leaked intermediate can be revoked without a change of the root.
6. Host name checks (RFC 9525): the client checks the name that the user asked for against the SAN. A wildcard (`*.example.com`) covers one label only, at the leftmost position.
7. The command to read a certificate: `openssl x509 -in server.pem -noout -text`. The command to check a chain: `openssl verify -CAfile ca.pem server.pem`.
8. The command to look at a live server: `openssl s_client -connect example.com:443 -servername example.com`. Add `-showcerts` to see the chain.

## 7. Encrypted Client Hello

1. `ClientHello` is sent before the encryption starts. Without ECH, anybody on the path can read the SNI, and so knows which site a user visits.
2. Encrypted Client Hello (ECH, RFC 9849, March 2026) encrypts the sensitive `ClientHello` with a public key of the server. The client gets the key before the connection, from an `HTTPS` DNS record (RFC 9460).
3. The client sends an outer `ClientHello` with a harmless public name, and the encrypted inner one with the real name. A server (the "client-facing server") decrypts the inner message.
4. ECH works best when many sites share one provider. If a provider has only one site, the outer name tells the same fact.
5. ECH needs a DNS answer that the attacker cannot read. Use encrypted DNS (DoH or DoT) with it.
6. Support: major browsers and some CDNs. It is not yet in the Python `ssl` module. Check your TLS library before you plan for it.

## 8. Session resumption and 0-RTT

1. A full handshake with a certificate chain costs time and CPU. Resumption skips it.
2. In TLS 1.3, the server sends one or more `NewSessionTicket` messages after the handshake. A ticket carries a pre-shared key (PSK). The client sends the ticket in a later `ClientHello`. The handshake is shorter: no certificate message.
3. RFC 9846 says that a client must ignore a ticket if it does not support resumption, and that a ticket has a lifetime of at most 7 days.
4. Resumption is not automatic in Python. The client reads `tls.session` after the first connection, and gives it back with `wrap_socket(..., session=session)`. The test checks `tls.session_reused`. The client must read some data before the ticket arrives.
5. 0-RTT (early data): a client that has a PSK can send application data in its first message. It saves one round trip. The data has no replay protection. An attacker can send the same early data again. A server may accept early data only for requests that are safe to repeat. The Python `ssl` module does not expose 0-RTT.
6. Do not enable 0-RTT for a request that changes state. QUIC has the same replay risk. This module does not use 0-RTT.

## 9. Mutual TLS (mTLS)

1. In mutual TLS, the server also asks for a certificate, and the client proves its key. The server then knows which client it talks to.
2. The common uses: service to service calls inside a company, device identity, and API partners.
3. The server needs a trust store for client CAs, set with `load_verify_locations` and `verify_mode = ssl.CERT_REQUIRED`. The trust store for clients is usually different from the browser store.
4. After the handshake, the server reads the identity from the certificate (`getpeercert()`). A common choice is a URI or DNS entry in the SAN, or the subject CN in simple labs. The server then decides what that identity can do. mTLS proves who the caller is. It does not say what the caller may do.
5. The client certificate must have `extendedKeyUsage = clientAuth`. The server certificate must have `serverAuth`.
6. Rotate client certificates often. Short lifetimes are the best protection, because revocation of client certificates is weak in practice.
7. In this module, `EchoServer` replies `hello alice: ping` for the client certificate with `CN=alice`. A client with a certificate from the other CA gets an error, and so does a client with none.

## 10. Revocation: OCSP, CRL, and short lifetimes

1. Revocation says "this certificate is not valid any more, although the dates are valid". The reason is often a leaked key.
2. A Certificate Revocation List (CRL, RFC 5280) is a list of revoked serial numbers that a CA signs. It can be large.
3. The Online Certificate Status Protocol (OCSP) asks a CA server about one certificate. It has a privacy problem: the CA learns which sites a user visits. OCSP stapling lets the server send a fresh response itself.
4. In practice, browsers did not use revocation well. Soft-fail (continue if the check fails) makes it useless against an attacker who blocks the check.
5. The trend is to end OCSP. Let's Encrypt ended it in stages: no more Must-Staple requests from 2025-01-30, no OCSP URL in certificates from 2025-05-07, and the OCSP servers turned off on 2025-08-06. CRLs are the replacement.
6. Short certificate lifetimes are the second answer. A certificate that is valid for 47 days limits the damage of a leaked key, without a revocation check.
7. For your own services: use short lifetimes, automate renewal, and monitor the expiry date.

## 11. Certificate lifetimes and ACME

1. The CA/Browser Forum sets the rules (the Baseline Requirements) for public TLS certificates. Ballot SC-081v3 passed on 2025-04-11. It reduces the maximum validity in steps:

| Certificates issued from | Maximum validity | Reuse of domain validation data |
|---|---|---|
| until 2026-03-14 | 398 days | 398 days |
| 2026-03-15 | 200 days | 200 days |
| 2027-03-15 | 100 days | 100 days |
| 2029-03-15 | 47 days | 10 days |

2. The reuse period is how long a CA can use an earlier proof of control of a domain name. With a 10-day reuse period in 2029, most sites need an automatic proof at each renewal.
3. Manual renewal does not work with a 47-day lifetime. Automate it with ACME (RFC 8555). An ACME client creates an account, orders a certificate, proves control of the name with a challenge (`http-01`, `dns-01`, or `tls-alpn-01`), sends a CSR, and downloads the certificate.
4. `http-01` puts a token on port 80 of the host. `dns-01` puts a TXT record in DNS, and it is the only one that can issue a wildcard certificate.
5. Let's Encrypt announced its own plan. The profile `tlsserver` gives 45-day certificates from 2026-05-13 (opt in). The default profile `classic` changes to 64 days on 2027-02-10, and to 45 days on 2028-02-16. There is also a 6-day `shortlived` profile.
6. Do not renew on a fixed day count. Renew at about two thirds of the lifetime, or use ACME Renewal Information (ARI), which lets the CA tell the client when to renew.
7. Monitor the days left. The function `cert_days_left` in this module is the base of such a check.
8. These rules apply to public certificates. A private CA that you run has its own rules. A short lifetime is still a good choice.

## 12. Post-quantum key exchange

1. A large quantum computer could break the elliptic curve key exchange (X25519) with Shor's algorithm. An attacker can record encrypted traffic now and decrypt it later ("harvest now, decrypt later"). The key exchange needs the change first. Signatures can change later.
2. NIST published FIPS 203 (ML-KEM, a module-lattice key encapsulation mechanism) on 2024-08-13. ML-KEM has three sizes: ML-KEM-512, ML-KEM-768, and ML-KEM-1024.
3. TLS uses a hybrid: it runs a classic exchange and ML-KEM together, and mixes both secrets. The connection is safe if one of the two is not broken. RFC 9954 (Informational) describes the design.
4. RFC 10024 (Proposed Standard, August 2026) defines the groups:

| Group | Code point | Note |
|---|---|---|
| `X25519MLKEM768` | 0x11EC (4588) | The recommended group. |
| `SecP256r1MLKEM768` | 0x11EB (4587) | Not recommended by default. |
| `SecP384r1MLKEM1024` | 0x11ED (4589) | Not recommended by default. |

5. RFC 10024 also retires the early test groups `X25519Kyber768Draft00` and `SecP256r1Kyber768Draft00`.
6. The cost: the key share of `X25519MLKEM768` is about 1.2 KB, which is larger than one X25519 key. The `ClientHello` can then be larger than one packet.
7. OpenSSL 3.5 supports `X25519MLKEM768`. This command shows it on this machine (the server is the `openssl s_server` of a test folder):

```
openssl list -tls-groups -tls1_3
openssl s_client -connect 127.0.0.1:4433 -tls1_3 -groups X25519MLKEM768 </dev/null | grep 'Negotiated'
```

A test run gave `Negotiated TLS1.3 group: X25519MLKEM768`.
8. The certificate signature is not yet post-quantum in this module. It stays ECDSA. Signature algorithms (ML-DSA, FIPS 204) are a separate topic. A quantum computer that breaks a signature can attack only live connections, so this change is less urgent.
9. What to do now: update the TLS library (OpenSSL 3.5 or newer), and test with your load balancers and firewalls for large `ClientHello` messages.

## 13. Look at TLS with the openssl command

These commands are for manual work. The tests do not use them, except for `certs.sh`.

1. Make a local CA and certificates in a folder: `make certs CERTDIR=/tmp/lab-certs`.
2. Start a test server that needs TLS 1.3 and a client certificate:

```
openssl s_server -accept 127.0.0.1:4433 -tls1_3 -www \
  -cert /tmp/lab-certs/server.pem -key /tmp/lab-certs/server.key \
  -CAfile /tmp/lab-certs/ca.pem -Verify 1
```

3. Connect with the client certificate:

```
openssl s_client -connect 127.0.0.1:4433 -servername localhost -tls1_3 \
  -CAfile /tmp/lab-certs/ca.pem \
  -cert /tmp/lab-certs/client.pem -key /tmp/lab-certs/client.key </dev/null
```

4. Try a TLS 1.2 client with `-tls1_2`. The handshake fails with a protocol version alert.
5. Read the lines `Verification: OK`, `Protocol`, `Cipher`, and `Negotiated TLS1.3 group`.
6. Show the dates of a certificate: `openssl x509 -in /tmp/lab-certs/server.pem -noout -dates`. The command `-checkend 86400` exits with a non-zero code if the certificate ends within one day. It is a good cron check.
7. Show the SAN and the key usage: `openssl x509 -in /tmp/lab-certs/server.pem -noout -ext subjectAltName,extendedKeyUsage`.
8. Stop the server with `Ctrl+C`, and delete `/tmp/lab-certs` when you finish.

## 14. TLS 1.2 and TLS 1.3 side by side

| Topic | TLS 1.2 (RFC 5246) | TLS 1.3 |
|---|---|---|
| Round trips before data | 2 | 1 |
| Key exchange | RSA or (EC)DHE | (EC)DHE only, or a hybrid with ML-KEM |
| Forward secrecy | Only with (EC)DHE suites | Always |
| Cipher suites | Many, some weak | 5 AEAD suites |
| Certificate | Sent in clear text | Encrypted |
| Renegotiation, compression | Present | Removed |
| Resumption | Session ID and tickets | Tickets with a PSK |

1. Keep TLS 1.2 only if you must serve old clients. If you keep it, allow only ECDHE suites with AES-GCM or ChaCha20-Poly1305.
2. Test your public server with a tool such as `openssl s_client` or an online test, and check the result after each library update.

## 15. Common failures

1. `certificate verify failed: unable to get local issuer certificate`: the client has no root or intermediate for the chain. The server must send the intermediate.
2. `certificate has expired`: check `notAfter` and the clock of both machines.
3. `Hostname mismatch`: the name in the URL is not in the SAN. Use the right name, or add it to the certificate.
4. `tlsv1 alert protocol version`: the peer offers only TLS 1.2 or older, and your minimum is TLS 1.3.
5. `certificate required` alert: the server needs a client certificate and the client sent none.
6. `unknown ca` alert: the peer does not trust the CA of the certificate you sent.
7. A clock that is wrong by hours on a device fails all checks that use dates.

## Project tasks

Each `TODO(n)` in `tlslab.py` matches the task with the same number.

1. `server_context`: TLS 1.3 minimum, load the certificate and key, set ALPN, and require a client certificate signed by the CA when `require_client_cert` is true.
2. `client_context`: trust only the given CA, TLS 1.3 minimum, offer `CLIENT_ALPN`, and load the client certificate if given. Hint: use `ssl.create_default_context`.
3. `peer_common_name`: read the `commonName` from the subject dictionary that `getpeercert()` returns.
4. `cert_days_left`: whole days to `notAfter`, rounded down. Use `ssl.cert_time_to_seconds`.
5. `describe`: a dictionary with `version`, `cipher`, `alpn`, `peer_cn`, and `days_left`.
6. `fetch`: connect, wrap with `server_hostname` and `session`, send one line, read one line, and return the session and whether it was reused.

## Run the tests

```
cd solution && make test      # expected last line: 19 passed, 0 failed
cd project  && make test      # fails until the tasks are done
```

## Common mistakes

- Turning off verification to "make it work". Fix the CA or the name instead.
- Using the system trust store for a private service. Trust only your CA.
- Checking the CN for the host name. Use the SAN.
- Building a context for each connection. This loads the files again and breaks resumption.
- Reading the session before the first read. The ticket arrives after the handshake.
- Hard-coding a renewal interval of 60 or 90 days.
- Committing a private key. Keep keys out of the repository.

## Going further

- Add an `expired` certificate to `certs.sh` and test that the client rejects it. Check the `-not_after` option of your OpenSSL version.
- Add `ssl.SSLContext.sni_callback` to the server, and return a different certificate for a second host name.
- Write `netcheck.py`: connect to `127.0.0.1` and print the TLS version, the cipher, and the days left, as JSON.
- Run `openssl s_server` and `openssl s_client` with `-groups X25519MLKEM768`, and compare the size of the `ClientHello` with `-groups X25519`.

## Verification status

Run on 2026-12-16 with Python 3.13.5 and OpenSSL 3.5.4 on Linux, loopback only:

- `solution/`: `make test` gave `19 passed, 0 failed`.
- `project/`: `make test` builds and gave `3 passed, 16 failed`, exit code 2.
- The test folders of `project/` and `solution/` are the same (`diff -r` shows no difference).
- `openssl s_client -groups X25519MLKEM768` against a local `openssl s_server`: gave `Negotiated TLS1.3 group: X25519MLKEM768`.
- Python 3.15.3 (Docker image `python:3.15-slim`, no network, `solution/` only): the test runner gave `19 passed, 0 failed`.
- A test with an expired certificate: NOT RUN: the script makes no expired certificate.
- ECH, 0-RTT, and ACME against a real CA: NOT RUN: the Python `ssl` module has no API for ECH and 0-RTT, and tests are offline.

## Sources

- https://www.rfc-editor.org/info/rfc9846 : TLS 1.3 revision, July 2026, obsoletes RFC 8446 (and lists RFC 5246 and others as obsoleted); changes: no key share reuse, no TLS 1.0 and 1.1, key update rule, `main` secret (checked 2026-12-16; only the first part of the page was read).
- https://www.rfc-editor.org/info/rfc8446 : the page shows "Obsoleted by: RFC 9846" (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8996 : TLS 1.0, 1.1, and DTLS 1.0 deprecated, BCP 195, March 2021 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc5280 : X.509 profile, May 2008, not obsoleted, updated by many RFCs (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9525 : service identity in TLS certificates, November 2023, obsoletes RFC 6125 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8555 : ACME, Proposed Standard, March 2019; the JSON record shows no "obsoleted by" and no "updated by" (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9849 : Encrypted Client Hello, March 2026 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc10024 : hybrid key agreement for TLS 1.3, Proposed Standard, August 2026; the three groups and code points (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9954 : hybrid key exchange in TLS 1.3, Informational, July 2026 (checked 2026-12-16).
- https://csrc.nist.gov/pubs/fips/203/final : FIPS 203, ML-KEM, published 2024-08-13 (checked 2026-12-16).
- https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/ : ballot SC-081v3 posted 2025-04-11; 398 days to 47 days from March 2026 to March 2029 (checked 2026-12-16).
- https://cabforum.org/working-groups/server/baseline-requirements/requirements/ : the steps 200, 100, and 47 days from 2026-03-15, 2027-03-15, and 2029-03-15; reuse periods 200, 100, and 10 days (checked 2026-12-16).
- https://letsencrypt.org/2025/12/02/from-90-to-45 : the 45-day and 64-day plan and its dates, ARI, renewal at two thirds of the lifetime (checked 2026-12-16).
- https://letsencrypt.org/2024/12/05/ending-ocsp : OCSP end dates and the CRL replacement (checked 2026-12-16).
- Local run: `openssl list` and `openssl s_client` of OpenSSL 3.5.4 (checked 2026-12-16).
- Not confirmed on 2026-12-16 (from the author's knowledge): the five TLS 1.3 cipher suite names, the 7-day ticket limit text, the wildcard rule, the behavior of Python's strict flag, ALPN behavior without a common value, the ML-KEM key share size, FIPS 204, and the ACME challenge types.
- Content without a source is the author's own design: the lab layout, the test list, and the 30-day lifetime of the test certificates.
