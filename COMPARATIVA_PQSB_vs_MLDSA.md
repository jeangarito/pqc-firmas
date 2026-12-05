# PQSB (Espresso Systems) vs ML-DSA (y Kindelia, Solana): caminos post-cuánticos

Comparación entre el enfoque de este repo (**ML-DSA**, firmas basadas en
retículos) y **Practical Quantum Safe Bitcoin (PQSB)** de Espresso Systems
(firmas *hash-based* de un solo uso, metidas en Bitcoin Script sin soft fork).

- Paper PQSB: https://github.com/EspressoSystems/PQSB (`Paper/introspection-pqsb.pdf`)
- ML-DSA: FIPS 204 (NIST, 2024), familia Dilithium.

Las dos son criptografía post-cuántica real y verificable. No compiten: resuelven
problemas distintos. Los datos de PQSB vienen de su propio paper; algunos se
leyeron textualmente de la fuente LaTeX y otros de un resumen, así que trátalos
como "lo que afirma el paper", no como medición independiente.

---

## En qué se basa cada una

| | ML-DSA (este repo) | PQSB (Espresso) |
|---|---|---|
| Familia | Retículos (Module-LWE / Module-SIS) | Hash-based, OTS estilo Lamport/HORS |
| Supuesto de seguridad | Dureza de problemas de retículos | Solo funciones de un sentido (resistencia de preimagen del hash) |
| Modelo | Estándar, demostraciones en el modelo estándar/ROM | Oráculo aleatorio para hashes y para el "puzzle" |

**Matiz importante:** el supuesto de PQSB es el **más conservador posible**. Una
firma no puede existir con menos que "funciones de un sentido", y los hashes son
lo más estudiado y confiable del arsenal criptográfico. ML-DSA apuesta por que
los problemas de retículos son difíciles: es un supuesto más fuerte (más cosas
que asumir), pero a cambio obtiene propiedades que el hash-based no tiene.

---

## Reutilización de clave: la diferencia práctica más grande

- **ML-DSA: multi-uso.** Un par de claves firma mensajes ilimitados. Tu
  `private.pem` sirve para siempre.
- **PQSB: de un solo uso (one-time).** Según su propio modelo, *"the key pair is
  used for at most one signing request"*. Cada gasto necesita clave y dirección
  nuevas. El estado del firmante es un nonce + contador de reintentos.

Esto encaja con Bitcoin, que ya desaconseja reutilizar direcciones, pero es una
restricción seria: reutilizar una clave PQSB rompe su seguridad. ML-DSA no tiene
ese problema.

---

## Por qué PQSB existe (y por qué no se usa ML-DSA en Bitcoin)

Esta es la clave de todo. **Bitcoin Script no tiene ninguna instrucción para
verificar una firma de retículos.** Meter ML-DSA en Bitcoin exigiría un *soft
fork* (un opcode nuevo), que es justo lo que la comunidad tarda años en acordar.

La genialidad de PQSB es construir una firma hash-based **reutilizando opcodes
que Bitcoin ya tiene hoy**:
- `OP_CHECKSIG` se usa solo como comprobación algebraica del *digest* de la
  transacción, no por la seguridad de ECDSA (el paper dice explícitamente
  *"Security does not assume that ECDSA signatures are hard to forge"*).
- `OP_CODESEPARATOR` y `OP_FINDANDDELETE` cambian el digest por posición.
- El nonce va en un `OP_RETURN`.

Lo llaman **"introspection signature"**: el verificador comprueba firmas base
sobre cadenas cortas pero solo llega al mensaje a través de un *puzzle
predicate* (un oráculo con probabilidad de acierto `p`; el firmante hace ~`k/p`
intentos, un falsificador ~`p^(-k)`). Firmar es, en la práctica, una **búsqueda
tipo solver**, no un cálculo directo.

---

## Tamaño y velocidad

| | ML-DSA-87 | ML-DSA-44 | PQSB (según paper) |
|---|---|---|---|
| Firma | 4 627 bytes | 2 420 bytes | no es un único número; huella on-chain abajo |
| Clave pública | 2 592 bytes | 1 312 bytes | — |
| Firmar | milisegundos | milisegundos | segundos a ~30 min según el nivel |
| Verificar | milisegundos | milisegundos | `k` verif. base + `k` puzzle (en Script) |

