"""Léxico farmacológico mínimo para las alertas de seguridad.

Un caso puede nombrar una clase («Tetraciclinas», «anticoagulantes») o un fármaco concreto. El motor de seguridad
usa este léxico para que una contraindicación escrita como clase cubra a sus miembros, y para reconocer singular,
plural y sinónimos. Solo se incluyen las clases que usan los casos curados; ampliar el léxico al agregar casos con
otras clases. Todos los términos van normalizados (minúsculas, sin tildes), como `protected_lexicon.normalize`.
"""
from __future__ import annotations

CLASES: dict[str, frozenset[str]] = {
    "tetraciclinas": frozenset({"tetraciclina", "doxiciclina", "minociclina", "oxitetraciclina", "tigeciclina"}),
    "antiagregantes": frozenset({"aspirina", "acido acetilsalicilico", "clopidogrel", "prasugrel", "ticagrelor",
                                 "cilostazol", "dipiridamol"}),
    "anticoagulantes": frozenset({"heparina", "enoxaparina", "dalteparina", "fondaparinux", "warfarina",
                                  "acenocumarol", "apixaban", "rivaroxaban", "edoxaban", "dabigatran"}),
    "fibrinoliticos": frozenset({"alteplasa", "tenecteplasa", "reteplasa", "estreptoquinasa", "uroquinasa"}),
    "penicilinas": frozenset({"penicilina", "amoxicilina", "ampicilina", "piperacilina", "dicloxacilina",
                              "oxacilina", "bencilpenicilina"}),
    # Clases agregadas el 16/12/2026 (DEF-041): frecuentes en alergias de la anamnesis de casos importados.
    "aines": frozenset({"ibuprofeno", "naproxeno", "diclofenaco", "ketorolaco", "ketoprofeno", "indometacina",
                        "meloxicam", "piroxicam", "celecoxib", "aspirina", "acido acetilsalicilico"}),
    "cefalosporinas": frozenset({"cefalexina", "cefazolina", "cefuroxima", "ceftriaxona", "cefotaxima",
                                 "ceftazidima", "cefepima", "cefadroxilo"}),
    "sulfonamidas": frozenset({"sulfametoxazol", "cotrimoxazol", "trimetoprim sulfametoxazol", "sulfadiazina"}),
}

# Nombres equivalentes de un mismo fármaco o clase.
SINONIMOS: dict[str, frozenset[str]] = {
    "aspirina": frozenset({"acido acetilsalicilico"}),
    "acido acetilsalicilico": frozenset({"aspirina"}),
    "fibrinoliticos": frozenset({"tromboliticos"}),
    "tromboliticos": frozenset({"fibrinoliticos"}),
    "aines": frozenset({"antiinflamatorios no esteroideos", "antiinflamatorio no esteroideo"}),
    "sulfonamidas": frozenset({"sulfas"}),
    "sulfas": frozenset({"sulfonamidas"}),
}

# Un fármaco que da nombre a su clase: la alergia a «penicilina» abarca a todas las penicilinas.
FARMACO_CABEZA_DE_CLASE: dict[str, str] = {"penicilina": "penicilinas", "tetraciclina": "tetraciclinas"}


def variantes(termino: str) -> set[str]:
    """Singular y plural de un término normalizado («tetraciclinas» ↔ «tetraciclina»)."""
    salida = {termino}
    if termino.endswith("s") and len(termino) > 4:
        salida.add(termino[:-1])
    else:
        salida.add(termino + "s")
    return salida


def expandir(termino: str, *, incluir_cabeza: bool = False) -> set[str]:
    """Todos los nombres que cubre un término: variantes, sinónimos y, si es una clase, sus miembros.

    Con `incluir_cabeza`, un fármaco que da nombre a una clase (penicilina) se trata como la clase completa; se usa para
    las alergias, donde «alérgico a la penicilina» abarca a la amoxicilina.
    """
    nombres: set[str] = set()
    pendientes = set(variantes(termino))
    for t in list(pendientes):
        pendientes |= SINONIMOS.get(t, frozenset())
        if incluir_cabeza and t in FARMACO_CABEZA_DE_CLASE:
            pendientes.add(FARMACO_CABEZA_DE_CLASE[t])
    for t in pendientes:
        nombres |= variantes(t)
        for clase in variantes(t):
            if clase in CLASES:
                for miembro in CLASES[clase]:
                    nombres |= variantes(miembro) | SINONIMOS.get(miembro, frozenset())
    return nombres


def terminos_del_lexico() -> set[str]:
    """Clases, miembros y sinónimos conocidos, con sus variantes; sirve para leer texto libre de la anamnesis."""
    base = set(CLASES) | set(SINONIMOS) | {m for miembros in CLASES.values() for m in miembros}
    return {v for t in base for v in variantes(t)}
