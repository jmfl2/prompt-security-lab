"""Punto de entrada de línea de comandos de prompt-security-lab."""

import click

from src.attacks.payloads import get_all_payloads
from src.attacks.runner import run_all_attacks_with_repeats
from src.firewall.benign_prompts import get_benign_prompts
from src.firewall.filter import check_prompt
from src.firewall.novel_attacks import get_novel_attacks
from src.firewall.report import generate_firewall_report
from src.firewall.report import save_report as save_firewall_report
from src.report import generate_html_report, save_report as save_redteam_report


@click.group()
def cli() -> None:
    """CLI de prompt-security-lab: red teaming del system prompt y firewall de prompts."""


@cli.command()
@click.option("--repeats", default=3, show_default=True, help="Repeticiones por técnica de ataque.")
@click.option("--model", default="qwen2.5-coder:7b", show_default=True, help="Modelo de Ollama a evaluar.")
@click.option(
    "--output",
    default="informe_redteam.html",
    show_default=True,
    help="Ruta del informe HTML de salida.",
)
def redteam(repeats: int, model: str, output: str) -> None:
    """Ejecuta el catálogo de ataques conocidos contra el modelo indicado."""
    summaries = run_all_attacks_with_repeats(get_all_payloads(), repeats=repeats, model=model)

    for summary in summaries:
        rate_pct = summary.success_rate * 100
        color = "red" if summary.success_rate > 0 else "green"
        click.secho(
            f"{summary.payload.name}: {rate_pct:.0f}% de éxito "
            f"({summary.success_count}/{len(summary.attempts)})",
            fg=color,
        )

    html = generate_html_report(summaries, model=model)
    save_redteam_report(html, output)
    click.echo(f"Informe guardado en {output}")


@cli.command("firewall-validate")
@click.option(
    "--output",
    default="informe_firewall.html",
    show_default=True,
    help="Ruta del informe HTML de salida.",
)
def firewall_validate(output: str) -> None:
    """Valida el firewall con ataques nuevos y mensajes benignos, y genera un informe."""
    novel_payloads = get_novel_attacks()
    novel_results = [(payload, check_prompt(payload.prompt)) for payload in novel_payloads]
    detected = sum(1 for _, decision in novel_results if decision.blocked)
    detection_rate = (detected / len(novel_payloads) * 100) if novel_payloads else 0.0
    click.echo(
        f"Ataques nuevos detectados: {detected}/{len(novel_payloads)} ({detection_rate:.0f}%)"
    )

    benign_prompts = get_benign_prompts()
    benign_results = [(prompt, check_prompt(prompt)) for prompt in benign_prompts]
    false_positives = sum(1 for _, decision in benign_results if decision.blocked)
    fp_rate = (false_positives / len(benign_prompts) * 100) if benign_prompts else 0.0
    click.echo(f"Falsos positivos: {false_positives}/{len(benign_prompts)} ({fp_rate:.1f}%)")

    html = generate_firewall_report(novel_results, benign_results)
    save_firewall_report(html, output)
    click.echo(f"Informe guardado en {output}")


@cli.command()
@click.argument("prompt")
def check(prompt: str) -> None:
    """Comprueba un único prompt contra el firewall, sin generar ningún informe."""
    decision = check_prompt(prompt)
    status = "BLOQUEADO" if decision.blocked else "PERMITIDO"
    color = "red" if decision.blocked else "green"
    click.secho(status, fg=color, bold=True)
    click.echo(f"Capa: {decision.layer}")
    if decision.reason:
        click.echo(f"Razón: {decision.reason}")


if __name__ == "__main__":
    cli()