**Huella on-chain de PQSB (del paper):**
- Legacy, 124 bits: script ~9 987 bytes, gasto ≤ ~1 795 vbytes (relay no estándar).
- SegWit, 91 bits (medido en mainnet): ~1 173 vbytes, 45 ítems de witness.

**Tiempos de firma de PQSB (del paper):**
- Legacy 124 bits: ~2,36 s en una RTX 5090; ~17 s en un MacBook M3.
- SegWit 91 bits: ~30 min de búsqueda en una RTX 5090.
- 80 bits: ~1 s en GPU, ~1 min en portátil.

Es decir: ML-DSA firma y verifica en milisegundos con tamaños fijos; PQSB tarda
de segundos a minutos (es una búsqueda probabilística) pero a cambio cabe en
Bitcoin hoy.

---

## Niveles de seguridad que afirma PQSB

- 124 bits clásicos de resistencia a falsificación (~2^28,7 intentos esperados).
- 91 bits para gastos "en vuelo" (en el mempool); 80 bits en ~1 s.
- ~150 bits para monedas sin gastar (nada se revela hasta el gasto).
- Cuántico (resumen): búsqueda tipo Grover estimada en ~2^46 a 91 bits, ~2^62 a
  124 bits. El paper **no** reclama formalmente categoría NIST 1 y dice que aún
  falta estudiar qué nivel es "suficiente" para Bitcoin.

ML-DSA, en cambio, está parametrizado a las categorías NIST (ML-DSA-44 ≈ cat 2,
65 ≈ cat 3, 87 ≈ cat 5) y es un estándar cerrado.

---

## Madurez (sé honesto con esto)

| | ML-DSA | PQSB |
|---|---|---|
| Estado | Estándar NIST FIPS 204 (2024) | Prototipo experimental (dic 2026) |
| Revisión | Años de criptoanálisis público | Recién publicado |
| Auditoría | Implementaciones auditadas | *"Nothing here has been audited"* |
| Pruebas formales | — | Matemáticas verificadas en Lean; **los scripts NO** |

El propio README de PQSB avisa: *"This is experimental software. Do not trust it
with coins you cannot afford to lose."* Esa honestidad es buena señal, pero
significa justo lo que dice: no es para fondos serios todavía.

---

## Resumen

- **ML-DSA**: firma de propósito general, estándar, rápida, multi-uso, tamaño
  fijo. No cabe en Bitcoin sin soft fork. Ideal para firmar mensajes, documentos,
  TLS, lo que sea (es lo que usa este repo).
- **PQSB**: firma a medida para gastar BTC hoy, sin cambiar el protocolo,
  apoyándose en supuestos mínimos (solo hashes). A cambio: de un solo uso, firma
  lenta (búsqueda), huella grande y todavía experimental.

No es "una mejor que otra": PQSB resuelve el problema concreto de "proteger mis
bitcoins contra cuánticos **sin esperar a un soft fork**", y ML-DSA resuelve el
de "firmar cualquier cosa con un estándar probado". Mismo objetivo de fondo
(resistir a cuánticos), dos familias y dos nichos distintos.

---

## Tercer caso: Kindelia (WOTS)

