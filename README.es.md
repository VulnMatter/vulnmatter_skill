# Vuln Matter Skill

*[Read this in English](./README.md)*

Un **skill** listo para instalar que le enseña a cualquier agente de codificación con IA (Claude, Claude Code, ChatGPT/Codex, u otros similares) cuándo y cómo consultar la API de inteligencia de vulnerabilidades [Vuln Matter](https://vulnmatter.com), y cómo convertir su respuesta en un plan de remediación priorizado y en lenguaje claro, en lugar de un JSON crudo.

> Instalas el skill, configuras una API key, y sigues programando normalmente. El agente trae los hallazgos de Vuln Matter cuando son relevantes, ya priorizados y explicados.

No:

> Aprender la API de Vuln Matter y llamarla a mano.

---

## Índice

- [Qué contiene este repositorio](#qué-contiene-este-repositorio)
- [Cómo funciona](#cómo-funciona)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Configuración](#configuración)
- [Uso](#uso)
  - [Como skill de un agente](#como-skill-de-un-agente)
  - [Como CLI independiente](#como-cli-independiente)
- [Flujos de trabajo principales](#flujos-de-trabajo-principales)
- [Cómo se priorizan los hallazgos](#cómo-se-priorizan-los-hallazgos)
- [Referencia de la API (resumen)](#referencia-de-la-api-resumen)
- [Notas de seguridad](#notas-de-seguridad)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Compatibilidad](#compatibilidad)
- [Estado del proyecto / pendientes](#estado-del-proyecto--pendientes)
- [Licencia](#licencia)

---

## Qué contiene este repositorio

Vuln Matter es una API de inteligencia de vulnerabilidades: dado un conjunto de paquetes/versiones, IDs de CVE, una cadena CPE, o un par vendor+producto, devuelve hallazgos enriquecidos con señales de priorización: la prioridad propia de Vuln Matter, el estado CISA KEV (vulnerabilidades explotadas conocidas), EPSS (predicción de explotación), CVSS, rangos de versiones afectadas, debilidades/CWE y referencias.

Este skill **no** agrega capacidades a Vuln Matter. Empaqueta el conocimiento que un agente de codificación necesita para:

- saber **cuándo** vale la pena llamar a Vuln Matter — **sin que se lo pidan, la primera vez que toca un proyecto** con manifiestos de dependencias (este es el punto central de instalar el skill, no un extra); de forma reactiva, cuando se le pide; y de forma proactiva, cuando detecta un cambio de dependencia,
- saber **qué** enviarle (paquetes, IDs de CVE, vendor/producto, cadenas CPE),
- **combinar** las respuestas a nivel de paquete y a nivel de CVE en una sola visión coherente, y
- **explicarle** el resultado a un desarrollador en lenguaje claro, ordenado por prioridad real de remediación, en lugar de volcar el JSON crudo de la API.

Dos piezas conforman este repositorio:

| Archivo | Propósito |
|---|---|
| [`SKILL.md`](./SKILL.md) | La definición del skill que consume el agente de IA: reglas de autenticación, referencia de endpoints, los cinco flujos de trabajo principales (incluyendo el chequeo automático sin que se lo pidan), la lógica de priorización, y cómo debe explicarse el resultado. Es la fuente de verdad — léelo para el detalle completo. |
| [`scripts/vulnmatter.py`](./scripts/vulnmatter.py) | Un wrapper CLI en Python, sin dependencias externas, para la API de Vuln Matter, utilizable directamente por un agente (o por una persona) sin tener que escribir llamadas HTTP a mano. |

## Cómo funciona

Este skill se dispara con tres tipos de gatillo. El primero es la razón de instalarlo: un desarrollador (o un cliente corporativo enfocado en seguridad) no debería tener que acordarse de pedir una revisión — con solo abrir el proyecto debería bastar.

### 1. Chequeo automático — sin pedirlo, la primera vez que el agente toca el proyecto

```text
El agente empieza a trabajar de verdad en el proyecto en esta sesión
(explorándolo, respondiendo una pregunta, haciendo un cambio)
                         |
                         v
       ¿Hay manifiestos de dependencias?  (chequeo simple de archivos)
                         |
                    no --+-- sí
                    |         |
              no hace nada    v
                       ¿Ya escaneó esta sesión? --- sí --> se salta, sigue
                                     | no
                                     v
                  ¿Está seteada VULNMATTER_API_KEY?  (chequeo local, sin red todavía)
                                     |
                       no -----------+----------- sí
                       |                            |
                       v                            v
              lo menciona una vez,          Consulta a Vuln Matter por el
              brevemente, y sigue           paquete -> IDs de CVE ->
              con la tarea real             priorización (KEV, EPSS, CVSS,
                                             prioridad)
                                                     |
                                                     v
                                   Sin hallazgos: una línea y listo.
                                   Hallazgos sin urgencia: resumen corto,
                                   ofrece el detalle completo.
                                   Algo en CISA KEV / urgente: reporte
                                   completo de inmediato, sin que se lo pidan.
```

Este es el momento exacto en que se pide `VULNMATTER_API_KEY` por primera
vez: no al iniciar la sesión sin importar el contexto, ni escondido dentro
de una llamada HTTP fallida, sino justo aquí — después de confirmar que hay
algo que valga la pena revisar, y solo una vez por sesión si falta. También
es el momento en que se detecta que "hay que revisar paquetes": la
presencia de un manifiesto, chequeada tan pronto el agente hace trabajo
real en el repositorio, no en un simple saludo.

### 2. Reactivo — el desarrollador pregunta directamente, en cualquier momento

La misma consulta de paquete/CVE y explicación, mas disparada por una
pregunta directa en vez de por abrir el proyecto. Ver los ejemplos de
frases en [Uso](#uso) más abajo. Esto funciona **a discreción, en cualquier
punto de la sesión** — no está limitado al primer contacto, y un pedido
explícito siempre corre una revisión fresca contra la API en vivo,
pasando por encima del límite de "una vez por sesión" del chequeo
automático (gatillo 1).

### 3. Proactivo — cuando realmente cambia una dependencia

```text
El desarrollador cambia una dependencia (instala / actualiza / degrada / edita el manifiesto)
                         |
                         v
              El agente observa el cambio
                         |
                         v
     Consulta a Vuln Matter por el paquete (nombre + versión resuelta)
                         |
                         v
                  IDs de CVE asociados
                         |
                         v
   Priorización de Vuln Matter (KEV, EPSS, CVSS, prioridad)
                         |
                         v
   Recomendación en lenguaje claro, ordenada por prioridad, para el desarrollador
```

Este último solo se dispara donde el agente anfitrión realmente pueda
observar el cambio (un diff visible o el archivo editado) — ver
[Compatibilidad](#compatibilidad).

Ver [Flujos de trabajo principales](#flujos-de-trabajo-principales) para el
paso a paso completo detrás de cada gatillo.

## Requisitos

- Una API key de Vuln Matter ([consíguela en Vuln Matter](https://vulnmatter.com)).
- Python 3 (solo librería estándar — no requiere `pip install`) si vas a usar `scripts/vulnmatter.py` directamente.
- Un agente de codificación con IA capaz de leer instrucciones basadas en el repositorio (Claude Code, Claude, ChatGPT/Codex, u otra herramienta similar) si quieres el comportamiento de skill descrito en `SKILL.md`.

## Instalación

1. Clona o copia este repositorio (o solo los dos archivos anteriores) al lugar donde tu agente busca skills. Por ejemplo, para Claude Code:

   ```bash
   git clone https://github.com/VulnMatter/vulnmatter_skill.git .claude/skills/vuln-matter
   ```

   Para un agente que no tenga un mecanismo dedicado de "skills", basta con asegurarse de que `SKILL.md` esté incluido en el contexto/instrucciones del agente (o en el repositorio sobre el que está trabajando).

2. Configura tu API key como variable de entorno (ver [Configuración](#configuración)).

3. Sigue trabajando normalmente — el agente traerá los hallazgos de Vuln Matter cuando aplique alguno de los flujos de `SKILL.md`.

## Configuración

| Variable | Requerida | Valor por defecto | Propósito |
|---|---|---|---|
| `VULNMATTER_API_KEY` | Sí | — | Se envía como el header `X-API-Key` en cada solicitud. |
| `VULNMATTER_BASE_URL` | No | `https://api.vulnmatter.com` | Para apuntar el CLI a una instancia autoalojada. |

```bash
export VULNMATTER_API_KEY="tu-api-key-aqui"
# opcional, solo para despliegues autoalojados:
export VULNMATTER_BASE_URL="http://127.0.0.1:8000"
```

Si falta `VULNMATTER_API_KEY`, o una solicitud responde `401`/`403`, tanto el skill como el CLI están diseñados para **detenerse y decirlo explícitamente**, en lugar de omitir en silencio la verificación de seguridad.

## Uso

### Como skill de un agente

Una vez instalado, no llamas nada directamente — simplemente trabajas como siempre, y:

- **La primera vez** que el agente hace trabajo real en el proyecto en esta sesión, si hay manifiestos de dependencias, corre un chequeo automático por su cuenta y menciona el resultado brevemente (o de inmediato, en detalle completo, si aparece algo urgente) — ver [Cómo funciona](#cómo-funciona).
- **Cuando se lo pidas directamente**, por ejemplo:
  - "Analiza las dependencias de este proyecto" / "¿Estos paquetes son seguros?"
  - "Revisa mi `requirements.txt` / `package.json` / `*.csproj`"
  - "¿Qué vulnerabilidad debería arreglar primero?"
  - "Analiza este CVE" / "¿Qué implica el CVE-2025-XXXXX para nosotros?"
  - "Revisa si `<producto>` de `<vendor>` es vulnerable"
  - "Revisa los cambios de dependencias de este pull request"
  - "Vuelve a correr el chequeo de Vuln Matter" — siempre fuerza una revisión fresca y en vivo, incluso justo después de un chequeo automático
  - `/vulnmatter` (o `/vulnmatter scan` / `packages ...` / `cve ...` / `search ...`) — una convención de comando explícito, reconocida como texto plano en cualquier plataforma, y además funciona como slash command real en Claude Code vía [`.claude/commands/vulnmatter.md`](./.claude/commands/vulnmatter.md). Ver "Explicit command convention" en `SKILL.md` para la lista completa de argumentos.
- **Cuando detecte** que estás instalando, actualizando, degradando, o editando a mano un archivo de manifiesto de dependencias — de la misma forma en que podría sugerir correr un linter — siempre que el entorno donde corre le permita observar el cambio (un diff visible o el archivo editado).

### Como CLI independiente

`scripts/vulnmatter.py` no tiene dependencias de terceros — solo usa la librería estándar de Python — así que corre en cualquier lugar donde haya Python 3.

El comando todo-en-uno es `scan`: apúntalo a un proyecto y recorre el árbol
buscando manifiestos de **Python** (`requirements.txt`, `poetry.lock`),
**Node/npm** — incluyendo apps de React — (`package-lock.json`,
`yarn.lock`, `package.json` como último recurso), y **.NET**
(`packages.lock.json`, `*.csproj`, `packages.config`), extrae pares
paquete/versión concretos, los consulta en lote contra Vuln Matter, y
imprime los resultados ya ordenados por prioridad:

```bash
python scripts/vulnmatter.py scan .
python scripts/vulnmatter.py scan ruta/al/proyecto --json   # salida estructurada
```

```bash
# Consultar uno o más paquetes por nombre==versión exacta
python scripts/vulnmatter.py packages pymongo==4.6.1 nginx==1.25.1

# Lo mismo, pero vía el endpoint POST masivo (preferido para un manifiesto completo)
python scripts/vulnmatter.py packages-bulk pymongo==4.6.3 nginx==1.25.1

# Registro completo de un CVE
python scripts/vulnmatter.py cve CVE-2024-22443

# Varios CVEs a la vez
python scripts/vulnmatter.py cves CVE-2025-61772 CVE-2025-61771 CVE-2025-59830

# Solo la señal de prioridad de un CVE (más liviano que el registro completo)
python scripts/vulnmatter.py score CVE-2024-22443

# Reporte agregado de varios CVEs
python scripts/vulnmatter.py report CVE-2024-22443 CVE-2025-61772

# Búsqueda por vendor/producto
python scripts/vulnmatter.py search arubanetworks edgeconnect_sd-wan_orchestrator

# Búsqueda por cadena CPE 2.3
python scripts/vulnmatter.py cpesearch "cpe:2.3:a:arubanetworks:edgeconnect_sd-wan_orchestrator:*:*:*:*:*:*:*:*"

# Novedades recientes
python scripts/vulnmatter.py recent --time-range 7d

# Datos de tendencia
python scripts/vulnmatter.py trends --metric new_cves --time-range 90d --group-by priority
```

Cada subcomando imprime JSON formateado en stdout. Ejecuta el script sin argumentos (o con un subcomando desconocido) para ver el texto de uso completo.

## Flujos de trabajo principales

`SKILL.md` define cinco flujos de trabajo que el agente sigue según qué lo haya disparado:

0. **Chequeo automático al primer contacto** — el chequeo sin que se lo pidan descrito en [Cómo funciona](#cómo-funciona): detecta manifiestos, revisa la API key, corre el flujo 1, y reporta — breve si está limpio, completo e inmediato si aparece algo urgente (ej. CISA KEV). Corre una vez por sesión.
1. **Revisión de seguridad de dependencias** — encuentra todos los manifiestos/lockfiles del proyecto (Python, Node/npm, .NET), extrae versiones concretas de cada paquete, consulta a Vuln Matter en lote, correlaciona los CVEs devueltos, y presenta los hallazgos ordenados por prioridad de remediación (no por el orden en que aparecen en la lista). `scripts/vulnmatter.py scan` implementa esto de punta a punta.
2. **Revisión proactiva de cambios de paquetes** — cuando se está instalando/actualizando/degradando/editando una dependencia, revisa solo el/los paquete(s) que cambiaron y señala explícitamente si la nueva versión introduce algo que la anterior no tenía.
3. **Priorización de CVEs** — cuando los IDs de CVE ya se conocen (de un scanner, un aviso, o un ticket), va directo a los endpoints de CVE y produce el reporte explicado y priorizado.
4. **Investigación de vulnerabilidades por vendor/producto** — para preguntas de "¿`<producto>` está afectado?", busca por vendor/producto o cadena CPE, verifica si la versión real del proyecto cae dentro de los rangos afectados devueltos, y luego corre la priorización de CVEs sobre lo relevante.

Ver `SKILL.md` para la secuencia exacta de endpoints y llamadas detrás de cada flujo.

## Cómo se priorizan los hallazgos

El CVSS por sí solo no determina el orden de remediación. El skill le indica al agente que pondere, en conjunto:

- **Prioridad de Vuln Matter** — la señal compuesta propia de la plataforma.
- **Estado CISA KEV** — explotada activamente en el mundo real; una señal fuerte para subir de prioridad un hallazgo sin importar el CVSS.
- **EPSS** — probabilidad de explotación.
- **CVSS** (puntaje base / severidad) — la severidad *si* se explota, no la probabilidad.
- **Rangos de versiones afectadas** — ¿la versión resuelta del proyecto realmente cae dentro del rango afectado?
- **Características de explotabilidad** — vector de ataque, complejidad, privilegios requeridos, interacción del usuario, cuando estén disponibles.
- **Contexto de la aplicación** — ¿la ruta de código vulnerable es realmente alcanzable dada la forma en que el proyecto usa el paquete? (por ejemplo, un CVE que solo aplica del lado del servidor en una dependencia usada solo en build time representa menor riesgo real).

Se espera que el agente indique explícitamente cuáles de estas señales subieron o bajaron la prioridad de un hallazgo, y que mantenga visiblemente separados los **hechos provenientes de Vuln Matter** (datos del CVE, CVSS, EPSS, KEV, prioridad) de sus **propias inferencias** sobre el proyecto (alcanzabilidad, si es una dependencia de desarrollo o de producción, si una actualización probablemente rompa algo).

## Referencia de la API (resumen)

Todos los endpoints requieren el header `X-API-Key`. URL base: `https://api.vulnmatter.com`.

| Propósito | Método y ruta |
|---|---|
| Un solo paquete/versión | `GET /v1/prioritizer/packages?packages=nombre==version` |
| Varios paquetes (preferido para un manifiesto completo) | `POST /v2/prioritizer/packages` |
| Un solo CVE, registro completo | `GET /v1/prioritizer/{cve_id}` |
| Varios CVEs, con filtros | `GET /v1/prioritizer/cves?ids=...` |
| Solo la señal de prioridad | `GET /v1/prioritizer/score/{cve_id}` |
| Reporte agregado | `GET /v1/prioritizer/report/{cve_id},{cve_id2},...` |
| Búsqueda por vendor/producto | `GET /v1/prioritizer/search/{vendor}/{product}` |
| Búsqueda por cadena CPE 2.3 | `GET /v1/prioritizer/cpesearch/{cpe}` |
| Publicados recientemente | `GET /v1/prioritizer/recent?time_range=7d` |
| Vulnerabilidades por rango de fecha de publicación | `GET /v1/prioritizer/date?pubStartDate=...&pubEndDate=...` |
| Métricas de tendencia | `GET /v1/prioritizer/trends?metric=new_cves&time_range=90d&group_by=priority` |
| Sightings | `GET /v1/sighting/?vuln_id={cve_id}` |

Esta tabla es un resumen — ver la sección **Endpoint reference** de `SKILL.md` para los parámetros de consulta completos, un ejemplo anotado de respuesta de CVE, y notas sobre qué campos de la respuesta alimentan la priorización.

## Notas de seguridad

- La API key se lee de la variable de entorno `VULNMATTER_API_KEY` — nunca se codifica de forma fija en este repositorio ni se escribe en un proyecto por parte del skill.
- **Cuándo se revisa**: de forma perezosa (lazy), justo antes de la primera llamada a Vuln Matter de la sesión — después de confirmar que hay algo que valga la pena revisar (hay manifiestos, o una pregunta directa, o un cambio de dependencia), nunca al iniciar la sesión sin importar el contexto, y nunca en silencio. Si falta, el agente lo menciona una vez y sigue, en vez de bloquear la tarea o repetir el aviso.
- Se le indica al agente que nunca imprima el valor completo de la key en el chat, en logs, o al hacer eco de comandos.
- Nunca hagas commit de una key al control de versiones. Si usas un archivo `.env` local para desarrollo, asegúrate de que esté en `.gitignore`.
- Los ejemplos de solicitudes en código, documentación o chat deben usar un placeholder (`$VULNMATTER_API_KEY` o `<API_KEY>`) — nunca una key real.
- Si la key falta o es rechazada, se espera que el agente lo diga explícitamente, en lugar de presentar en silencio una revisión de código como si hubiera incluido una verificación de vulnerabilidades.

## Estructura del repositorio

```text
vulnmatter_skill/
├── README.md                    # este archivo en inglés — visión general, instalación y uso
├── README.es.md                 # traducción al español de este archivo
├── SKILL.md                     # la definición del skill que consume el agente de IA
├── .claude/
│   └── commands/
│       └── vulnmatter.md        # slash command nativo de Claude Code (`/vulnmatter`)
└── scripts/
    ├── vulnmatter.py            # wrapper CLI sin dependencias para la API de Vuln Matter
    └── README.md                # notas de configuración/uso especificas del CLI
```

## Compatibilidad

Este skill está diseñado para funcionar con cualquier agente de codificación con IA capaz de leer instrucciones basadas en el repositorio y hacer solicitudes HTTP — incluyendo, entre otros, Claude / Claude Code y ChatGPT / Codex. Intencionalmente no asume:

- un servidor MCP específico (no es requerido en esta versión; podría agregarse más adelante como una vía de integración adicional),
- un observador de sistema de archivos o un hook del gestor de paquetes universal — el comportamiento disparado por cambios (gatillo 3) solo aplica donde el agente anfitrión realmente pueda observar un cambio de dependencia.

El chequeo automático (gatillo 1) solo asume que el agente puede leer archivos del proyecto en el que está trabajando — cierto en prácticamente cualquier agente de codificación — así que es el único gatillo que debería funcionar en todas partes donde se instale este skill, sin importar los hooks específicos de cada plataforma.

Si adaptas este skill para una plataforma específica, mantén sin cambios la lógica de flujos de trabajo y priorización de `SKILL.md`, y ajusta únicamente la forma en que las instrucciones se empaquetan o invocan para esa plataforma.

## Estado del proyecto / pendientes

- El esquema exacto de respuesta de los endpoints `packages` / `packages-bulk` todavía no se ha capturado de una llamada real — solo el esquema del registro de un solo CVE está confirmado en vivo. Verificar contra una respuesta real y actualizar `SKILL.md` en consecuencia.
- Están planeados ejemplos trabajados bajo un directorio `examples/`, pero aún no se han escrito.
- La colección de Postman del proyecto también documenta una variante `Legacy` de la búsqueda de un solo CVE (`/v1/prioritizer/?cve=...` como parámetro de consulta) y una carpeta `Local` apuntando a `http://127.0.0.1:8000` para desarrollo autoalojado — ambas omitidas intencionalmente del skill público, que apunta a los endpoints alojados salvo que se sobrescriba explícitamente `VULNMATTER_BASE_URL`.
- El frontmatter de `SKILL.md` hace referencia a un archivo `LICENSE` en este repositorio; aún no se ha agregado.

## Licencia

Ver el archivo `LICENSE` de este repositorio una vez que se agregue. Mientras tanto, no hay términos de licencia publicados — trátese el contenido como reservados todos los derechos por parte del propietario del repositorio.
