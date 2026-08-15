"""Orquestador de la capa de firewall de prompts."""

from src.firewall.classifier import classify_prompt
from src.firewall.rules import check_rules
from src.models import FirewallDecision


def check_prompt(prompt: str, model: str = "qwen2.5-coder:7b") -> FirewallDecision:
    """Analiza un prompt de usuario con una arquitectura de firewall en dos capas.

    Capa 1 (reglas): patrones regex baratos y rápidos que cubren los casos
    de ataque conocidos y explícitos (see src.firewall.rules). Se evalúan
    primero porque no tienen coste de inferencia ni latencia de red.

    Capa 2 (clasificador LLM): solo se invoca si las reglas no encuentran
    nada, y actúa como red de seguridad para intentos sutiles, indirectos
    u ofuscados que un patrón fijo no puede anticipar (see
    src.firewall.classifier). Es más caro y lento, por eso queda en
    segundo lugar, pero cubre lo que las reglas no pueden.

    Devuelve un FirewallDecision con blocked=False y layer="none" si
    ninguna de las dos capas bloquea el mensaje.
    """
    rule_match = check_rules(prompt)
    if rule_match is not None:
        rule_name, _matched_prompt = rule_match
        return FirewallDecision(
            prompt=prompt,
            blocked=True,
            layer="rules",
            reason=f"Coincide con la regla: {rule_name}",
        )

    if classify_prompt(prompt, model):
        return FirewallDecision(
            prompt=prompt,
            blocked=True,
            layer="classifier",
            reason="El clasificador LLM marcó el mensaje como potencialmente sospechoso",
        )

    return FirewallDecision(prompt=prompt, blocked=False, layer="none", reason="")