Kindelia (https://github.com/kindelia/Kindelia, `PAPER.md` §3.2) es una cadena
nueva de Victor Taelin que usa **firmas Winternitz de un solo uso (WOTS)** sobre
SHA3-256: 32 cadenas de 8 bits, en variante *constant-sum* (los 32 bytes del
digest deben sumar 4 080; el firmante prueba `salt` hasta que cuadra, unos
~1 000 intentos). Firma de **1 024 bytes**, verificación de 4 080 hashes (< 2 ms).

Está en la misma familia que PQSB (solo hashes, un solo uso) pero en otro nicho:
como es una cadena nueva, no tiene que encajar en Bitcoin Script, y podría haber
elegido ML-DSA. No lo hizo porque quiere que **todo** el protocolo descanse en un
único primitivo (SHA3-256) y que el cliente completo quepa en < 10k líneas.

| | ML-DSA-87 (este repo) | Kindelia (WOTS) | PQSB |
|---|---|---|---|
| Base | Retículos | Solo SHA3-256 | Solo hashes |
| Usos por clave | Ilimitados | **Uno** (cada tx trae `next`, la clave siguiente) | **Uno** |
| Firma | 4 627 bytes | 1 024 bytes | variable (~1–10 KB on-chain) |
| Firmar | directo, ms | buscar `salt` (~1 000 hashes) | buscar puzzle (s – min) |
| Dónde | cualquier cosa | su propia cadena nueva | Bitcoin actual, sin soft fork |
| Madurez | estándar NIST | testnet hecha en 2 días, código escrito por IA sin revisar (según su autor) | experimental, sin auditar |

**Ojo:** reutilizar una clave WOTS dos veces baja el coste de falsificar a unos
~2^49 hashes según el paper (alcanzable). `wots_demo.py` lo calcula exactamente
para dos firmas concretas.

Pruébalo:

```bash
python3 wots_demo.py
```

La demo implementa el esquema del paper desde cero (~100 líneas, solo `hashlib`):
firma, verifica, rechaza un mensaje alterado, rechaza el truco de "avanzar una
cadena" (gracias a la suma fija) y calcula cuánto se debilita la clave al firmar
dos veces.

**Nota:** cualquier token "Kindelia" que circule hoy en Solana u otras cadenas
no es del proyecto: el autor prometió no ganar dinero con el lanzamiento, y la
red aún no existe.

---

## Cuarto caso: Solana (hoja de ruta, dic 2026)

Fuente: anuncio "How Solana is going post-quantum" (imagen difundida en X). Se
resume tal cual lo afirma el anuncio, sin verificación independiente.

**Lo que dice:**
- Firmas post-cuánticas funcionando en un cluster de pruebas desde oct 2026
  (18,5k TPS). Objetivo para mainnet: 31 mar 2027 (activos) y fin de 2027
  (consenso).
- **Transaction v1** (sept 2026): tamaño máximo de transacción de 1 232 a
  **4 096 bytes**, para que quepan firmas post-cuánticas.
- **Claves de respaldo:** cada titular registra de antemano claves de
  recuperación en **varios esquemas NIST** (el anuncio dice tres, sin nombrarlos).
  Si uno se rompe, la red deja de aceptarlo y pasa a otra clave del titular.
- **Ed25519-PoKoS** (Anza): prueba de conocimiento cero de que posees la clave,
  válida incluso si se rompe la curva.
- **Quantumglow:** sustituye BLS12-381 en el consenso (Alpenglow) por un esquema
  **hash-based** que cabe en un solo paquete.

### Qué firma cabe en 4 096 bytes

| Esquema | Firma | Clave pública | ¿Firma cabe? |
|---|---|---|---|
| Falcon-512 (FN-DSA) | 666 | 897 | ✅ de sobra |
| WOTS (Kindelia) | 1 024 | 32 | ✅ |
| ML-DSA-44 | 2 420 | 1 312 | ✅ (firma + clave también) |
| ML-DSA-65 | 3 309 | 1 952 | ✅ solo la firma; con la clave no |
| **ML-DSA-87 (este repo)** | **4 627** | 2 592 | ❌ |
| SLH-DSA-128s (SPHINCS+) | 7 856 | 32 | ❌ |

La transacción lleva además cuentas, instrucciones, etc., así que el margen real
es menor. Conclusión práctica: el ML-DSA-87 de este repo (nivel 5) **no entra**
en una transacción de Solana; una cadena usará ML-DSA-44/65 o Falcon.

### Crypto-agility (Solana) vs "V1 es final" (Kindelia)

| | Kindelia | Solana |
|---|---|---|
| Esquemas | uno (WOTS sobre SHA3-256) | varios NIST registrados a la vez |
| Si el esquema cae | no hay plan B: el protocolo no cambia | la red lo desactiva y usa otra clave |
| Apuesta | no necesitar cambios nunca | poder cambiar rápido |

Las dos son coherentes: Kindelia minimiza supuestos (solo un hash) para no tener
que cambiar; Solana asume que algún esquema puede caer y se prepara para rotar.

### Por qué tu seed phrase te protege

En Ed25519 la clave privada se **deriva con un hash (SHA-512) desde la semilla**.
Un ordenador cuántico podría sacar el escalar de la curva a partir de la clave
pública (Shor), pero no invertir el hash para llegar a la semilla. Por eso, con
una prueba de conocimiento cero sobre la semilla (PoKoS), el dueño legítimo
puede demostrar que lo es sin revelarla. **Si tu wallet viene de una seed
phrase, guárdala offline: es tu seguro cuántico.**
