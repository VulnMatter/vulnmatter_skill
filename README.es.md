<p align="center">
  <a href="https://vulnmatter.com">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/logo-dark.svg">
      <img src="./assets/logo.svg" alt="VulnMatter" width="340">
    </picture>
  </a>
</p>

<p align="center"><strong>Prioriza lo que importa en el caos de las vulnerabilidades, desde Claude.</strong></p>

<p align="center"><a href="./README.md">English</a> · <a href="https://vulnmatter.com">Sitio web</a> · <a href="#instalación">Instalación</a> · <a href="#ejemplos">Ejemplos</a></p>

---

El plugin de VulnMatter conecta a Claude con la inteligencia de vulnerabilidades de VulnMatter. Pregunta con tus palabras: Claude consulta VulnMatter, ordena los resultados por riesgo real y explica qué hacer.

Incluye dos cosas:

- **La conexión** con el servidor MCP de VulnMatter, que le da a Claude toda la API de VulnMatter con dos herramientas: `search`, para encontrar una operación, y `execute`, para llamarla
- **Ocho skills**, uno por caso de uso, que le indican a Claude qué operaciones usar y cómo leer los resultados

## Instalación

Necesitas [Claude Code](https://code.claude.com/docs) y una clave de API de VulnMatter, que puedes solicitar en [vulnmatter.com](https://vulnmatter.com).

En una sesión de Claude Code, ejecuta:

```text
/plugin marketplace add VulnMatter/vulnmatter_skill
/plugin install vulnmatter@vulnmatter
```

Claude Code te pide la clave de API y la guarda en su almacén de credenciales. Después ejecuta `/reload-plugins` y comprueba con `/mcp` que `vulnmatter` esté conectado.

Para instalarlo desde una copia local, usa la ruta de la carpeta en el primer comando:

```text
/plugin marketplace add C:\ruta\a\vulnmatter_skill
```

Para cambiar la clave más adelante, ejecuta `/plugin configure vulnmatter@vulnmatter`.

## Qué puedes hacer

| Skill | Para qué sirve | Comando |
|---|---|---|
| Panorama | Ver el estado general de un período, como en el panel web | `/vulnmatter:overview 7d` |
| CVE principales | Listar los CVE más importantes o más recientes | `/vulnmatter:top-cves 7d critical` |
| Tendencias | Ver cuántos CVE aparecen por severidad, fabricante o ecosistema | `/vulnmatter:trends 30d vendor` |
| Consulta de CVE | Entender un CVE u ordenar una lista para corregirla | `/vulnmatter:cve-lookup CVE-2024-22443` |
| Búsqueda de producto | Saber si un producto o una versión está afectada | `/vulnmatter:product-search apache http_server 2.4.58` |
| Revisión de dependencias | Revisar los paquetes de tu proyecto | `/vulnmatter:dependency-check` |
| Actividad de amenazas | Ver qué se está explotando y las señales de explotación de un CVE | `/vulnmatter:threat-activity CVE-2024-31971` |
| Reporte | Preparar un reporte para tu equipo o la gerencia | `/vulnmatter:report CVE-2025-61772 CVE-2025-61771` |

No hace falta usar los comandos. Claude elige el skill según lo que pidas, y revisa las dependencias por su cuenta la primera vez que trabaja en un proyecto que las tiene.

## Ejemplos

### Empezar el día

> ¿Qué debería saber sobre vulnerabilidades esta semana?

Claude combina tendencias, CVE explotados y publicaciones recientes. Responde con lo más importante, las cifras, cinco CVE para corregir primero y los fabricantes más afectados.

### Encontrar los CVE que importan

> Dame los CVE más críticos de las últimas 24 horas

> ¿Qué CVE publicados este mes ya se están explotando?

Recibes una tabla ordenada con el producto, lo que permite el CVE y sus señales. VulnMatter no mide qué tan común es un CVE, así que "los más comunes" se ordenan por explotación.

### Seguir las tendencias

> ¿Cómo han cambiado los CVE críticos en los últimos 90 días?

> ¿Qué fabricantes tuvieron más CVE nuevos este mes?

Recibes la dirección, los totales y una tabla, además de un gráfico si la aplicación puede mostrarlo.

### Entender un CVE

> ¿Qué implica CVE-2024-22443 para nosotros?

VulnMatter devolvió estas señales para ese CVE en mayo de 2025:

| CISA KEV | Prioridad | EPSS | CVSS |
|---|---|---|---|
| No | 2 | 0,9 % | 8,8 alta |

La severidad es alta, pero la explotación es poco probable, así que va después de cualquier CVE que ya se esté explotando, aunque ese tenga un CVSS menor. Claude lo explica, compara tu versión con el rango afectado y te da la corrección.

### Ordenar la lista de un escáner

> ¿Cuál de estos corrijo primero? CVE-2025-61772, CVE-2025-61771, CVE-2025-59830

### Revisar un producto

> ¿Es vulnerable Apache HTTP Server 2.4.58?

Recibes un sí, un no o un "no está claro", los CVE que aplican a esa versión y la versión mínima que los corrige todos.

### Revisar tu proyecto

> ¿Son seguras mis dependencias?

> Voy a actualizar pymongo a 4.6.3. ¿Trae algo nuevo?

Claude lee tus archivos de dependencias, consulta VulnMatter en lote y te dice qué paquetes actualizar y cuáles no se pudieron revisar.

### Compartir los resultados

> Escribe un resumen ejecutivo de estos hallazgos para la gerencia

## Cómo se ordenan los hallazgos

El CVSS por sí solo no decide el orden. Claude mira estas señales, en este orden:

1. **CISA KEV**: se sabe que la vulnerabilidad se ha explotado
2. **Prioridad de VulnMatter**: `1+` y `1` son lo más urgente, `4` lo menos urgente, y `0` significa que aún no tiene puntaje
3. **Puntaje de VulnMatter**: de 0 a 100, ordena los CVE con la misma prioridad
4. **EPSS**: la probabilidad de explotación
5. **CVSS**: la severidad si se llega a explotar

También considera tu versión y cómo usa el paquete tu proyecto, e indica qué partes son su propia evaluación.

## Archivos de dependencias compatibles

| Ecosistema | Lectura automática |
|---|---|
| Python | `requirements.txt`, `poetry.lock` |
| Node.js | `package-lock.json`, `yarn.lock` y `package.json` cuando no hay archivo de bloqueo |
| .NET | `packages.lock.json`, `*.csproj`, `packages.config` |

Con otros, como `go.mod`, `pom.xml` o `Cargo.lock`, el script avisa que no los leyó y Claude los lee directamente. La lectura automática requiere Python 3, sin paquetes adicionales.

## Línea de comandos

El script también funciona sin Claude. Llama directamente a la API de VulnMatter y toma la clave de una variable de entorno:

```bash
export VULNMATTER_API_KEY="tu-clave-de-api"     # PowerShell: $env:VULNMATTER_API_KEY = "tu-clave-de-api"

python scripts/vulnmatter.py scan .              # revisar un proyecto
python scripts/vulnmatter.py scan . --json       # lo mismo, en JSON
python scripts/vulnmatter.py manifest .          # solo listar paquetes, sin clave
python scripts/vulnmatter.py cve CVE-2024-22443
python scripts/vulnmatter.py recent --time-range 7d
python scripts/vulnmatter.py trends --time-range 90d --group-by vendor
```

Todos los comandos están en [scripts/README.md](./scripts/README.md) (en inglés).

## Seguridad y privacidad

- Tu clave de API se envía solo al servidor MCP de VulnMatter. No está en los archivos del plugin, y Claude no la pide en el chat.
- El plugin envía a VulnMatter lo que consultas: nombres y versiones de paquetes, identificadores de CVE y nombres de fabricantes o productos. No envía tu código fuente.
- "Sin hallazgos conocidos" no significa que un paquete sea seguro.

## Solución de problemas

| Problema | Qué hacer |
|---|---|
| `vulnmatter` no está conectado, o aparece un error 401 o 403 | Revisa la clave con `/plugin configure vulnmatter@vulnmatter` |
| No aparecen los skills | Ejecuta `/reload-plugins` o abre una sesión nueva |
| No se encuentra `python3` en Windows | Instala Python 3. Claude puede usar `python` en su lugar |
| Muchos CVE salen sin puntaje | Se acaban de publicar. Vuelve a consultarlos más tarde |

## Compatibilidad

| Aplicación | Estado |
|---|---|
| Claude Code | Compatible por completo |
| Chat de Claude y Cowork | Los skills cargan, pero la conexión necesita inicio de sesión con OAuth, que el servidor MCP aún no ofrece |
| Otros agentes | Usa [SKILL.md](./SKILL.md), una versión independiente que funciona con el script |

## Contenido

```text
.claude-plugin/   manifiestos del plugin y del marketplace, y la conexión MCP
skills/           un skill por caso de uso
references/       reglas y ejemplos de código que comparten los skills
scripts/          herramienta de línea de comandos
assets/           logo
SKILL.md          versión independiente para otros agentes
```

## Licencia

Aún no se ha publicado una licencia. Mientras tanto, todos los derechos están reservados por el propietario de este repositorio.
