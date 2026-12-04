#!/usr/bin/env python3
"""
Firmas post-cuánticas REALES y verificables (estándares del NIST, 2024).

A diferencia del bloque "post-quantum" que circula por ahí, esto:
  - usa un algoritmo real: ML-DSA (Dilithium), SPHINCS+ o Falcon, vía quantcrypt;
  - INCLUYE la clave pública en el mensaje firmado, para que CUALQUIERA verifique;
  - el "Fingerprint" es el hash real de la clave pública (sirve para comprobar,
    por un canal aparte, que la clave es de quien dice ser);
  - al verificar, comprueba de verdad la firma y rechaza cualquier alteración.

Requisitos:  pip install quantcrypt

Uso:
  python3 pqc_firma.py keygen  [--alg ML-DSA-65] [--nombre clave]
  python3 pqc_firma.py sign    --sk clave.sk  --mensaje "Hola"      [--out msg.txt]
  python3 pqc_firma.py sign    --sk clave.sk  --fichero documento.pdf
  python3 pqc_firma.py verify  --fichero msg.txt
"""
import argparse
import base64
import hashlib
import sys
import textwrap

from quantcrypt import dss

# Algoritmos disponibles (nombre legible -> clase de quantcrypt)
ALGORITMOS = {
    "ML-DSA-44": dss.MLDSA_44,   # el más pequeño de la familia Dilithium
    "ML-DSA-65": dss.MLDSA_65,   # equilibrio recomendado por defecto
    "ML-DSA-87": dss.MLDSA_87,   # el más fuerte de Dilithium
    "Falcon-512": dss.FALCON_512,
    "Falcon-1024": dss.FALCON_1024,
    "SPHINCS+-fast": dss.FAST_SPHINCS,   # firmas grandes pero hipótesis mínimas
    "SPHINCS+-small": dss.SMALL_SPHINCS,
}

INI_MSG = "-----BEGIN PQC SIGNED MESSAGE-----"
INI_PK = "-----BEGIN PQC PUBLIC KEY-----"
INI_SIG = "-----BEGIN PQC SIGNATURE-----"
FIN_MSG = "-----END PQC SIGNED MESSAGE-----"


def b64(data):
    """base64 en líneas de 64 caracteres, legible."""
    return "\n".join(textwrap.wrap(base64.b64encode(data).decode(), 64))


def desb64(texto):
    return base64.b64decode("".join(texto.split()))


def fingerprint(pk):
    """Huella real de la clave pública: SHA-256, en grupos de 4 hex."""
    h = hashlib.sha256(pk).hexdigest().upper()
    return " ".join(h[i:i + 4] for i in range(0, len(h), 4))


def cargar_alg(nombre):
    if nombre not in ALGORITMOS:
        sys.exit(f"Algoritmo desconocido: {nombre}. Opciones: {', '.join(ALGORITMOS)}")
    return nombre, ALGORITMOS[nombre]()


# ---------------------------------------------------------------- keygen
def cmd_keygen(args):
    nombre, alg = cargar_alg(args.alg)
    pk, sk = alg.keygen()
    with open(f"{args.nombre}.sk", "w") as f:
        f.write(f"# Clave PRIVADA {nombre} — ¡NO la compartas!\n{nombre}\n{b64(sk)}\n"
                f"-----PUBLIC-----\n{b64(pk)}\n")
    with open(f"{args.nombre}.pk", "w") as f:
        f.write(f"# Clave pública {nombre}\n{nombre}\n{b64(pk)}\n")
    print(f"Par de claves {nombre} generado:")
    print(f"  {args.nombre}.sk  (privada, {len(sk)} bytes — guárdala en secreto)")
    print(f"  {args.nombre}.pk  (pública, {len(pk)} bytes — puedes repartirla)")
    print(f"\nHuella de la clave pública (compárala por un canal de confianza):")
    print(f"  {fingerprint(pk)}")


def leer_clave(ruta):
    """Devuelve (nombre_alg, clave, pk_o_None). El .sk lleva la pública incrustada."""
    lineas = [l for l in open(ruta).read().splitlines() if not l.startswith("#")]
    nombre = lineas[0].strip()
    resto = lineas[1:]
    pk = None
    if "-----PUBLIC-----" in resto:
        i = resto.index("-----PUBLIC-----")
        pk = desb64("\n".join(resto[i + 1:]))
        resto = resto[:i]
    datos = desb64("\n".join(resto))
    return nombre, datos, pk


