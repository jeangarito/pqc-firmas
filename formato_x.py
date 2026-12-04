#!/usr/bin/env python3
"""
Recrea el formato "POST-QUANTUM SIGNED MESSAGE" que circula por X, pero con
una firma ML-DSA-87 REAL (FIPS 204, vía el OpenSSL de la librería cryptography).

A diferencia del de X, aquí SÍ te quedas con las claves, así que es verificable.
El 'Fingerprint' es el SHA-512 del DER de la clave pública (igual que en X).

  pip install 'cryptography>=45'

  # firmar (crea clave nueva si no das --priv) y escribir el bloque:
  python3 formato_x.py sign  --mensaje "Hello World"  --out bloque.txt

  # verificar un bloque (necesita la public.pem, como el original de X):
  python3 formato_x.py verify  --in bloque.txt  --pub public.pem
"""
import argparse, base64, hashlib, sys, textwrap
from cryptography.hazmat.primitives.asymmetric import mldsa
from cryptography.hazmat.primitives import serialization as ser

H_MSG = "-----BEGIN POST-QUANTUM SIGNED MESSAGE-----"
H_SIG = "-----BEGIN POST-QUANTUM SIGNATURE-----"
F_SIG = "-----END POST-QUANTUM SIGNATURE-----"


def b64_64(data):
    return "\n".join(textwrap.wrap(base64.b64encode(data).decode(), 64))


def fingerprint_der(pub):
    der = pub.public_bytes(ser.Encoding.DER, ser.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha512(der).hexdigest()


def cmd_sign(a):
    if a.priv:
        sk = ser.load_pem_private_key(open(a.priv, "rb").read(), password=None)
    else:
        sk = mldsa.MLDSA87PrivateKey.generate()
        open("private.pem", "wb").write(
            sk.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()))
        pub = sk.public_key()
        open("public.pem", "wb").write(
            pub.public_bytes(ser.Encoding.PEM, ser.PublicFormat.SubjectPublicKeyInfo))
        print("Clave nueva: private.pem y public.pem escritas.", file=sys.stderr)
    pub = sk.public_key()

    mensaje = a.mensaje.encode()
    firma = sk.sign(mensaje)

    bloque = (
        f"{H_MSG}\n"
        f"Fingerprint: SHA-512\n"
        f"{fingerprint_der(pub)}\n"
        f"\n"
        f"{a.mensaje}\n"
        f"\n"
        f"{H_SIG}\n"
        f"{b64_64(firma)}\n"
        f"{F_SIG}\n"
    )
    if a.out:
        open(a.out, "w").write(bloque)
        print(f"Bloque escrito en {a.out} ({len(firma)} bytes de firma).", file=sys.stderr)
    else:
        sys.stdout.write(bloque)


def cmd_verify(a):
    texto = open(a.inp).read()
    # extraer la firma base64 entre las cabeceras
    try:
        cab, resto = texto.split(H_SIG, 1)
        sig_b64, _ = resto.split(F_SIG, 1)
    except ValueError:
        sys.exit("El bloque no tiene el formato esperado.")
    firma = base64.b64decode("".join(sig_b64.split()))

    # el mensaje: lo que hay entre la línea en blanco tras el fingerprint
    # y la línea en blanco anterior a BEGIN SIGNATURE
    cuerpo = cab.split("\n\n", 1)[1].rsplit("\n\n", 1)[0]
    mensaje = cuerpo.encode()

    # fingerprint declarado
    fp_decl = None
    for l in cab.splitlines():
        if l and all(c in "0123456789abcdef" for c in l.strip()) and len(l.strip()) == 128:
            fp_decl = l.strip()

    pub = ser.load_pem_public_key(open(a.pub, "rb").read())
    fp_real = fingerprint_der(pub)
    print("Fingerprint de la clave aportada:", fp_real[:32], "...")
    if fp_decl:
        print("  coincide con el del bloque:", "sí ✅" if fp_decl == fp_real else "NO ❌ (otra clave)")
    try:
        pub.verify(firma, mensaje)
        print(f"\n✅ FIRMA VÁLIDA sobre el mensaje: {mensaje!r}")
    except Exception:
        print(f"\n❌ FIRMA INVÁLIDA para {mensaje!r} con esta clave.")
        sys.exit(1)


def main():
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    sp = s.add_parser("sign"); sp.set_defaults(f=cmd_sign)
    sp.add_argument("--mensaje", default="Hello World")
    sp.add_argument("--priv", help="private.pem existente (si no, genera una)")
    sp.add_argument("--out")
    vp = s.add_parser("verify"); vp.set_defaults(f=cmd_verify)
    vp.add_argument("--in", dest="inp", required=True)
    vp.add_argument("--pub", required=True)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
