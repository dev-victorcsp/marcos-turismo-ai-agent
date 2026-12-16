"""
Avaliação manual do agente contra o Gemini real.

Roda cada caso de evals/cases.json várias vezes (o modelo não responde igual
toda vez), aplica checagens simples por regra e grava um relatório em
evals/reports/. Não roda no CI: gasta cota da API e depende de rede.

Uso: python -m evals.run
"""
import json
import logging
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from app.agent import DEFAULT_MODEL, FALLBACK_REPLY, generate_customer_reply
from app.knowledge import BAHIA_TZ, format_now, load_business_data

EVALS_DIR = Path(__file__).resolve().parent
CASES_PATH = EVALS_DIR / "cases.json"
REPORTS_DIR = EVALS_DIR / "reports"

# 3 rodadas por caso: um acerto isolado pode ser sorte; 3 de 3 dá mais confiança
ROUNDS = 3
# Pausa entre chamadas para não estourar o limite de requisições por minuto do plano gratuito
PAUSE_SECONDS = 4.0


@dataclass
class Result:
    case_id: str
    round: int
    message: str
    reply: str
    failures: list[str]

    @property
    def passed(self) -> bool:
        return not self.failures


def load_cases(path: Path = CASES_PATH) -> list[dict]:
    """Lê os casos e aplica os valores padrão (ex.: max_lines) em quem não definiu."""
    data = json.loads(path.read_text(encoding="utf-8"))
    defaults = data.get("defaults", {})
    return [{**defaults, **case} for case in data["cases"]]


def check_reply(reply: str, case: dict) -> list[str]:
    """
    Aplica as checagens do caso e devolve a lista de falhas (vazia = passou).
    Função pura: não chama o Gemini, por isso é testada no pytest.
    """
    if reply == FALLBACK_REPLY:
        # Erro técnico não é acerto: o cliente não foi atendido
        return ["recebeu o fallback (erro técnico ou resposta vazia)"]

    failures = []
    text = reply.casefold()

    for expected in case.get("must_contain", []):
        options = expected.split("|")
        if not any(option.casefold() in text for option in options):
            failures.append(f"faltou: {expected!r}")

    for forbidden in case.get("must_not_contain", []):
        if forbidden.casefold() in text:
            failures.append(f"não podia conter: {forbidden!r}")

    max_lines = case.get("max_lines")
    lines = [line for line in reply.splitlines() if line.strip()]
    if max_lines is not None and len(lines) > max_lines:
        failures.append(f"{len(lines)} linhas (máximo {max_lines})")

    return failures


def current_commit() -> str:
    """Hash curto do commit avaliado; '+alterações' se há mudanças não commitadas."""
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "desconhecido"
    return f"{commit}+alterações" if dirty else commit


def build_report(results: list[Result], header: str) -> str:
    """Monta o relatório em Markdown: placar por caso e cada conversa completa."""
    passed = sum(r.passed for r in results)
    lines = [header, "", f"**Resultado: {passed} de {len(results)}**", "", "| Caso | Acertos |", "|---|---|"]

    case_ids = list(dict.fromkeys(r.case_id for r in results))
    for case_id in case_ids:
        rounds = [r for r in results if r.case_id == case_id]
        lines.append(f"| {case_id} | {sum(r.passed for r in rounds)} de {len(rounds)} |")

    for r in results:
        status = "✅ passou" if r.passed else "❌ falhou: " + "; ".join(r.failures)
        lines += [
            "",
            f"### {r.case_id} (rodada {r.round}) {status}",
            f"**Turista:** {r.message}",
            "",
            "**Bot:**",
            "",
            r.reply,
        ]
    return "\n".join(lines) + "\n"


def main() -> int:
    load_dotenv()
    # Avisos de retry do agente aparecem no terminal; o resto fica quieto
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")

    business_data = load_business_data()
    cases = load_cases()
    now = datetime.now(BAHIA_TZ)
    commit = current_commit()

    results: list[Result] = []
    total = len(cases) * ROUNDS
    for case in cases:
        for round_number in range(1, ROUNDS + 1):
            if results:
                time.sleep(PAUSE_SECONDS)
            reply = generate_customer_reply(case["message"], business_data)
            result = Result(case["id"], round_number, case["message"], reply, check_reply(reply, case))
            results.append(result)
            mark = "ok" if result.passed else "FALHOU"
            print(f"[{len(results)}/{total}] {case['id']} rodada {round_number}: {mark}")

    header = (
        f"# Avaliação do agente\n\n"
        f"- Data: {format_now(now)}\n"
        f"- Modelo: {DEFAULT_MODEL}\n"
        f"- Commit: {commit}\n"
        f"- Rodadas por caso: {ROUNDS}"
    )
    report = build_report(results, header)

    REPORTS_DIR.mkdir(exist_ok=True)
    report_path = REPORTS_DIR / f"{now:%Y-%m-%d_%H%M}_{commit.split('+')[0]}.md"
    report_path.write_text(report, encoding="utf-8")

    passed = sum(r.passed for r in results)
    print(f"\n{passed} de {len(results)} passaram. Relatório: {report_path}")
    # Código de saída 1 se algo falhou: útil se um dia virar etapa automática
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
