.PHONY: lint test api ui

lint:
	ruff check app tests

test:
	pytest -q

api:
	uvicorn app.main:app --reload --port 8000

ui:
	streamlit run ui/streamlit_app.py
