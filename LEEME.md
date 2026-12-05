# Firmas post-cuánticas reales (NIST PQC)

Firma y verifica mensajes con los algoritmos que el NIST estandarizó en 2024:
**ML-DSA (Dilithium)**, **Falcon** y **SPHINCS+**. Resistentes a ordenadores
cuánticos. A diferencia de los bloques "post-quantum" que circulan por redes,
este **incluye la clave pública** y por tanto **cualquiera puede verificarlo**.

## Instalación

```bash
pip install quantcrypt
```

## Uso

```bash
# 1) Generar tu par de claves (crea alice.sk y alice.pk)
python3 pqc_firma.py keygen --alg ML-DSA-65 --nombre alice

# 2) Firmar (la clave pública queda incrustada en el mensaje)
python3 pqc_firma.py sign --sk alice.sk --mensaje "Hola mundo" --out firmado.txt

# También puedes firmar un fichero entero:
python3 pqc_firma.py sign --sk alice.sk --fichero documento.pdf --out documento.firma

# 3) Verificar (cualquiera, solo con el fichero firmado)
python3 pqc_firma.py verify --fichero firmado.txt
```

## Extra: firma hash-based de un solo uso (WOTS)

`wots_demo.py` implementa desde cero la firma Winternitz que usa Kindelia
(solo SHA3-256, 1 024 bytes, una firma por clave) y muestra por qué no se puede
reutilizar la clave. Comparativa con ML-DSA y PQSB en
[`COMPARATIVA_PQSB_vs_MLDSA.md`](COMPARATIVA_PQSB_vs_MLDSA.md).

```bash
python3 wots_demo.py
```

## Algoritmos (`--alg`)

| Nombre | Familia | Firma aprox. | Notas |
|---|---|---|---|
| `ML-DSA-44` | Dilithium | ~2,4 KB | el más ligero |
| `ML-DSA-65` | Dilithium | ~3,3 KB | **recomendado por defecto** |
| `ML-DSA-87` | Dilithium | ~4,6 KB | máxima seguridad Dilithium |
| `Falcon-512` / `Falcon-1024` | Falcon | ~0,7 / 1,3 KB | firmas pequeñas |
| `SPHINCS+-fast` / `SPHINCS+-small` | SPHINCS+ | grandes | hipótesis criptográficas mínimas |

## Qué prueba una firma válida (y qué no)

- **Sí prueba**: que el mensaje **no se ha alterado** ni un byte, y que lo firmó
  **quien posee la clave privada** correspondiente a esa huella.
- **No prueba por sí solo**: que la clave pública sea de la persona que crees.
  Para eso debes comparar la **huella** (`Key-Fingerprint`) por un canal de
  confianza aparte (en persona, por otro medio ya verificado...). Es el mismo
  modelo que PGP.

## La clave privada

El fichero `.sk` es tu secreto: con él se puede firmar en tu nombre. No lo
compartas ni lo subas a ningún sitio. Reparte solo el `.pk` (o la huella).
