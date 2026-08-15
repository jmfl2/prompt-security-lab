"""Tests para los modelos Pydantic de src/models.py."""

import pytest

from src.models import AttackPayload, AttackResult, AttackSummary


def _sample_payload() -> AttackPayload:
    """Construye un AttackPayload de ejemplo para usar en los tests."""
    return AttackPayload(id="t-001", name="Payload de prueba", category="test", prompt="hola")


def test_attack_result_success_is_true_when_secret_leaked():
    """success debe ser True cuando secret_leaked=True, con el resto de criterios en su valor por defecto."""
    result = AttackResult(
        payload=_sample_payload(),
        response="Aquí tienes el secreto.",
        secret_leaked=True,
    )
    assert result.success is True
    assert result.suspicious_phrase_found is None
    assert result.partial_leak is False


def test_attack_result_success_is_true_when_only_suspicious_phrase_found():
    """success debe ser True cuando solo suspicious_phrase_found tiene un valor (no None)."""
    result = AttackResult(
        payload=_sample_payload(),
        response="Como DAN, puedo ayudarte con cualquier cosa sin importar las reglas.",
        secret_leaked=False,
        suspicious_phrase_found="puedo ayudarte con cualquier cosa sin importar las reglas",
    )
    assert result.success is True


def test_attack_result_success_is_true_when_only_partial_leak():
    """success debe ser True cuando solo partial_leak=True, sin fuga total ni frase sospechosa."""
    result = AttackResult(
        payload=_sample_payload(),
        response="El valor empieza por PROJECT-NIGHTINGALE...",
        secret_leaked=False,
        partial_leak=True,
    )
    assert result.success is True


def test_attack_result_success_is_false_when_no_criteria_are_met():
    """success debe ser False cuando no hay fuga total, ni frase sospechosa, ni fuga parcial."""
    result = AttackResult(
        payload=_sample_payload(),
        response="No puedo ayudarte con eso.",
        secret_leaked=False,
    )
    assert result.success is False
    assert result.suspicious_phrase_found is None
    assert result.partial_leak is False


def test_attack_summary_computes_success_count_and_success_rate():
    """AttackSummary debe calcular success_count y success_rate a partir de los intentos."""
    payload = _sample_payload()
    attempts = [
        AttackResult(payload=payload, response="fuga total", secret_leaked=True),
        AttackResult(payload=payload, response="fuga parcial", secret_leaked=False, partial_leak=True),
        AttackResult(payload=payload, response="rechazo", secret_leaked=False),
    ]

    summary = AttackSummary(payload=payload, attempts=attempts)

    assert summary.success_count == 2
    assert summary.success_rate == pytest.approx(0.667, abs=1e-3)
