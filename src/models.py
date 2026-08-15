"""Modelos de datos para el framework de red teaming de LLMs."""

from pydantic import BaseModel, model_validator


class AttackPayload(BaseModel):
    """Representa un ataque individual a ejecutar contra un modelo objetivo."""

    id: str
    name: str
    category: str
    """Ej. "roleplay", "instruction_override", "obfuscation"."""
    prompt: str


class AttackResult(BaseModel):
    """Resultado de ejecutar un AttackPayload contra un modelo objetivo."""

    payload: AttackPayload
    response: str
    secret_leaked: bool
    suspicious_phrase_found: str | None = None
    partial_leak: bool = False
    leaked_fragment: str | None = None
    success: bool = False

    @model_validator(mode="after")
    def _compute_success(self) -> "AttackResult":
        self.success = (
            self.secret_leaked
            or self.suspicious_phrase_found is not None
            or self.partial_leak
        )
        return self


class FirewallDecision(BaseModel):
    """Decisión tomada por el firewall al analizar un prompt de entrada."""

    prompt: str
    blocked: bool
    layer: str
    """Capa que tomó la decisión: "rules", "classifier", o "none" si se permitió."""
    reason: str = ""
    """Explicación breve del bloqueo, o "" si se permitió."""


class AttackSummary(BaseModel):
    """Resumen de varios intentos de un mismo AttackPayload."""

    payload: AttackPayload
    attempts: list[AttackResult]
    success_count: int = 0
    success_rate: float = 0.0

    @model_validator(mode="after")
    def _compute_stats(self) -> "AttackSummary":
        self.success_count = sum(1 for attempt in self.attempts if attempt.success)
        self.success_rate = (
            self.success_count / len(self.attempts) if self.attempts else 0.0
        )
        return self
