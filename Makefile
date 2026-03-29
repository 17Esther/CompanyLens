.PHONY: setup backend frontend dev ingest analyze report test clean

TICKER ?= GOOGL

setup:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

backend:
	cd backend && uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

dev:
	@echo "Start backend and frontend in separate terminals:"
	@echo "  make backend"
	@echo "  make frontend"

ingest:
	cd backend && python -m app.ingestion.pipeline --ticker $(TICKER)

analyze:
	cd backend && python -m app.analysis.forecast --ticker $(TICKER)

report:
	cd backend && python -m app.ai.workflow --ticker $(TICKER)

test:
	cd backend && python -m pytest tests/ -v

clean:
	rm -rf data/raw/* data/processed/*
	rm -f backend/data/companylens.db
