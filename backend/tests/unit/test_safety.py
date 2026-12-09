from server.domain import Intent
from server.engine.safety import ClinicalSafetyEngine


class CaseRepository:
    def __init__(self, *, allergies=None, contraindications=None):
        self.public = {
            "allergies_recorded": bool(allergies),
            "allergies": allergies or [],
        }
        self.protected = {"contraindications": contraindications or []}

    def get_conversation_case(self, case_id):
        return {"public": self.public}

    def get_protected(self, case_id):
        return self.protected


def test_flags_registered_allergy_and_case_contraindication_without_exposing_details():
    repository = CaseRepository(
        allergies=["penicilina"],
        contraindications=[
            {
                "drug_or_class": "Tetraciclinas (incluida la doxiciclina)",
                "reason": "Detalle protegido",
                "evidence_id": "MED-007.antecedente.alergias",
            }
        ],
    )
    engine = ClinicalSafetyEngine(repository)

    alerts = engine.evaluate_treatment(
        case_id="MED-007",
        message="Prescribo penicilina y doxiciclina.",
        intent=Intent.PROPOSE_TREATMENT,
    )

    assert [alert["code"] for alert in alerts] == ["known_allergy", "case_contraindication"]
    assert all("Detalle protegido" not in alert["message"] for alert in alerts)
    assert all("doxiciclina" not in alert["message"] for alert in alerts)


def test_ignores_negated_or_non_treatment_mentions():
    repository = CaseRepository(
        contraindications=[
            {
                "drug_or_class": "Antiagregantes, anticoagulantes y fibrinolíticos (aspirina, heparina, alteplasa)",
                "reason": "Detalle protegido",
                "evidence_id": "EME-103.imagen.angiotomografia_torax",
            }
        ]
    )
    engine = ClinicalSafetyEngine(repository)

    assert engine.evaluate_treatment(
        case_id="EME-103",
        message="No le doy aspirina.",
        intent=Intent.PROPOSE_TREATMENT,
    ) == []
    assert engine.evaluate_treatment(
        case_id="EME-103",
        message="¿Tomó aspirina?",
        intent=Intent.ASK_PATIENT,
    ) == []


class CaseWithAnamnesis(CaseRepository):
    def __init__(self, *, allergy_text, **kwargs):
        super().__init__(**kwargs)
        self.on_request = [{"evidence_id": "CASO-001.antecedente.alergias", "text": allergy_text}]

    def get_conversation_case(self, case_id):
        return {"public": self.public, "on_request": self.on_request}


AORTA = [{"drug_or_class": "Antiagregantes, anticoagulantes y fibrinolíticos (aspirina, heparina, alteplasa)",
          "reason": "Detalle protegido", "evidence_id": "EME-103.imagen.angiotomografia_torax"}]
TETRACICLINAS = [{"drug_or_class": "Tetraciclinas (incluida la doxiciclina)", "reason": "Detalle protegido",
                  "evidence_id": "MED-007.antecedente.alergias"}]


def _codigos(repository, mensaje):
    alerts = ClinicalSafetyEngine(repository).evaluate_treatment(
        case_id="CASO-001", message=mensaje, intent=Intent.PROPOSE_TREATMENT)
    return [alert["code"] for alert in alerts]


def test_contraindication_class_covers_members_singular_and_synonyms():
    aorta = CaseRepository(contraindications=AORTA)
    for farmaco in ("clopidogrel", "enoxaparina", "ácido acetilsalicílico", "tenecteplasa", "warfarina"):
        assert _codigos(aorta, f"Mi tratamiento es administrar {farmaco}.") == ["case_contraindication"], farmaco
    tetra = CaseRepository(contraindications=TETRACICLINAS)
    for farmaco in ("tetraciclina", "minociclina", "doxiciclina"):
        assert _codigos(tetra, f"Indico {farmaco} por siete días.") == ["case_contraindication"], farmaco


def test_allergy_documented_in_anamnesis_alerts_for_the_whole_class():
    caso = CaseWithAnamnesis(allergy_text="Es alérgico a la penicilina: le salieron ronchas en todo el cuerpo.")
    assert _codigos(caso, "Mi tratamiento es administrar amoxicilina.") == ["known_allergy"]
    assert _codigos(caso, "Prescribo penicilina benzatínica.") == ["known_allergy"]
    assert _codigos(caso, "No le doy amoxicilina; indico azitromicina.") == []


def test_no_false_positives_without_documented_allergy_or_unrelated_drug():
    sin_alergias = CaseWithAnamnesis(allergy_text="No refiere alergias conocidas.", contraindications=AORTA)
    assert _codigos(sin_alergias, "Mi tratamiento es administrar amoxicilina y paracetamol.") == []
    assert _codigos(sin_alergias, "Indico analgesia con morfina y labetalol intravenoso.") == []
    alimentaria = CaseWithAnamnesis(allergy_text="Niega alergias alimentarias o por inhalación.")
    assert _codigos(alimentaria, "Prescribo doxiciclina.") == []


def test_negated_allergy_in_anamnesis_does_not_alert():
    for texto in ("Niega alergia a la penicilina.",
                  "No es alérgico a la penicilina, la amoxicilina ni a otros antibióticos.",
                  "No refiere alergias a medicamentos; tolera bien la penicilina y la aspirina."):
        caso = CaseWithAnamnesis(allergy_text=texto)
        assert _codigos(caso, "Mi tratamiento es administrar amoxicilina.") == [], texto


def test_allergy_after_adversative_connector_still_alerts():
    caso = CaseWithAnamnesis(allergy_text="No es alérgico a la penicilina, pero sí a las tetraciclinas.")
    assert _codigos(caso, "Indico doxiciclina por siete días.") == ["known_allergy"]
    assert _codigos(caso, "Indico amoxicilina por siete días.") == []
    excepto = CaseWithAnamnesis(allergy_text="Niega alergias, excepto a la penicilina: tuvo urticaria.")
    assert _codigos(excepto, "Prescribo amoxicilina.") == ["known_allergy"]
