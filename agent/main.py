import argparse
import sys
from dotenv import load_dotenv

from agent.reader import read_document
from agent.analyzer import analyze_requirements
from agent.reporter import generate_markdown_report


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Агент статической проверки документа с требованиями"
    )
    parser.add_argument("input_file", help="Путь к входному документу требований")
    parser.add_argument("output_file", help="Путь к итоговому файлу отчёта")
    args = parser.parse_args()

    try:
        text = read_document(args.input_file)
        audit = analyze_requirements(text)
        generate_markdown_report(audit, args.input_file, args.output_file)
        print(f"Отчёт сохранён в {args.output_file}")
    except Exception as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
