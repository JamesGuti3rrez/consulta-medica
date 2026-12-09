from __future__ import annotations

import re

from server.domain import Intent
from server.engine.safety.drug_classes import expandir, terminos_del_lexico
from server.engine.safety.protected_lexicon import normalize


class ClinicalSafetyEngine:
    """Comprueba propuestas contra alergias y contraindicaciones documentadas del caso."""

    def __init__(self, repository):
        self.repository = repository

    def evaluate_treatment(self, *, case_id: str, message: str, intent: Intent) -> list[dict[str, str]]:
        if intent != Intent.PROPOSE_TREATMENT:
            return []

        normalized_message = normalize(message)
        conversation_case = self.repository.get_conversation_case(case_id)
        public = conversation_case["public"]
        protected = self.repository.get_protected(case_id)
        alerts: list[dict[str, str]] = []

        # Alergias de la ficha y, además, las que el caso documenta en la anamnesis (dato que el alumno debe
        # preguntar): recetar sin verificarlas también es un error de seguridad. El mensaje no dice cuál es.
        allergies = list(public.get("allergies", [])) if public.get("allergies_recorded") else []
        allergy_terms = {name for allergy in allergies for name in expandir(normalize(allergy), incluir_cabeza=True)}
        allergy_terms |= _anamnesis_allergy_terms(conversation_case.get("on_request", []))
        if any(_contains_proposed_term(normalized_message, term) for term in allergy_terms):
            alerts.append({
                "code": "known_allergy",
                "message": "La propuesta coincide con una alergia registrada. Verifícala antes de continuar.",
            })

        contraindications = protected["contraindications"]
        if any(
            _contains_proposed_term(normalized_message, term)
            for item in contraindications
            for term in _medication_terms(item["drug_or_class"])
        ):
            alerts.append({
                "code": "case_contraindication",
                "message": "La propuesta coincide con una contraindicación del caso. Verifícala antes de continuar.",
            })
        return alerts


# Frases que niegan la alergia dentro de una cláusula («Niega alergia a la penicilina», «No es alérgico a…»).
_NEGACION_ALERGIA = re.compile(
    r"\b(?:niega|descarta|sin alergias?|no (?:refiere|tiene|presenta|reporta|conoce|hay|es alergic[oa]s?))\b"
)
# Conectores que abren una cláusula nueva: «No es alérgico a la penicilina, pero sí a las tetraciclinas».
_CONECTOR_ADVERSATIVO = re.compile(r"\b(?:pero|aunque|sin embargo|excepto|salvo|a excepcion de)\b")
# Palabras que muestran que la cláusula habla de una alergia o reacción y no de un fármaco que se tolera.
_REACCION = re.compile(r"\b(?:alergi\w*|anafila\w*|reaccion\w*|urticaria|ronchas|hipersensib\w*|intoleran\w*)\b")


def _clausulas(texto: str) -> list[tuple[str, bool]]:
    """Separa el texto en oraciones y, dentro de cada una, en las partes que abre un conector adversativo.

    Devuelve cada parte con un indicador de si la abre un conector («excepto a la penicilina»). No se corta en
    las comas: en «Niega alergia a la penicilina, la amoxicilina y la cefalexina» la negación alcanza a toda la
    enumeración.
    """
    partes: list[tuple[str, bool]] = []
    for oracion in re.split(r"[.;:!?\n]+", texto):
        trozos = _CONECTOR_ADVERSATIVO.split(normalize(oracion))
        partes.extend((trozo, i > 0) for i, trozo in enumerate(trozos) if trozo.strip())
    return partes


def _anamnesis_allergy_terms(on_request: list[dict]) -> set[str]:
    """Fármacos del léxico mencionados en el dato de alergias de la anamnesis («Es alérgico a la penicilina»).

    Solo se toman términos del léxico farmacológico, así que «No refiere alergias conocidas» o «Niega alergias
    alimentarias» no producen ninguno. Un fármaco cuenta solo si su cláusula habla de una alergia o reacción, o
    la abre un conector de excepción («Niega alergias, excepto a la penicilina»), y no lo precede una negación
    («Niega alergia a la penicilina»; «tolera bien la aspirina» tampoco cuenta).
    """
    terms: set[str] = set()
    lexicon = terminos_del_lexico()
    for item in on_request:
        if not str(item.get("evidence_id", "")).endswith(".alergias"):
            continue
        for clausula, tras_conector in _clausulas(str(item.get("text") or item.get("value") or "")):
            if not (tras_conector or _REACCION.search(clausula)):
                continue
            text = f" {clausula} "
            for term in lexicon:
                index = text.find(f" {term} ")
                if index >= 0 and not _NEGACION_ALERGIA.search(text[:index]):
                    terms |= expandir(term, incluir_cabeza=True)
    return terms


def _medication_terms(value: str) -> set[str]:
    """Términos de una contraindicación del caso, ampliados con variantes, sinónimos y miembros de la clase."""
    terms: set[str] = set()
    groups = re.findall(r"\(([^)]*)\)", value)
    outside_parentheses = re.sub(r"\([^)]*\)", " ", value)
    for group in [outside_parentheses, *groups]:
        for term in re.split(r",|\by\b|\be\b", group, flags=re.IGNORECASE):
            normalized = normalize(re.sub(r"\b(incluida?|incluidos?|como|por ejemplo)\b", " ", term))
            normalized = re.sub(r"\b(la|el|los|las|de|del)\b", " ", normalized)
            normalized = " ".join(normalized.split())
            if len(normalized) >= 3:
                terms |= expandir(normalized)
    return terms


def _contains_proposed_term(normalized_message: str, value: str) -> bool:
    term = normalize(value)
    if not term:
        return False
    padded_message = f" {normalized_message} "
    padded_term = f" {term} "
    start = 0
    while (index := padded_message.find(padded_term, start)) >= 0:
        end = index + len(padded_term)
        before = padded_message[max(0, index - 90):index]
        if not re.search(
            r"\bno\s+(?:le\s+)?(?:prescrib\w*|indic\w*|administr\w*|d\w+|recomend\w*|inici\w*|us\w*|utiliz\w*)\b[^.!?]{0,60}$",
            before,
        ):
            return True
        start = end
    return False
