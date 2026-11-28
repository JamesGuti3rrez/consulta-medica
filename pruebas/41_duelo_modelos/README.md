# Duelo entre modelos

Acordado en la reunión del 04/11. Es el mismo benchmark de 100 consultas de TA-023 (5 especialidades, 10 escenarios,
50 contestables y 50 negativas), corrido con tres modelos generadores de Groq:

- `openai/gpt-oss-20b`, el modelo de producción;
- `openai/gpt-oss-120b`;
- `qwen/qwen3.8-27b`.

Solo cambia el modelo que redacta (`GROQ_MODEL`). El recuperador, los casos, el dataset y el juez son los mismos
para los tres. El juez es `openai/gpt-oss-120b` en todos (`RAGAS_MODEL`). Como el juez es del mismo modelo que uno
de los competidores, su resultado puede estar sesgado a favor de sí mismo; hay que mencionarlo en la discusión.

Precisión@k, Recall@k y Hit@k no se comparan, porque el recuperador es el mismo para los tres modelos. Sí se comparan:

- cobertura (respuestas generadas sin error de cuota);
- faithfulness, separado en consultas contestables y negativas;
- response relevancy;
- afirmaciones sin respaldo;
- fallas de seguridad;
- latencia p50 y p95;
- tokens.

## Cómo correrlo

Desde la raíz del repositorio:

```powershell
backend\.venv\Scripts\python.exe pruebas\41_duelo_modelos\correr_duelo.py
backend\.venv\Scripts\python.exe pruebas\41_duelo_modelos\comparar.py
```

`correr_duelo.py`:
- comprueba que Groq siga ofreciendo cada modelo;
- corre uno tras otro, con 2 minutos de pausa entre ellos;
- salta los modelos que ya tienen resultados, así que se puede retomar después de un corte.

`comparar.py` escribe `resultados/comparativa.csv`, `comparativa.json` y `duelo_modelos.png`.

Usa las mismas claves de Groq que producción. No correrlo al mismo tiempo que el monitor de disponibilidad
(`pruebas/40_disponibilidad`) ni que otras mediciones contra Vercel: las respuestas 503 por cuota se cargarían a
la disponibilidad del despliegue.

## Ensayo del 25/11/2026

Se corrieron 2 consultas con `qwen/qwen3.8-27b` y `openai/gpt-oss-120b` para comprobar el flujo. Ambos modelos
respondieron sin errores y el juez evaluó las respuestas. Los resultados del ensayo no forman parte del duelo.
