#!/usr/bin/env python3
"""
Mismo flujo que COMANDOS_OPENSSL.md pero en Python, usando el motor OpenSSL
que incluye la librería 'cryptography' (ML-DSA nativo). Útil si tu openssl
de sistema es < 3.5.  Requiere:  pip install 'cryptography>=45'
"""
import hashlib
from cryptography.hazmat.primitives.asymmetric import mldsa
from cryptography.hazmat.primitives import serialization as ser

MSG = b"Hello World"

sk = mldsa.MLDSA87PrivateKey.generate()
pk = sk.public_key()

open("private.pem", "wb").write(
    sk.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()))
open("public.pem", "wb").write(
    pk.public_bytes(ser.Encoding.PEM, ser.PublicFormat.SubjectPublicKeyInfo))

pub_der = pk.public_bytes(ser.Encoding.DER, ser.PublicFormat.SubjectPublicKeyInfo)
firma = sk.sign(MSG)
open("firma.bin", "wb").write(firma)

print("private.pem, public.pem y firma.bin escritos.")
print("Firma:", len(firma), "bytes")
print("Fingerprint SHA-512(DER pública):")
print(" ", hashlib.sha512(pub_der).hexdigest())

try:
    pk.verify(firma, MSG)
    print("Verificación: VÁLIDA ✅")
except Exception:
    print("Verificación: INVÁLIDA ❌")
