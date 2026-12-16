import pytest

from server.domain import Intent, SessionPhase
from server.engine.state_machine.service import ClinicalStateMachine


def test_state_machine_tracks_progress_without_forcing_agent_pipeline():
    machine = ClinicalStateMachine()
    phase = machine.advance(SessionPhase.PRESENTACION, Intent.ASK_PATIENT)
    assert phase == SessionPhase.ANAMNESIS
    phase = machine.advance(phase, Intent.REQUEST_LAB)
    assert phase == SessionPhase.EXAMENES
    # Volver al paciente no hace retroceder la fase ni impide el routing.
    assert machine.advance(phase, Intent.ASK_PATIENT) == SessionPhase.EXAMENES
    assert machine.advance(phase, Intent.PROPOSE_HYPOTHESIS) == SessionPhase.HIPOTESIS


def test_closing_phase_allows_consultation_intents_without_reopening_or_regressing():
    machine = ClinicalStateMachine()

    assert machine.advance(SessionPhase.CIERRE, Intent.ASK_PATIENT) == SessionPhase.CIERRE
    assert machine.advance(SessionPhase.CIERRE, Intent.REQUEST_LAB) == SessionPhase.CIERRE
    assert machine.advance(SessionPhase.CIERRE, Intent.FINISH) == SessionPhase.CIERRE
    assert machine.advance(SessionPhase.FINALIZADA, Intent.ASK_PATIENT) == SessionPhase.FINALIZADA


def test_unknown_phase_or_intent_is_rejected_with_a_clear_error():
    machine = ClinicalStateMachine()

    with pytest.raises(ValueError, match="Fase clínica no válida"):
        machine.advance("fase_desconocida", Intent.ASK_PATIENT)
    with pytest.raises(ValueError, match="Intención clínica no válida"):
        machine.advance(SessionPhase.ANAMNESIS, "intencion_desconocida")


def test_avatar_keeps_case_vitals_and_records_alerts_without_simulating_complications():
    machine = ClinicalStateMachine()
    case = {
        "public": {
            "items": [
                {"evidence_id": "CSE-001.vital.fc", "category": "signo_vital", "label": "FC", "value": 74, "unit": "/min"},
                {"evidence_id": "CSE-001.sintoma.dolor", "category": "sintoma", "label": "Dolor", "text": "Leve"},
            ]
        }
    }
    initial = machine.initial_avatar_state(case)
    alert = {"code": "case_contraindication", "message": "Revisar la propuesta."}

    updated = machine.update_avatar_state(initial, SessionPhase.DIAGNOSTICO, [alert])

    assert initial["vitals"] == [
        {"evidence_id": "CSE-001.vital.fc", "label": "FC", "value": 74, "unit": "/min"}
    ]
    assert updated["vitals"] == initial["vitals"]
    assert updated["gesture"] == "thinking"
    assert updated["alerts"] == [alert]
    assert updated["complications"] == []


# Tabla completa de transiciones (grafo de estados de caja blanca, T01–T21): cada fase × cada intención.
# El oráculo está escrito a mano, no derivado del código: A=anamnesis, E=exámenes, H=hipótesis, D=diagnóstico.
_P, _A, _E, _H, _D, _C, _F = (SessionPhase.PRESENTACION, SessionPhase.ANAMNESIS, SessionPhase.EXAMENES,
                              SessionPhase.HIPOTESIS, SessionPhase.DIAGNOSTICO, SessionPhase.CIERRE,
                              SessionPhase.FINALIZADA)
_DESTINO_ESPERADO = {
    #                ask_patient ask_assistant examine lab radiology specialist hypothesis diagnosis treatment finish
    _P: (_A, _A, _A, _E, _E, _E, _H, _D, _D, _C),
    _A: (_A, _A, _A, _E, _E, _E, _H, _D, _D, _C),
    _E: (_E, _E, _E, _E, _E, _E, _H, _D, _D, _C),
    _H: (_H, _H, _H, _H, _H, _H, _H, _D, _D, _C),
    _D: (_D, _D, _D, _D, _D, _D, _D, _D, _D, _C),
    _C: (_C,) * 10,
    _F: (_F,) * 10,
}
_INTENCIONES = (Intent.ASK_PATIENT, Intent.ASK_ASSISTANT, Intent.EXAMINE, Intent.REQUEST_LAB,
                Intent.REQUEST_RADIOLOGY, Intent.REQUEST_SPECIALIST, Intent.PROPOSE_HYPOTHESIS,
                Intent.PROPOSE_DIAGNOSIS, Intent.PROPOSE_TREATMENT, Intent.FINISH)


@pytest.mark.parametrize("fase", list(_DESTINO_ESPERADO), ids=lambda fase: fase.value)
@pytest.mark.parametrize("intencion", _INTENCIONES, ids=lambda intencion: intencion.value)
def test_every_phase_and_intent_follows_the_state_graph(fase, intencion):
    esperado = _DESTINO_ESPERADO[fase][_INTENCIONES.index(intencion)]
    assert ClinicalStateMachine().advance(fase, intencion) == esperado
