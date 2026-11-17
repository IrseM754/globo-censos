# QUESTIONS

Cómo funciona: el agente añade preguntas abiertas aquí y sigue con otra tarea. Tú respondes debajo de cada una en la línea **Respuesta:** y cambias el estado a `RESPONDIDA`. El agente las lee al empezar cada sesión.

Formato:
```
## Qn — título · ABIERTA | RESPONDIDA · AAAA-MM-DD
Contexto: …
Opciones: A) … B) …
Recomendación: …
Respuesta:
```

---

## Q1 — Instalar Node.js · RESPONDIDA · 2026-11-17
Contexto: el frontend (Vite + TypeScript + MapLibre) necesita Node.js y npm, y no están instalados. El agente no instala programas en el sistema por su cuenta.
Opciones:
A) Lo instalas tú: `winget install OpenJS.NodeJS.LTS` (o el instalador de nodejs.org).
B) Autorizas al agente a ejecutar ese mismo comando de winget en una sesión.
Recomendación: A, una vez; luego el agente lo usa normalmente. Mientras tanto avanza con el pipeline de Python.
Respuesta: Instalado por el usuario (LTS, winget). Confirmado en sesión 2026-11-17: node v26.13.1, npm 11.20.0.

## Q2 — Modos de mapa (variables de "Cultura") · RESPONDIDA · 2026-11-17
Contexto: "Cultura" agrupa variables distintas según el país (origen étnico, país de nacimiento, nacionalidad), y algunos países publican más de una del mismo tipo (p. ej. EE. UU.: raza/etnia *y* ascendencia).
Opciones:
A) Jerarquía automática con fallback silencioso (origen étnico → nacimiento → nacionalidad), una sola capa "Cultura".
B) Modos de mapa seleccionables manualmente al estilo Paradox (un botón por variable), con submenú si una variable tiene sub-variantes.
C) Modos totalmente separados: cada variable exacta del censo (incluidas sub-variantes) es su propio modo independiente, sin anidar ni fusionar.
Recomendación: B.
Respuesta: C. Variables base: lugar de nacimiento, etnicidad, nacionalidad, idioma, religión — todas seleccionables manualmente, sin jerarquía ni fallback oculto. Cuando un país publique más de una variable del mismo tipo, cada una es un modo propio.

## Q3 — Nivel geográfico por país · RESPONDIDA · 2026-11-17
Contexto: cada país censa a niveles distintos (condado/estado en EE. UU., NUTS en Europa, división censal/provincia en Canadá); fijar un único nivel por país pierde detalle donde existen datos más finos.
Opciones:
A) Un nivel fijo por país (el más fino disponible).
B) Varios niveles por país, seleccionables manualmente (no solo por zoom), con uno marcado como prioritario.
Recomendación: B.
Respuesta: B. Se estudia país por país; estándar: EE. UU. con condado (prioridad principal) y estado, ambos seleccionables. Mismo criterio donde aplique en Europa (NUTS-3 con alternancia a NUTS-2/municipios) y Canadá.

## Q4 — Umbral del rayado secundario · RESPONDIDA · 2026-11-17
Contexto: define cuándo y cómo se raya una región con el color de su segunda categoría.
Opciones:
A) 15 % fijo para todas las capas.
B) 15 % por defecto + deslizador configurable (5–30 %).
C) Umbral distinto por capa (religión más alto, lengua más bajo).
Recomendación: B.
Respuesta: 10 % de umbral de activación, igual para las tres capas, con **intensificación progresiva** del rayado (más densidad/opacidad) a medida que crece la proporción de la categoría secundaria por encima del 10 %, en vez de un rayado binario de intensidad fija.

## Q5 — Categorías pequeñas y paleta de color · RESPONDIDA · 2026-11-17
Contexto: el panel siempre muestra el desglose literal completo del censo (regla 3); esta decisión es solo sobre qué color pinta cada región en el mapa cuando hay decenas o cientos de categorías.
Opciones:
A) Agrupar en "Otras" por debajo de un umbral, solo para colorear; "Otras" nunca da color/rayado a una región.
B) Top-N categorías con color propio y el resto en gris "diverso".
C) Paleta por familia de categorías (grupos de etnias/religiones/lenguas emparentadas en el mismo tono) en vez de un "Otras" genérico.
Recomendación: A.
Respuesta: C — paleta por familias, inspirada en los colores de los mapas de cultura y religión de Europa Universalis IV.
Pendiente antes de implementar (Fase 3): proponer en este fichero la lista concreta de familias y su color para aprobación explícita, como exige la regla 3 (toda agrupación de categorías étnicas/religiosas/lingüísticas necesita aprobación, aunque sea solo para el color).
