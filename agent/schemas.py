from typing import List, Literal
from pydantic import BaseModel, Field


class ExtractedRequirement(BaseModel):
    report_id: str = Field(description="ID в отчёте, например REQ-001")
    doc_id: str = Field(description="ID в исходном документе или 'Без номера'")
    short_text: str = Field(description="Краткая формулировка требования")
    exact_quote: str = Field(description="Точная цитата из документа")


class Defect(BaseModel):
    criterion: str = Field(
        description="Критерий по ISO/IEC/IEEE 29148:2018 или IEEE Std 830-1998"
    )
    severity: Literal["Критичный", "Серьёзный", "Незначительный"]
    quote_or_location: str = Field(
        description="Точная цитата или указание места в тексте документа"
    )
    explanation: str = Field(
        description="В чём дефект и к каким рискам в разработке/тестировании он ведёт"
    )
    recommendation: str = Field(
        description="Как исправить или уточнить формулировку"
    )


class RequirementReview(BaseModel):
    report_id: str
    status: Literal["Без замечаний", "Есть замечания"]
    defects: List[Defect] = Field(default_factory=list)


class SetLevelIssue(BaseModel):
    category: Literal[
        "Противоречие между требованиями",
        "Пропуск / Неполнота набора",
        "Дублирование",
        "Нарушение структурированности / трассируемости",
    ]
    severity: Literal["Критичный", "Серьёзный", "Незначительный"]
    related_ids: List[str] = Field(
        description="Список ID требований (например ['REQ-001', 'REQ-004']) или ['Весь документ']"
    )
    description: str = Field(
        description="Описание системного дефекта со ссылками на конкретные фрагменты документа"
    )
    recommendation: str


class AuditResult(BaseModel):
    requirements: List[ExtractedRequirement]
    individual_reviews: List[RequirementReview]
    set_level_issues: List[SetLevelIssue]
    readiness_verdict: Literal[
        "Готово к разработке и тестированию",
        "Требуется доработка (есть критичные дефекты)",
        "Не готово к разработке",
    ]
    priority_fixes: List[str]
    final_conclusion: str
