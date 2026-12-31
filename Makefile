# Short commands for this project. Run "make" to see them.
TF := infrastructure/terraform/environments
SETUPS := global us-east-1 us-west-2
REGIONS := us-east-1 us-west-2

.PHONY: help start api page test setup plan deploy failover recover destroy

help: ## Show this list
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "make %-8s %s\n", $$1, $$2}'

start: ## Laptop: start the databases
	docker compose up -d --wait
	cd backend && uv run --frozen python -m app.persistence.dynamodb

api: ## Laptop: run the API on port 8000
	cd backend && uv run --frozen uvicorn app.main:app --port 8000

page: ## Laptop: run the web page on port 5173
	cd frontend && npm ci && VITE_API_URL=http://localhost:8000 npm run dev

test: ## Laptop: run all tests
	cd backend && uv run --frozen pytest -q
	cd frontend && npm test

setup: ## AWS: create the state storage and the admin key, once per account
	./infrastructure/setup.sh $(REGIONS)

plan: ## AWS: show what a deploy would change
	@for setup in $(SETUPS); do echo "== $$setup"; \
	terraform -chdir=$(TF)/$$setup init -input=false > /dev/null && \
	terraform -chdir=$(TF)/$$setup plan || exit 1; done

deploy: ## AWS: apply everything in the right order, asks "yes" for each part
	@for setup in $(SETUPS); do echo "== $$setup"; \
	terraform -chdir=$(TF)/$$setup init -input=false > /dev/null && \
	terraform -chdir=$(TF)/$$setup apply || exit 1; done

failover: ## AWS: break Virginia, time how long Oregon takes, then repair it
	cd backend && uv run --frozen python ../benchmarks/failover.py

recover: ## AWS: turn Virginia back on, if a failover test was cut off
	cd backend && uv run --frozen python ../benchmarks/failover.py recover

# The reverse order of deploy, because the regions use the database permission from global.
destroy: ## AWS: delete everything, asks "yes" for each part
	@for setup in us-west-2 us-east-1 global; do echo "== $$setup"; \
	terraform -chdir=$(TF)/$$setup init -input=false > /dev/null && \
	terraform -chdir=$(TF)/$$setup destroy || exit 1; done
