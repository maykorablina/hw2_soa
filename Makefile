.PHONY: generate clean run

# Генерация Pydantic-моделей (DTO) из OpenAPI-спецификации
generate:
	datamodel-codegen \
		--input openapi/product-api.yaml \
		--output app/generated/models.py \
		--input-file-type openapi \
		--output-model-type pydantic_v2.BaseModel \
		--target-python-version 3.12 \
		--use-annotated \
		--field-constraints \
		--snake-case-field \
		--strict-nullable \
		--use-double-quotes

# Очистка сгенерированного кода
clean:
	Remove-Item -Recurse -Force app/generated -ErrorAction SilentlyContinue

# Запуск приложения (с предварительной генерацией)
run: generate
	uvicorn app.main:app --reload --port 8080
