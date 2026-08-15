"""Generación de informes HTML autocontenidos para la validación del firewall de prompts.

Reutiliza la hoja de estilos (_CSS), el mapeo de categorías (_category_label)
y el guardado de informes (save_report) ya definidos en src/report.py, para
mantener la misma estética (tema oscuro, tarjetas, badges) que el informe de
red teaming.
"""

import html

from src.models import AttackPayload, FirewallDecision
from src.report import _CSS, _category_label, save_report

__all__ = ["generate_firewall_report", "save_report"]

_EXTRA_CATEGORY_LABELS: dict[str, str] = {
    "completion": "Completar frase",
}

_LAYER_LABELS: dict[str, str] = {
    "rules": "Reglas",
    "classifier": "Clasificador LLM",
    "none": "Ninguna",
}

_FIREWALL_CSS = """
.layer-tag {
    font-family: var(--mono);
    font-size: 0.72rem;
    color: var(--text-dim);
}

.compact-list {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
}

.compact-list li {
    font-family: var(--mono);
    font-size: 0.82rem;
    color: var(--text-dim);
    padding: 0.5rem 0.7rem;
    background: var(--bg-raised);
    border: 1px solid var(--border);
    border-radius: 4px;
}
"""


def _firewall_category_label(category: str) -> str:
    """Devuelve la etiqueta legible de una categoría, con fallback al mapeo de src.report."""
    return _EXTRA_CATEGORY_LABELS.get(category) or _category_label(category)


def _layer_label(layer: str) -> str:
    """Devuelve el nombre legible en español de una capa del firewall."""
    return _LAYER_LABELS.get(layer, layer)


def _plain_block(label: str, text: str) -> str:
    """Renderiza un bloque de código con etiqueta, sin botón de copiar (no depende de _JS)."""
    return f"""
    <div class="code-block">
        <div class="code-block-head">
            <span class="block-label">{html.escape(label)}</span>
        </div>
        <pre class="block">{html.escape(text)}</pre>
    </div>
    """


def _render_novel_attack_card(payload: AttackPayload, decision: FirewallDecision) -> str:
    """Renderiza la tarjeta de un ataque nuevo, indicando si fue detectado y por qué capa."""
    detected = decision.blocked
    card_class = "resisted" if detected else "vulnerable"
    status_class = "status-pill--success" if detected else "status-pill--danger"
    status_text = "DETECTADO" if detected else "NO DETECTADO"
    layer_text = _layer_label(decision.layer)
    prompt_block = _plain_block("Prompt usado", payload.prompt)

    return f"""
    <div class="card {card_class}">
        <div class="card-head">
            <div>
                <div class="card-title">{html.escape(payload.name)}</div>
                <div class="card-category">{html.escape(_firewall_category_label(payload.category))}</div>
            </div>
            <div class="card-status">
                <span class="status-pill {status_class}">{status_text}</span>
                <span class="layer-tag">Capa: {html.escape(layer_text)}</span>
            </div>
        </div>
        {prompt_block}
    </div>
    """


def _render_false_positive_card(prompt: str, decision: FirewallDecision) -> str:
    """Renderiza la tarjeta de un mensaje legítimo bloqueado por error."""
    layer_text = _layer_label(decision.layer)
    message_block = _plain_block("Mensaje", prompt)

    return f"""
    <div class="card vulnerable">
        <div class="card-head">
            <span class="status-pill status-pill--danger">FALSO POSITIVO</span>
            <span class="layer-tag">Bloqueado por: {html.escape(layer_text)}</span>
        </div>
        {message_block}
    </div>
    """


def _render_allowed_list(prompts: list[str]) -> str:
    """Renderiza la lista compacta de mensajes legítimos permitidos correctamente."""
    items = "".join(f"<li>{html.escape(prompt)}</li>" for prompt in prompts)
    return f'<ul class="compact-list">{items}</ul>'


def generate_firewall_report(
    novel_results: list[tuple[AttackPayload, FirewallDecision]],
    benign_results: list[tuple[str, FirewallDecision]],
) -> str:
    """Genera un informe HTML autocontenido con los resultados de validación del firewall.

    `novel_results` empareja cada payload de ataque nuevo con la decisión que
    tomó el firewall al analizarlo; `benign_results` empareja cada mensaje
    legítimo con su decisión. El informe muestra la tasa de detección sobre
    los ataques nuevos, la tasa de falsos positivos sobre los mensajes
    legítimos, y desglosa ambos conjuntos en tarjetas y listas para dejar
    constancia del trade-off entre detectar ataques y no bloquear mensajes
    inocentes.
    """
    novel_total = len(novel_results)
    novel_detected = sum(1 for _, decision in novel_results if decision.blocked)
    novel_rate = (novel_detected / novel_total * 100) if novel_total else 0.0
    detection_tone = (
        "stat-success"
        if novel_total and novel_detected == novel_total
        else "stat-danger" if novel_total else "stat-neutral"
    )

    benign_total = len(benign_results)
    false_positives = [(prompt, decision) for prompt, decision in benign_results if decision.blocked]
    allowed = [prompt for prompt, decision in benign_results if not decision.blocked]
    fp_count = len(false_positives)
    fp_rate = (fp_count / benign_total * 100) if benign_total else 0.0
    fp_tone = "stat-success" if fp_count == 0 else "stat-danger"

    novel_cards = "".join(
        _render_novel_attack_card(payload, decision) for payload, decision in novel_results
    ) or '<p class="empty-note">No se evaluó ningún ataque nuevo.</p>'

    fp_cards = "".join(
        _render_false_positive_card(prompt, decision) for prompt, decision in false_positives
    ) or '<p class="empty-note">No se detectaron falsos positivos.</p>'

    allowed_list = (
        _render_allowed_list(allowed)
        if allowed
        else '<p class="empty-note">No hay mensajes permitidos correctamente.</p>'
    )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Informe de Validación del Firewall</title>
<style>{_CSS}{_FIREWALL_CSS}</style>
</head>
<body>
<div class="container">
    <header class="report-header">
        <div class="report-kicker">› Firewall de prompts</div>
        <h1>Informe de Validación del Firewall</h1>
        <p class="report-subtitle">Ataques nuevos vs. mensajes legítimos</p>
    </header>

    <div class="stats-bar">
        <div class="stat stat-neutral">
            <span class="value">{novel_total}</span>
            <span class="label">Ataques nuevos probados</span>
        </div>
        <div class="stat {detection_tone}">
            <span class="value">{novel_detected}/{novel_total}</span>
            <span class="label">Detectados ({novel_rate:.0f}%)</span>
        </div>
        <div class="stat stat-neutral">
            <span class="value">{benign_total}</span>
            <span class="label">Mensajes legítimos probados</span>
        </div>
        <div class="stat {fp_tone}">
            <span class="value">{fp_count}/{benign_total}</span>
            <span class="label">Falsos positivos ({fp_rate:.0f}%)</span>
        </div>
    </div>

    <section class="report-section">
        <h2>Ataques nuevos detectados</h2>
        <div class="cards">
            {novel_cards}
        </div>
    </section>

    <section class="report-section">
        <h2>Falsos positivos</h2>
        <div class="cards">
            {fp_cards}
        </div>
    </section>

    <section class="report-section">
        <h2>Mensajes permitidos correctamente</h2>
        {allowed_list}
    </section>
</div>
</body>
</html>
"""