# ------------------------------------------------------------------ sign
def cmd_sign(args):
    nombre, sk, pk = leer_clave(args.sk)
    _, alg = cargar_alg(nombre)
    if pk is None:
        sys.exit("El fichero .sk no incluye la clave pública; regenera el par con keygen.")

    if args.fichero:
        mensaje = open(args.fichero, "rb").read()
        descripcion = f"fichero: {args.fichero} ({len(mensaje)} bytes)"
        cuerpo_legible = f"[contenido binario del fichero {args.fichero}]"
    else:
        mensaje = args.mensaje.encode()
        descripcion = "texto en línea"
        cuerpo_legible = args.mensaje

    firma = alg.sign(sk, mensaje)

    bloque = "\n".join([
        INI_MSG,
        f"Algorithm: {nombre}",
        f"Message-SHA-512: {hashlib.sha512(mensaje).hexdigest()}",
        f"Key-Fingerprint: {fingerprint(pk)}",
        "",
        cuerpo_legible,
        "",
        INI_PK,
        b64(pk),
        "",
        INI_SIG,
        b64(firma),
        FIN_MSG,
        "",
    ])
    if args.out:
        open(args.out, "w").write(bloque)
        print(f"Mensaje firmado ({descripcion}) escrito en {args.out}")
    else:
        sys.stdout.write(bloque)




# ---------------------------------------------------------------- verify
def cmd_verify(args):
    texto = open(args.fichero).read()
    try:
        cab, resto = texto.split(INI_PK, 1)
        pk_b64, resto = resto.split(INI_SIG, 1)
        sig_b64, _ = resto.split(FIN_MSG, 1)
    except ValueError:
        sys.exit("El fichero no tiene el formato PQC SIGNED MESSAGE esperado.")

    nombre = None
    fp_declarado = None
    for l in cab.splitlines():
        if l.startswith("Algorithm:"):
            nombre = l.split(":", 1)[1].strip()
        if l.startswith("Key-Fingerprint:"):
            fp_declarado = l.split(":", 1)[1].strip()

    # El mensaje es lo que hay entre la línea en blanco tras las cabeceras
    # y la línea en blanco anterior a BEGIN PQC PUBLIC KEY.
    cabecera, _, cuerpo = cab.partition("\n\n")
    mensaje = cuerpo.rstrip("\n").encode()

    _, alg = cargar_alg(nombre)
    pk = desb64(pk_b64)
    firma = desb64(sig_b64)

    print(f"Algoritmo:   {nombre}")
    print(f"Huella clave: {fingerprint(pk)}")
    if fp_declarado:
        ok_fp = fingerprint(pk) == fp_declarado
        print(f"  coincide con la cabecera: {'sí' if ok_fp else 'NO (clave manipulada)'}")
    try:
        alg.verify(pk, mensaje, firma)
        print("\n✅ FIRMA VÁLIDA: el mensaje no ha sido alterado y corresponde a esta clave pública.")
        print("   (Recuerda: esto prueba que quien firmó posee la clave privada de esa")
        print("    huella; que la huella sea de quien crees es algo que debes verificar aparte.)")
    except Exception:
        print("\n❌ FIRMA INVÁLIDA: el mensaje, la clave o la firma no cuadran.")
        sys.exit(1)


def main():
    p = argparse.ArgumentParser(description="Firmas post-cuánticas reales (NIST PQC)")
    sub = p.add_subparsers(dest="cmd", required=True)

    k = sub.add_parser("keygen", help="generar par de claves")
    k.add_argument("--alg", default="ML-DSA-65", help="algoritmo (por defecto ML-DSA-65)")
    k.add_argument("--nombre", default="clave", help="prefijo de los ficheros .sk/.pk")
    k.set_defaults(func=cmd_keygen)

    s = sub.add_parser("sign", help="firmar un mensaje o fichero")
    s.add_argument("--sk", required=True, help="fichero de clave privada .sk")
    s.add_argument("--mensaje", help="texto a firmar")
    s.add_argument("--fichero", help="fichero a firmar (alternativa a --mensaje)")
    s.add_argument("--out", help="fichero de salida (si no, se imprime)")
    s.set_defaults(func=cmd_sign)

    v = sub.add_parser("verify", help="verificar un mensaje firmado")
    v.add_argument("--fichero", required=True, help="fichero con el bloque firmado")
    v.set_defaults(func=cmd_verify)

    args = p.parse_args()
    if args.cmd == "sign" and not args.mensaje and not args.fichero:
        sys.exit("Indica --mensaje o --fichero.")
    args.func(args)


if __name__ == "__main__":
    main()
