from pathlib import Path
from pypdf import PdfReader


def read_document(file_path: str) -> str:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {file_path}")

    suffix = path.suffix.lower()
    if suffix in {".md", ".txt", ".rst"}:
        return path.read_text(encoding="utf-8")
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        pages = []
        for idx, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            pages.append(f"--- Страница {idx} ---\n{text}")
        return "\n\n".join(pages)

    raise ValueError(
        f"Неподдерживаемый формат файла: {suffix}. Поддерживаются .md, .txt и .pdf"
    )
