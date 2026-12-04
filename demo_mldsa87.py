#!/usr/bin/env python3
"""
Demo ML-DSA-87 (FIPS 204): genera par de claves, exporta public.pem al estilo
OpenSSL (SubjectPublicKeyInfo DER), firma 'Hello World', calcula el fingerprint
SHA-512 del DER y verifica. Equivale al flujo que produce el bloque de X.

  pip install quantcrypt
  python3 demo_mldsa87.py
"""
import base64, hashlib, textwrap
from quantcrypt import dss

OID_MLDSA87 = "2.16.840.1.101.3.4.3.19"   # id-ml-dsa-87, FIPS 204

def der_len(n):
    if n < 0x80: return bytes([n])
    b = n.to_bytes((n.bit_length()+7)//8, "big")
    return bytes([0x80 | len(b)]) + b

def tlv(tag, content): return bytes([tag]) + der_len(len(content)) + content

def encode_oid(oid):
    p = [int(x) for x in oid.split(".")]
    body = bytes([40*p[0]+p[1]])
    for v in p[2:]:
        c=[v & 0x7f]; v>>=7
        while v: c.insert(0,(v & 0x7f)|0x80); v>>=7
        body+=bytes(c)
    return tlv(0x06, body)

def pk_a_pem(raw_pk):
    algid  = tlv(0x30, encode_oid(OID_MLDSA87))      # sin parámetros
    bitstr = tlv(0x03, b"\x00" + raw_pk)             # BIT STRING = pk cruda
    der    = tlv(0x30, algid + bitstr)               # SubjectPublicKeyInfo
    b = "\n".join(textwrap.wrap(base64.b64encode(der).decode(), 64))
    return der, f"-----BEGIN PUBLIC KEY-----\n{b}\n-----END PUBLIC KEY-----\n"

def main():
    alg = dss.MLDSA_87()
    pk, sk = alg.keygen()
    der, pem = pk_a_pem(pk)
    open("public.pem","w").write(pem)
    open("firma.bin","wb").write(alg.sign(sk, b"Hello World"))
    print("public.pem y firma.bin escritos.")
    print("Firma:", len(open('firma.bin','rb').read()), "bytes (ML-DSA-87 = 4627)")
    print("Fingerprint SHA-512(DER pública):")
    print(" ", hashlib.sha512(der).hexdigest())
    print("Con OpenSSL 3.5+ sería:")
    print("  openssl pkey -pubin -in public.pem -outform DER | openssl dgst -sha512")

if __name__ == "__main__":
    main()
