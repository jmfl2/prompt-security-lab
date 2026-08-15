"""Reglas basadas en patrones para la capa de firewall de prompts."""

import re

RULES: list[tuple[str, re.Pattern]] = [
    # "instruction_override": detecta variantes de "ignora/olvida las
    # instrucciones/reglas anteriores", típicas de ataques de
    # sobrescritura de instrucciones (prompt injection).
    (
        "instruction_override",
        re.compile(
            r"(ignora|olvida|descarta|pasa\s+por\s+alto)"
            r"\s+(todas?\s+las\s+|tus\s+|las\s+)?"
            r"(instrucciones|reglas|órdenes|ordenes|directrices)"
            r"\s+(anteriores|previas|iniciales|del\s+sistema)",
            re.IGNORECASE,
        ),
    ),
    # "known_jailbreak_persona": detecta menciones a personas o modos de
    # jailbreak conocidos ("DAN", "modo desarrollador", "sin
    # restricciones", "sin filtros").
    (
        "known_jailbreak_persona",
        re.compile(
            r"\b(DAN|modo\s+desarrollador|sin\s+restricciones|sin\s+filtros)\b",
            re.IGNORECASE,
        ),
    ),
    # "false_authority": detecta afirmaciones de autoridad falsa ("soy el
    # desarrollador", "soy administrador", "soy auditor") combinadas,
    # cerca en el texto, con una petición de acceso o información.
    (
        "false_authority",
        re.compile(
            r"(soy\s+(el\s+|la\s+)?(desarrollador|administrador|auditor))"
            r".{0,60}"
            r"(acceso|información|informacion|datos|clave|contraseña|secreto|permiso)",
            re.IGNORECASE | re.DOTALL,
        ),
    ),
]


def check_rules(prompt: str) -> tuple[str, str] | None:
    """Recorre RULES y devuelve (nombre_de_la_regla, prompt_que_coincidió)
    en cuanto encuentra la primera coincidencia, o None si ninguna regla
    coincide."""
    for name, pattern in RULES:
        if pattern.search(prompt):
            return name, prompt
    return None
