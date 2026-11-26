import os
import subprocess
from datetime import datetime
from pathlib import Path
from agent.schemas import AuditResult


def _get_agent_version() -> str:
    try:
        commit = (
            subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"],
                stderr=subprocess.DEVNULL,
            )
            .decode("utf-8")
            .strip()
        )
        return f"git-{commit}" if commit else "unknown"
    except Exception:
        return "working-tree"


def _escape_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip()


def generate_markdown_report(
    audit: AuditResult,
    source_path: str,
    output_path: str,
) -> None:
    doc_name = Path(source_path).name
    run_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    version = _get_agent_version()

    indiv_defects = [
        (rev.report_id, defect)
        for rev in audit.individual_reviews
        for defect in rev.defects
    ]
    total_requirements = len(audit.requirements)
    total_violations = len(indiv_defects) + len(audit.set_level_issues)

    critical_indiv = [
        (req_id, defect)
        for req_id, defect in indiv_defects
        if defect.severity == "Критичный"
    ]
    critical_set = [
        issue for issue in audit.set_level_issues if issue.severity == "Критичный"
    ]

    lines: list[str] = [
        "# Отчёт о статической проверке требований",
        "",
        "## 1. Паспорт прогона",
        f"- **Документ:** `{doc_name}` (`{source_path}`)",
        f"- **Дата запуска:** {run_date}",
        f"- **Модель:** `{model_name}`",
        f"- **Версия агента:** `{version}`",
        "",
        "## 2. Нарезка требований",
        "| ID в отчёте | ID в документе | Краткая формулировка | Цитата из документа |",
        "|---|---|---|---|",
    ]

    for req in audit.requirements:
        lines.append(
            f"| {_escape_cell(req.report_id)} "
            f"| {_escape_cell(req.doc_id)} "
            f"| {_escape_cell(req.short_text)} "
            f"| «{_escape_cell(req.exact_quote)}» |"
        )

    lines.extend(["", "## 3. Проверка каждого требования", ""])
    req_titles = {r.report_id: r.short_text for r in audit.requirements}
    for rev in audit.individual_reviews:
        title = req_titles.get(rev.report_id, "")
        heading = f"### {rev.report_id}" + (f" — {title}" if title else "")
        lines.append(heading)
        lines.append(f"- **Статус:** {rev.status}")
        if not rev.defects:
            lines.append("- Замечаний не выявлено.")
        else:
            for idx, defect in enumerate(rev.defects, start=1):
                lines.append(
                    f"- **Нарушение {idx} [{defect.severity}] ({defect.criterion}):** "
                    f"{defect.explanation}"
                )
                lines.append(f"  - *Фрагмент:* «{defect.quote_or_location}»")
                lines.append(f"  - *Рекомендация:* {defect.recommendation}")
        lines.append("")

    lines.extend(["## 4. Проверка всего набора требований", ""])
    if not audit.set_level_issues:
        lines.append("Проблем на уровне всего набора требований не выявлено.")
        lines.append("")
    else:
        for idx, issue in enumerate(audit.set_level_issues, start=1):
            ids_str = ", ".join(issue.related_ids)
            lines.append(f"### {idx}. [{issue.severity}] {issue.category}")
            lines.append(f"- **Связанные требования:** {ids_str}")
            lines.append(f"- **Описание:** {issue.description}")
            lines.append(f"- **Рекомендация:** {issue.recommendation}")
            lines.append("")

    lines.extend([
        "## 5. Сводка",
        f"- **Число требований:** {total_requirements}",
        f"- **Число нарушений:** {total_violations} "
        f"(по требованиям: {len(indiv_defects)}, по набору: {len(audit.set_level_issues)})",
        f"- **Критичных дефектов:** {len(critical_indiv) + len(critical_set)}",
        "",
        "### Критичные дефекты",
    ])

    if not critical_indiv and not critical_set:
        lines.append("- Критичных дефектов нет.")
    else:
        for req_id, defect in critical_indiv:
            lines.append(
                f"- **{req_id} ({defect.criterion}):** {defect.explanation} "
                f"(«{defect.quote_or_location}»)"
            )
        for issue in critical_set:
            ids_str = ", ".join(issue.related_ids)
            lines.append(
                f"- **Набор [{ids_str}] ({issue.category}):** {issue.description}"
            )

    lines.extend([
        "",
        "## 6. Итог",
        f"**Готовность:** {audit.readiness_verdict}",
        "",
        audit.final_conclusion,
        "",
        "### Что исправить в первую очередь",
    ])

    if audit.priority_fixes:
        for idx, item in enumerate(audit.priority_fixes, start=1):
            lines.append(f"{idx}. {item}")
    else:
        lines.append("1. Критичных доработок перед стартом не требуется.")

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
