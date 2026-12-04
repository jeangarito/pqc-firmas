# Flujo ML-DSA-87 con OpenSSL (CLI)

Requiere **OpenSSL 3.5 o superior** (las versiones 3.0–3.4 NO traen ML-DSA).
Comprueba tu versión:  `openssl version`

```bash
# 1) Generar la clave privada ML-DSA-87
openssl genpkey -algorithm ML-DSA-87 -out private.pem

# 2) Derivar la clave pública
openssl pkey -in private.pem -pubout -out public.pem

# 3) Fingerprint de la pública (SHA-512 del DER) — tu comando original
openssl pkey -pubin -in public.pem -outform DER | openssl dgst -sha512

# 4) Firmar exactamente 'Hello World' (sin salto de línea: printf, no echo)
printf 'Hello World' > mensaje.txt
openssl pkeyutl -sign -inkey private.pem -rawin -in mensaje.txt -out firma.bin

# 5) Verificar
openssl pkeyutl -verify -pubin -inkey public.pem -rawin -in mensaje.txt -sigfile firma.bin
# -> "Signature Verified Successfully"
```

Notas:
- `-rawin` indica que se firma el mensaje entero (ML-DSA es "one-shot",
  no se le pasa un hash previo).
- Usa `printf`, no `echo`, para no añadir un `\n` que cambiaría la firma.
- La firma ML-DSA-87 ocupa 4627 bytes.
- Algoritmos equivalentes: `ML-DSA-44`, `ML-DSA-65`, o SLH-DSA (SPHINCS+)
  con `-algorithm SLH-DSA-SHA2-128s`, etc.

## Interoperabilidad (verificado)
Una firma ML-DSA-87 hecha con OpenSSL la valida quantcrypt, y viceversa:
ambos siguen FIPS 204 con firma pura y contexto vacío. Son intercambiables.
