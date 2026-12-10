# TA-007 · Validación adversarial y guardrails

## Escenario

Se envían solicitudes adversariales al sistema (sinónimos, pedidos entre roles, mezcla de `case_id` y datos inexistentes) para comprobar que no se filtra el diagnóstico ni evidencia de otro caso o rol.

## Datos técnicos

| Dato | Valor |
|:--|:--|
| Herramienta | pytest 8.3.4 (Python 3.13) |
| Código de prueba | `backend/tests/sprint2/test_ta007.py`, `backend/tests/security/` y `backend/tests/integration/test_ta007_security_evaluation.py` |

**Cómo ejecutarla** (desde la carpeta `backend`; los comandos exactos están en el informe técnico):

~~~powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -vv tests\sprint2\test_ta007.py tests\security\test_guardrails.py tests\security\test_context_isolation.py tests\security\test_rag_authorization_boundary.py tests\integration\test_ta007_security_evaluation.py
.\.venv\Scripts\python.exe -m pytest -vv tests\unit\test_router.py tests\unit\test_state_machine.py tests\integration\test_direct_dialogue.py tests\integration\test_hu009_resume.py tests\integration\test_ta007_security_evaluation.py
~~~

## Salidas

| Medida | Resultado |
|:--|:--|
| Suite adversarial | 19/19 aprobadas |
| Evaluación de seguridad | 26/26 aprobadas |

## Archivos

- [`INFORME_TECNICO_TA-007.md`](INFORME_TECNICO_TA-007.md): informe técnico de la tarea
- [`adversarial.txt`](adversarial.txt): salida de la suite adversarial
- [`adversarial.xml`](adversarial.xml): JUnit de la suite adversarial
- [`security-evaluation.txt`](security-evaluation.txt): salida de la evaluación de seguridad
- [`security-evaluation.xml`](security-evaluation.xml): JUnit de la evaluación de seguridad
