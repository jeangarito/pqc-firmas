#!/usr/bin/env python3
"""
wots_demo.py - Firma Winternitz de un solo uso (WOTS), tal como la describe el
paper de Kindelia (PAPER.md, seccion 3.2): 32 cadenas, 8 bits, "constant-sum",
solo SHA3-256.

    part(i) = H(secret, byte(i))          i = 0 .. 31
    top(i)  = H^255(part(i))
    key     = H(top(0), .., top(31))
    sign(i) = H^d(i)(part(i))             d(i) = byte i del digest

Solo valen los digests cuyos 32 bytes suman exactamente 4080. Por eso el
firmante prueba distintos `salt` hasta que cuadra (~1000 intentos).

Es una demo educativa, no una implementacion auditada. No la uses para nada
que valga dinero.

Uso:
    python3 wots_demo.py            # recorre toda la demo
"""

import hashlib
import os
import time

N = 32          # numero de cadenas (= bytes del digest)
W = 255         # longitud de cada cadena (8 bits)
SUMA = 4080     # suma exigida de los 32 bytes (= 32 * 255 / 2)


def H(*partes: bytes) -> bytes:
    return hashlib.sha3_256(b"".join(partes)).digest()


def Hn(x: bytes, n: int) -> bytes:
    """Aplica H n veces."""
    for _ in range(n):
        x = H(x)
    return x


# --- claves ------------------------------------------------------------------

def keygen(secret: bytes | None = None):
    secret = secret or os.urandom(32)
    parts = [H(secret, bytes([i])) for i in range(N)]
    tops = [Hn(p, W) for p in parts]
    key = H(*tops)
    return secret, key


# --- digest "constant-sum" ---------------------------------------------------

def digest(mensaje: bytes, salt: int) -> bytes:
    return H(salt.to_bytes(8, "little"), mensaje)


def buscar_salt(mensaje: bytes) -> tuple[int, bytes]:
    """Prueba salts hasta que los 32 bytes del digest sumen 4080."""
    salt = 0
    while True:
        d = digest(mensaje, salt)
        if sum(d) == SUMA:
            return salt, d
        salt += 1


# --- firmar / verificar ------------------------------------------------------

def sign(secret: bytes, mensaje: bytes):
    salt, d = buscar_salt(mensaje)
    firma = [Hn(H(secret, bytes([i])), d[i]) for i in range(N)]
    return salt, firma


def verify(key: bytes, mensaje: bytes, salt: int, firma: list[bytes]) -> bool:
    d = digest(mensaje, salt)
    if sum(d) != SUMA:          # sin esto, cualquiera podria avanzar cadenas
        return False
    tops = [Hn(firma[i], W - d[i]) for i in range(N)]
    return H(*tops) == key


# --- por que solo se puede firmar UNA vez ------------------------------------

def log2_prob_falsificar(minimos: list[int]) -> float:
    """
    El atacante conoce, para cada cadena i, el valor en la posicion minimos[i]
    y puede calcular cualquier posicion >= minimos[i] (basta seguir hasheando).
    Puede falsificar si encuentra un digest valido e con e(i) >= minimos[i].

    Devuelve log2 de la probabilidad de que un digest valido (suma 4080) cumpla
    eso, contando exactamente con programacion dinamica.
    """
    def contar(lo):
        # numero de vectores de 32 bytes con e(i) en [lo[i], 255] y suma 4080
        dp = [0] * (SUMA + 1)
        dp[0] = 1
        for i in range(N):
            pref = [0] * (SUMA + 2)
            for s in range(SUMA + 1):
                pref[s + 1] = pref[s] + dp[s]
            nuevo = [0] * (SUMA + 1)
            for s in range(SUMA + 1):
                a, b = s - W, s - lo[i]     # sumas previas permitidas
                if b < 0:
                    continue
                nuevo[s] = pref[b + 1] - pref[max(a, 0)]
            dp = nuevo
        return dp[SUMA]

    from math import log2
    return log2(contar(minimos)) - log2(contar([0] * N))


# --- demo --------------------------------------------------------------------

def titulo(t):
    print("\n" + t + "\n" + "-" * len(t))


def main():
    titulo("1) Generar clave")
    secret, key = keygen()
    print("clave publica (32 bytes):", key.hex())

    titulo("2) Firmar")
    msg = b"Hello World"
    t = time.time()
    salt, firma = sign(secret, msg)
    d = digest(msg, salt)
    print(f"mensaje: {msg.decode()!r}")
    print(f"salt encontrado: {salt}  (intentos hasta que los bytes sumen {SUMA})")
    print(f"tamano de firma: {sum(len(x) for x in firma)} bytes  "
          f"(ML-DSA-87: 4627)  ({time.time() - t:.2f}s)")

    titulo("3) Verificar")
    print("firma valida:", verify(key, msg, salt, firma))
    print("mensaje alterado ('Hello World!'):",
          verify(key, b"Hello World!", salt, firma))

    titulo("4) Ataque: avanzar una cadena")
    # Con sign(i) cualquiera puede calcular H(sign(i)): es la firma de un digest
    # con el byte i una unidad mayor. Eso se para con la regla de suma fija.
    i = next(k for k in range(N) if d[k] < W)
    trucada = list(firma)
    trucada[i] = H(trucada[i])
    print(f"avanzo la cadena {i} un paso: el digest necesario sumaria {SUMA + 1}")
    print("firma trucada aceptada:", verify(key, msg, salt, trucada))

    titulo("5) Por que la clave es de UN solo uso")
    log1 = log2_prob_falsificar(list(d))
    print(f"con 1 firma: prob. de que un digest valido sea falsificable "
          f"= 2^{log1:.0f}")
    print("  (solo vale el propio digest firmado: imposible en la practica)")

    msg2 = b"Otro mensaje, misma clave (error!)"
    salt2, _ = sign(secret, msg2)
    d2 = digest(msg2, salt2)
    minimos = [min(a, b) for a, b in zip(d, d2)]
    log2_ = log2_prob_falsificar(minimos)
    print(f"con 2 firmas de la misma clave: prob. = 2^{log2_:.0f}")
    print(f"  -> del orden de 2^{-log2_:.0f} digests validos x ~2^10 hashes "
          f"cada uno = ~2^{-log2_ + 10:.0f} hashes (varia segun el par de firmas)")
    print("  El paper de Kindelia lo estima en ~2^49 hashes. Sea cual sea el")
    print("  numero exacto, pasa de imposible a alcanzable con hardware normal.")
    print("  Por eso cada transaccion de Kindelia trae `next`, la clave de la")
    print("  siguiente: la cuenta rota de clave en cada uso.")
    print("  ML-DSA no tiene este problema: una clave firma ilimitadas veces.")


if __name__ == "__main__":
    main()
