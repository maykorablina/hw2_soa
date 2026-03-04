import subprocess
import sys
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUT_SPEC = ROOT / "openapi" / "product-api.yaml"
OUTPUT_DIR = ROOT / "app" / "generated"
OUTPUT_FILE = OUTPUT_DIR / "models.py"

def main():
    # Force UTF-8 encoding for subprocess and file I/O
    os.environ["PYTHONUTF8"] = "1"
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    init_file = OUTPUT_DIR / "__init__.py"
    if not init_file.exists():
        init_file.write_text("# Auto-generated\n", encoding="utf-8")

    # Command for datamodel-code-generator
    cmd = [
        sys.executable, "-m", "datamodel_code_generator",
        "--input", str(INPUT_SPEC),
        "--output", str(OUTPUT_FILE),
        "--input-file-type", "openapi",
        "--base-class", "pydantic.BaseModel",
        "--target-python-version", "3.12",
        "--use-annotated",
        "--use-double-quotes",
        "--use-schema-description",
        "--use-standard-collections",
        "--enum-field-as-literal", "all", # We use literal as per user request/prev behavior or fix it later
        "--output-model-type", "pydantic_v2.BaseModel",
        "--allow-population-by-field-name"
    ]

    print(f"Генерация моделей из {INPUT_SPEC} ...")
    # Run in UTF-8 mode
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")

    if result.returncode != 0:
        print(f"Ошибка генерации:\n{result.stderr}", file=sys.stderr)
        sys.exit(1)

    print(f"Модели успешно сгенерированы: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
