# Licencia de los datos

## Datos del proyecto: CC BY 4.0

Los casos clínicos sintéticos, las familias de casos, las evidencias, los índices y los manifiestos de esta carpeta (`data/`) son obra del equipo G03 del Taller Integrador de la UPAO:

- James Bryam Gutiérrez Rubio
- Rodrigo Nicolás Flores Álvarez
- Julio Eduardo Cedamanos Guevara

Se publican bajo la licencia **Creative Commons Atribución 4.0 Internacional (CC BY 4.0)**. Texto completo de la licencia: <https://creativecommons.org/licenses/by/4.0/legalcode.es>

Esta licencia permite copiar, redistribuir, adaptar y usar los datos con cualquier fin, siempre que se cite la fuente. Cita sugerida:

> Gutiérrez Rubio, J. B., Flores Álvarez, R. N. y Cedamanos Guevara, J. E. (2026). *Casos clínicos del Paciente Virtual Adaptativo* (versión 1.0.0) [Conjunto de datos]. https://github.com/JamesGuti3rrez/consulta-medica

## Excepción: casos derivados de MedQA (licencia MIT)

Los casos cuyo campo `source` registra MedQA están adaptados de preguntas del conjunto MedQA:

- Repositorio: <https://github.com/jind11/MedQA>, commit `27b02f6`.
- Licencia: MIT, © 2022 Di Jin.

Esos casos conservan la licencia MIT de su fuente y deben citarla. La procedencia y la huella SHA-256 de cada archivo original se registran en `backend/case_preparation/sources/` y en `pruebas/01_descarga_datasets/`.

## Advertencia de uso

Los casos son material educativo. Ningún médico los ha revisado todavía; esta limitación está declarada en el informe técnico. No deben usarse para decisiones clínicas reales.
