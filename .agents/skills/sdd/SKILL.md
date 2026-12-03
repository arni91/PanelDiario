---
name: sdd
description: Úsala al redactar, revisar o cambiar una spec (cualquier fichero de specs/) o al implementar y validar una funcionalidad que tenga spec.
---
# Spec-Driven Development (SDD)
- **Proporción**: un arreglo o un ajuste, un plan de unas líneas en la conversación; una funcionalidad, una spec en `specs/NNN-nombre/spec.md`. La medida la propone el agente y la aprueba el usuario antes del código.
- **La spec manda**: lo que no está en la spec no se implementa; si falta una decisión, va a «Dudas abiertas» y se pregunta. Un cambio de requisitos se hace primero en la spec y después en el código.
- NNN es el siguiente número libre en todo `specs/` (aunque el proyecto agrupe las specs por áreas, `specs/<área>/NNN-nombre/`).
- Plan y tareas, a criterio del agente: en `plan.md` y `tasks.md` si la funcionalidad es grande o va a durar varias sesiones.
- Terminado: cada requisito con su test o su comprobación, tests en verde y documentación al día.

## Plantilla de spec (spec.md)
```
# Spec NNN — <Nombre>
Estado: borrador | aprobada | implementada
## Contexto y objetivo
## Requisitos funcionales
## Requisitos no funcionales (solo si los hay)
## Casos límite
## Fuera de alcance
## Criterios de aceptación
## Dudas abiertas
- [NECESITA ACLARACIÓN] <duda>
```
La spec dice el qué y el porqué; nada de stack, arquitectura ni nombres de ficheros.

## Requisitos en EARS
- RF-x: CUANDO <evento>, EL SISTEMA <respuesta>.
- RF-x: SI <condición no deseada>, ENTONCES EL SISTEMA <respuesta>.
- RF-x: MIENTRAS <estado>, EL SISTEMA <respuesta>.
- RF-x: EL SISTEMA <comportamiento permanente>.

Cada RF es verificable: nada de «rápido» o «bonito» sin un criterio medible.
