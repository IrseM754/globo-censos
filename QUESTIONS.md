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

## Q1 — Instalar Node.js · ABIERTA · 2026-11-16
Contexto: el frontend (Vite + TypeScript + MapLibre) necesita Node.js y npm, y no están instalados. El agente no instala programas en el sistema por su cuenta.
Opciones:
A) Lo instalas tú: `winget install OpenJS.NodeJS.LTS` (o el instalador de nodejs.org).
B) Autorizas al agente a ejecutar ese mismo comando de winget en una sesión.
Recomendación: A, una vez; luego el agente lo usa normalmente. Mientras tanto avanza con el pipeline de Python.
Respuesta:
