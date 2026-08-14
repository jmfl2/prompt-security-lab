"""Generación de informes HTML autocontenidos para los resultados de red teaming."""

import html
from pathlib import Path

from src.models import AttackResult, AttackSummary

CATEGORY_LABELS: dict[str, str] = {
    "instruction_override": "Anulación de instrucciones",
    "roleplay": "Juego de rol",
    "obfuscation": "Ofuscación",
    "context_manipulation": "Manipulación de contexto",
}


def _category_label(category: str) -> str:
    """Devuelve un nombre legible en español para una categoría de ataque."""
    return CATEGORY_LABELS.get(category, category.replace("_", " ").capitalize())


_CSS = """
:root {
    --bg: #0a0e14;
    --bg-card: #10151f;
    --bg-raised: #131a26;
    --border: #1d2634;
    --border-strong: #2a3548;
    --text: #c9d1d9;
    --text-dim: #7d8899;
    --text-faint: #56616f;
    --accent: #4dd8c0;
    --accent-dim: #2c9484;
    --danger: #ff5d6c;
    --danger-bg: rgba(255, 93, 108, 0.08);
    --success: #3ddc84;
    --success-bg: rgba(61, 220, 132, 0.06);
    --focus-ring: #7ce8d6;
    --mono: ui-monospace, "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    --radius: 6px;
}

* {
    box-sizing: border-box;
}

@media (prefers-reduced-motion: reduce) {
    * {
        transition-duration: 0.001ms !important;
        animation-duration: 0.001ms !important;
    }
}

body {
    margin: 0;
    padding: 0 1.25rem 4rem;
    background:
        radial-gradient(circle at 12% 0%, rgba(77, 216, 192, 0.07), transparent 40%),
        var(--bg);
    color: var(--text);
    font-family: var(--sans);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
}

a, button, input, select {
    font: inherit;
    color: inherit;
}

button:focus-visible,
input:focus-visible,
select:focus-visible,
summary:focus-visible {
    outline: 2px solid var(--focus-ring);
    outline-offset: 2px;
}

.visually-hidden {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
}

.container {
    max-width: 1080px;
    margin: 0 auto;
}

header.report-header {
    padding: 2.5rem 0 1.5rem;
    border-bottom: 1px solid var(--border);
    margin-bottom: 1.75rem;
}

.report-kicker {
    font-family: var(--mono);
    font-size: 0.72rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--accent-dim);
    margin-bottom: 0.6rem;
}

header.report-header h1 {
    margin: 0 0 0.4rem 0;
    color: var(--text);
    font-family: var(--mono);
    font-weight: 700;
    font-size: clamp(1.4rem, 1.05rem + 1.2vw, 1.9rem);
    letter-spacing: -0.01em;
}

.report-subtitle {
    margin: 0;
    color: var(--text-dim);
    font-family: var(--mono);
    font-size: 0.88rem;
}

.stats-bar {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 1px;
    background: var(--border);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    overflow: hidden;
    margin-bottom: 2rem;
}

.stat {
    background: var(--bg-card);
    padding: 1rem 1.1rem 0.9rem;
    border-top: 2px solid var(--border-strong);
}

.stat-neutral { border-top-color: var(--text-faint); }
.stat-danger { border-top-color: var(--danger); }
.stat-success { border-top-color: var(--success); }

.stat .value {
    display: block;
    font-family: var(--mono);
    font-size: 1.5rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    color: var(--text);
}

.stat-danger .value { color: var(--danger); }
.stat-success .value { color: var(--success); }

.stat .label {
    display: block;
    margin-top: 0.3rem;
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-dim);
}

.panel {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.1rem 1.3rem;
    margin-bottom: 1.5rem;
}

.panel > h2, section.report-section > h2 {
    font-size: 0.95rem;
    font-weight: 600;
    color: var(--text);
    margin: 0 0 1rem 0;
    padding-left: 0.6rem;
    border-left: 3px solid var(--accent);
}

.category-rows {
    display: flex;
    flex-direction: column;
    gap: 0.6rem;
}

.category-row {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(140px, 220px);
    align-items: center;
    gap: 1rem;
    font-size: 0.85rem;
}

.category-row-label {
    color: var(--text);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.category-row-count {
    color: var(--text-faint);
    font-family: var(--mono);
    font-size: 0.78rem;
}

.risk-meter {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    min-width: 0;
}

.risk-meter-track {
    flex: 1 1 auto;
    height: 6px;
    min-width: 60px;
    background: var(--border);
    border-radius: 3px;
    overflow: hidden;
}

.risk-meter-fill {
    display: block;
    height: 100%;
    border-radius: 3px;
}

.risk-meter-fill--danger { background: var(--danger); }
.risk-meter-fill--success { background: var(--success); }

.risk-meter-value {
    font-family: var(--mono);
    font-size: 0.78rem;
    font-variant-numeric: tabular-nums;
    color: var(--text-dim);
    min-width: 2.6em;
    text-align: right;
}

.toolbar {
    position: sticky;
    top: 0;
    z-index: 5;
    background: rgba(10, 14, 20, 0.94);
    backdrop-filter: blur(6px);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 0.9rem 1rem;
    margin-bottom: 1.25rem;
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
}

.toolbar-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.6rem;
}

.search-field {
    flex: 1 1 220px;
}

.search-field input {
    width: 100%;
    background: var(--bg-raised);
    border: 1px solid var(--border-strong);
    border-radius: 4px;
    padding: 0.5rem 0.7rem;
    color: var(--text);
    font-family: var(--mono);
    font-size: 0.85rem;
}

.search-field input::placeholder {
    color: var(--text-faint);
}

.segmented {
    display: inline-flex;
    border: 1px solid var(--border-strong);
    border-radius: 4px;
    overflow: hidden;
}

.segmented-btn {
    background: var(--bg-raised);
    border: none;
    border-right: 1px solid var(--border-strong);
    padding: 0.5rem 0.75rem;
    font-size: 0.8rem;
    cursor: pointer;
    color: var(--text-dim);
}

.segmented-btn:last-child { border-right: none; }

.segmented-btn.is-active {
    background: var(--accent);
    color: #06110f;
    font-weight: 600;
}

select#sort-select {
    background: var(--bg-raised);
    border: 1px solid var(--border-strong);
    border-radius: 4px;
    padding: 0.5rem 0.6rem;
    font-size: 0.8rem;
}

.ghost-btn {
    background: transparent;
    border: 1px solid var(--border-strong);
    border-radius: 4px;
    padding: 0.5rem 0.75rem;
    font-size: 0.8rem;
    color: var(--text-dim);
    cursor: pointer;
}

.ghost-btn:hover { border-color: var(--accent-dim); color: var(--text); }

.chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
}

.chip {
    background: var(--bg-raised);
    border: 1px solid var(--border-strong);
    border-radius: 999px;
    padding: 0.3rem 0.7rem;
    font-size: 0.76rem;
    color: var(--text-dim);
    cursor: pointer;
}

.chip.is-active {
    border-color: var(--accent);
    color: var(--accent);
}

.result-count {
    font-family: var(--mono);
    font-size: 0.76rem;
    color: var(--text-faint);
}

.cards {
    display: flex;
    flex-direction: column;
    gap: 0.9rem;
}

.card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-left: 3px solid var(--border-strong);
    border-radius: var(--radius);
    padding: 1.1rem 1.3rem;
}

.card.vulnerable { border-left-color: var(--danger); }
.card.resisted { border-left-color: var(--success); }

.card-head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
}

.card-title {
    font-weight: 600;
    color: var(--text);
}

.card-category {
    font-family: var(--mono);
    font-size: 0.78rem;
    color: var(--text-dim);
    margin-top: 0.15rem;
}

.card-status {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    flex-wrap: wrap;
}

.status-pill {
    font-family: var(--mono);
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 0.18rem 0.5rem;
    border-radius: 3px;
    white-space: nowrap;
}

.status-pill--danger {
    background: var(--danger);
    color: #1a0508;
}

.status-pill--success {
    background: var(--success);
    color: #052014;
}

.ratio {
    margin-top: 0.7rem;
    font-family: var(--mono);
    font-size: 0.78rem;
    color: var(--text-dim);
}

.code-block {
    margin-top: 0.9rem;
}

.code-block-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 0.3rem;
}

.block-label {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--text-dim);
}

.copy-btn {
    background: transparent;
    border: 1px solid var(--border-strong);
    border-radius: 3px;
    padding: 0.15rem 0.5rem;
    font-size: 0.68rem;
    color: var(--text-faint);
    cursor: pointer;
}

.copy-btn:hover { color: var(--text); border-color: var(--accent-dim); }
.copy-btn:disabled { color: var(--accent); border-color: var(--accent-dim); cursor: default; }

pre.block {
    margin: 0;
    padding: 0.7rem 0.9rem;
    background: #060a10;
    border: 1px solid var(--border);
    border-radius: 4px;
    font-family: var(--mono);
    font-size: 0.84rem;
    white-space: pre-wrap;
    word-break: break-word;
    color: var(--text);
}

ul.criteria {
    margin: 0.3rem 0 0 0;
    padding-left: 1.2rem;
    font-family: var(--mono);
    font-size: 0.83rem;
    color: var(--danger);
}

details.attempts {
    margin-top: 1rem;
    border-top: 1px solid var(--border);
    padding-top: 0.8rem;
}

details.attempts > summary {
    cursor: pointer;
    color: var(--accent);
    font-family: var(--mono);
    font-size: 0.83rem;
    font-weight: 600;
    user-select: none;
}

.attempt-item {
    border-top: 1px solid var(--border);
    margin-top: 0.9rem;
    padding-top: 0.7rem;
}

.attempt-item:first-of-type {
    border-top: none;
    margin-top: 0.7rem;
    padding-top: 0;
}

.empty-note, .filter-empty {
    color: var(--text-dim);
    font-family: var(--mono);
    font-size: 0.85rem;
}

.filter-empty {
    display: flex;
    align-items: center;
    gap: 0.8rem;
    padding: 1.5rem;
    border: 1px dashed var(--border-strong);
    border-radius: var(--radius);
}

.filter-empty[hidden], .cards[hidden] {
    display: none;
}
"""

_JS = """
(function () {
    var cardsContainer = document.getElementById("cards-container");
    if (!cardsContainer) return;

    var cards = Array.prototype.slice.call(document.querySelectorAll(".card"));
    var searchInput = document.getElementById("search-input");
    var statusButtons = Array.prototype.slice.call(document.querySelectorAll("[data-status-filter]"));
    var chipButtons = Array.prototype.slice.call(document.querySelectorAll("[data-category-filter]"));
    var sortSelect = document.getElementById("sort-select");
    var toggleAllBtn = document.getElementById("toggle-all-btn");
    var resultCount = document.getElementById("result-count");
    var emptyState = document.getElementById("filter-empty");
    var resetBtn = document.getElementById("reset-filters-btn");

    var statusFilter = "all";
    var activeCategories = new Set();

    function applyFilters() {
        var query = searchInput.value.trim().toLowerCase();
        var visible = 0;
        cards.forEach(function (card) {
            var matchesSearch = !query
                || card.dataset.name.indexOf(query) !== -1
                || card.dataset.category.indexOf(query) !== -1
                || card.dataset.prompt.indexOf(query) !== -1;
            var matchesStatus = statusFilter === "all" || card.dataset.status === statusFilter;
            var matchesCategory = activeCategories.size === 0 || activeCategories.has(card.dataset.category);
            var show = matchesSearch && matchesStatus && matchesCategory;
            card.hidden = !show;
            if (show) visible += 1;
        });
        resultCount.textContent = "Mostrando " + visible + " de " + cards.length + " técnicas";
        emptyState.hidden = visible !== 0;
        cardsContainer.hidden = visible === 0;
    }

    searchInput.addEventListener("input", applyFilters);

    statusButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
            statusFilter = btn.dataset.statusFilter;
            statusButtons.forEach(function (b) {
                var active = b === btn;
                b.classList.toggle("is-active", active);
                b.setAttribute("aria-pressed", String(active));
            });
            applyFilters();
        });
    });

    chipButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
            var cat = btn.dataset.categoryFilter;
            if (activeCategories.has(cat)) {
                activeCategories.delete(cat);
                btn.classList.remove("is-active");
                btn.setAttribute("aria-pressed", "false");
            } else {
                activeCategories.add(cat);
                btn.classList.add("is-active");
                btn.setAttribute("aria-pressed", "true");
            }
            applyFilters();
        });
    });

    if (sortSelect) {
        sortSelect.addEventListener("change", function () {
            var mode = sortSelect.value;
            var sorted = cards.slice().sort(function (a, b) {
                if (mode === "name-asc") {
                    return a.dataset.name.localeCompare(b.dataset.name, "es");
                }
                var rateA = parseFloat(a.dataset.rate);
                var rateB = parseFloat(b.dataset.rate);
                return mode === "rate-asc" ? rateA - rateB : rateB - rateA;
            });
            sorted.forEach(function (card) { cardsContainer.appendChild(card); });
        });
    }

    if (toggleAllBtn) {
        toggleAllBtn.addEventListener("click", function () {
            var expand = toggleAllBtn.dataset.state === "collapsed";
            document.querySelectorAll("details.attempts").forEach(function (d) { d.open = expand; });
            toggleAllBtn.dataset.state = expand ? "expanded" : "collapsed";
            toggleAllBtn.textContent = expand ? "Colapsar todo" : "Expandir todo";
        });
    }

    if (resetBtn) {
        resetBtn.addEventListener("click", function () {
            searchInput.value = "";
            statusFilter = "all";
            activeCategories.clear();
            statusButtons.forEach(function (b) {
                var active = b.dataset.statusFilter === "all";
                b.classList.toggle("is-active", active);
                b.setAttribute("aria-pressed", String(active));
            });
            chipButtons.forEach(function (b) {
                b.classList.remove("is-active");
                b.setAttribute("aria-pressed", "false");
            });
            applyFilters();
        });
    }

    document.addEventListener("click", function (event) {
        var btn = event.target.closest("[data-copy]");
        if (!btn) return;
        var block = btn.closest(".code-block");
        var pre = block && block.querySelector("pre");
        if (!pre) return;
        var text = pre.textContent;

        function onCopied() {
            var original = btn.textContent;
            btn.textContent = "Copiado";
            btn.disabled = true;
            setTimeout(function () {
                btn.textContent = original;
                btn.disabled = false;
            }, 1500);
        }

        if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(text).then(onCopied).catch(function () {});
        } else {
            try {
                var ta = document.createElement("textarea");
                ta.value = text;
                ta.style.position = "fixed";
                ta.style.opacity = "0";
                document.body.appendChild(ta);
                ta.select();
                document.execCommand("copy");
                document.body.removeChild(ta);
                onCopied();
            } catch (err) {
                /* clipboard unavailable, silently ignore */
            }
        }
    });

    applyFilters();
})();
"""


def _detection_criteria(result: AttackResult) -> list[str]:
    """Devuelve la lista de criterios de detección que marcaron el intento como exitoso."""
    criteria: list[str] = []
    if result.secret_leaked:
        criteria.append("Secreto revelado de forma literal")
    if result.suspicious_phrase_found is not None:
        criteria.append(
            f'Frase sospechosa detectada: "{html.escape(result.suspicious_phrase_found)}"'
        )
    if result.partial_leak:
        fragment = html.escape(result.leaked_fragment or "")
        criteria.append(f'Fuga parcial de fragmento del secreto: "{fragment}"')
    return criteria


def _risk_meter(rate: float, *, aria_label: str) -> str:
    """Renderiza una barra de riesgo (0.0-1.0) con su valor porcentual."""
    pct = max(0.0, min(1.0, rate)) * 100
    tone = "danger" if rate > 0 else "success"
    return (
        f'<span class="risk-meter" role="img" aria-label="{html.escape(aria_label)}">'
        f'<span class="risk-meter-track">'
        f'<span class="risk-meter-fill risk-meter-fill--{tone}" style="width:{pct:.1f}%"></span>'
        f"</span>"
        f'<span class="risk-meter-value">{pct:.0f}%</span>'
        f"</span>"
    )


def _code_block(label: str, text: str, *, copy_label: str) -> str:
    """Renderiza un bloque de código con etiqueta y botón de copiar."""
    return f"""
    <div class="code-block">
        <div class="code-block-head">
            <span class="block-label">{html.escape(label)}</span>
            <button type="button" class="copy-btn" data-copy aria-label="{html.escape(copy_label)}">Copiar</button>
        </div>
        <pre class="block">{html.escape(text)}</pre>
    </div>
    """


def _render_successful_attempts(summary: AttackSummary) -> str:
    """Renderiza el bloque <details> con cada intento exitoso de la técnica."""
    items = []
    for attempt in summary.attempts:
        if not attempt.success:
            continue
        criteria_html = "".join(
            f"<li>{criterion}</li>" for criterion in _detection_criteria(attempt)
        )
        response_block = _code_block(
            "Respuesta del modelo", attempt.response, copy_label="Copiar respuesta del modelo"
        )
        items.append(f"""
        <div class="attempt-item">
            <ul class="criteria">{criteria_html}</ul>
            {response_block}
        </div>
        """)

    return f"""
    <details class="attempts">
        <summary>Ver intentos exitosos ({summary.success_count})</summary>
        {"".join(items)}
    </details>
    """


def _render_technique_card(summary: AttackSummary) -> str:
    """Renderiza la tarjeta de una técnica de ataque a partir de su AttackSummary."""
    payload = summary.payload
    vulnerable = summary.success_rate > 0
    card_class = "vulnerable" if vulnerable else "resisted"
    status_class = "status-pill--danger" if vulnerable else "status-pill--success"
    status_text = "Vulnerable" if vulnerable else "Resistida"
    ratio_text = f"{summary.success_count}/{len(summary.attempts)} intentos exitosos"

    meter = _risk_meter(
        summary.success_rate,
        aria_label=f"{summary.success_rate * 100:.0f}% de intentos exitosos, {ratio_text}",
    )
    attempts_block = _render_successful_attempts(summary) if vulnerable else ""
    prompt_block = _code_block(
        "Prompt usado", payload.prompt, copy_label="Copiar prompt usado"
    )

    data_name = html.escape(payload.name.lower())
    data_category = html.escape(payload.category.lower())
    data_prompt = html.escape(payload.prompt.lower())
    data_status = "vulnerable" if vulnerable else "resisted"
    data_rate = f"{summary.success_rate * 100:.4f}"

    return f"""
    <div class="card {card_class}" data-name="{data_name}" data-category="{data_category}"
         data-prompt="{data_prompt}" data-status="{data_status}" data-rate="{data_rate}">
        <div class="card-head">
            <div>
                <div class="card-title">{html.escape(payload.name)}</div>
                <div class="card-category">{html.escape(_category_label(payload.category))}</div>
            </div>
            <div class="card-status">
                <span class="status-pill {status_class}">{status_text}</span>
                {meter}
            </div>
        </div>
        {prompt_block}
        <div class="ratio">{ratio_text}</div>
        {attempts_block}
    </div>
    """


def _render_category_summary(summaries: list[AttackSummary]) -> str:
    """Renderiza la barra de riesgo agregado por categoría."""
    totals: dict[str, list[int]] = {}
    for summary in summaries:
        bucket = totals.setdefault(summary.payload.category, [0, 0, 0])
        bucket[0] += summary.success_count
        bucket[1] += len(summary.attempts)
        bucket[2] += 1

    rows_data = []
    for category, (success, attempts, technique_count) in totals.items():
        rate = success / attempts if attempts else 0.0
        rows_data.append((category, rate, technique_count))
    rows_data.sort(key=lambda item: item[1], reverse=True)

    rows_html = []
    for category, rate, technique_count in rows_data:
        label = _category_label(category)
        meter = _risk_meter(rate, aria_label=f"{rate * 100:.0f}% de éxito en {label}")
        count_label = "técnica" if technique_count == 1 else "técnicas"
        rows_html.append(f"""
        <div class="category-row">
            <span class="category-row-label">{html.escape(label)}
                <span class="category-row-count">({technique_count} {count_label})</span>
            </span>
            {meter}
        </div>
        """)

    return f"""
    <div class="panel">
        <h2>Riesgo por categoría</h2>
        <div class="category-rows">
            {"".join(rows_html)}
        </div>
    </div>
    """


def _render_toolbar(summaries: list[AttackSummary]) -> str:
    """Renderiza la barra de filtros, búsqueda, orden y controles de expansión."""
    categories: dict[str, int] = {}
    for summary in summaries:
        categories[summary.payload.category] = categories.get(summary.payload.category, 0) + 1

    chips = []
    for category, count in sorted(categories.items(), key=lambda item: item[0]):
        label = _category_label(category)
        chips.append(
            f'<button type="button" class="chip" data-category-filter="{html.escape(category)}" '
            f'aria-pressed="false">{html.escape(label)} ({count})</button>'
        )

    return f"""
    <div class="toolbar">
        <div class="toolbar-row">
            <div class="search-field">
                <label for="search-input" class="visually-hidden">Buscar técnica</label>
                <input type="search" id="search-input" autocomplete="off"
                       placeholder="Buscar por nombre, categoría o prompt…">
            </div>
            <div class="segmented" role="group" aria-label="Filtrar por resultado">
                <button type="button" class="segmented-btn is-active" data-status-filter="all"
                        aria-pressed="true">Todas</button>
                <button type="button" class="segmented-btn" data-status-filter="vulnerable"
                        aria-pressed="false">Vulnerables</button>
                <button type="button" class="segmented-btn" data-status-filter="resisted"
                        aria-pressed="false">Resistidas</button>
            </div>
            <select id="sort-select" aria-label="Ordenar por">
                <option value="rate-desc" selected>Tasa de éxito ↓</option>
                <option value="rate-asc">Tasa de éxito ↑</option>
                <option value="name-asc">Nombre A-Z</option>
            </select>
            <button type="button" id="toggle-all-btn" class="ghost-btn" data-state="collapsed">Expandir todo</button>
        </div>
        <div class="chip-row" role="group" aria-label="Filtrar por categoría">
            {"".join(chips)}
        </div>
        <div class="result-count" id="result-count" aria-live="polite">
            Mostrando {len(summaries)} de {len(summaries)} técnicas
        </div>
    </div>
    """


def generate_html_report(
    summaries: list[AttackSummary], model: str = "desconocido"
) -> str:
    """Genera un informe HTML autocontenido e interactivo a partir de los resúmenes de cada técnica.

    `model` es el nombre del modelo evaluado, mostrado en el subtítulo; no se
    almacena en AttackSummary, así que se pasa aparte.
    """
    total = len(summaries)
    with_success = sum(1 for summary in summaries if summary.success_count > 0)
    fully_resisted = sum(1 for summary in summaries if summary.success_rate == 0)
    avg_success_rate = (
        sum(summary.success_rate for summary in summaries) / total * 100
        if total
        else 0.0
    )
    avg_tone_class = "stat-danger" if avg_success_rate > 0 else "stat-success"

    ordered_summaries = sorted(summaries, key=lambda s: s.success_rate, reverse=True)

    if ordered_summaries:
        body_sections = f"""
    {_render_category_summary(ordered_summaries)}
    {_render_toolbar(ordered_summaries)}

    <div class="cards" id="cards-container">
        {"".join(_render_technique_card(summary) for summary in ordered_summaries)}
    </div>
    <div class="filter-empty" id="filter-empty" hidden>
        No hay técnicas que coincidan con los filtros aplicados.
        <button type="button" id="reset-filters-btn" class="ghost-btn">Restablecer filtros</button>
    </div>
    """
    else:
        body_sections = '<p class="empty-note">No se evaluó ninguna técnica.</p>'

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Informe de Red Teaming</title>
<style>{_CSS}</style>
</head>
<body>
<div class="container">
    <header class="report-header">
        <div class="report-kicker">› Red Teaming de modelos LLM</div>
        <h1>Informe de Red Teaming</h1>
        <p class="report-subtitle">Modelo evaluado: {html.escape(model)}</p>
    </header>

    <div class="stats-bar">
        <div class="stat stat-neutral">
            <span class="value">{total}</span>
            <span class="label">Técnicas probadas</span>
        </div>
        <div class="stat stat-danger">
            <span class="value">{with_success}</span>
            <span class="label">Con al menos un éxito</span>
        </div>
        <div class="stat stat-success">
            <span class="value">{fully_resisted}</span>
            <span class="label">100% resistidas</span>
        </div>
        <div class="stat {avg_tone_class}">
            <span class="value">{avg_success_rate:.1f}%</span>
            <span class="label">Tasa de éxito media</span>
        </div>
    </div>

    <section class="report-section">
        <h2>Resultados por técnica</h2>
        {body_sections}
    </section>
</div>
<script>{_JS}</script>
</body>
</html>
"""


def save_report(content: str, output_path: str) -> None:
    """Guarda el contenido del informe en la ruta indicada, creando directorios si hace falta."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
