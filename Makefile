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
	@echo "This deletes Reasonex from AWS in 3 parts: Oregon, Virginia, global."
	@echo "It can not be undone. Plan for about 40 minutes."
	@echo "Each part shows its list first. Type yes to delete it. Any other answer stops here."
	@for setup in us-west-2 us-east-1 global; do echo; \
	case $$setup in \
	us-west-2) echo "== Part 1 of 3: Oregon (us-west-2)"; \
		echo "Deletes: app copies, Valkey cache, load balancer, network, app images, logs, health check."; \
		echo "After this: the app still answers from Virginia, but has no backup." ;; \
	us-east-1) echo "== Part 2 of 3: Virginia (us-east-1)"; \
		echo "Deletes: the same things in Virginia."; \
		echo "After this: the web page opens, but can not answer questions." ;; \
	global) echo "== Part 3 of 3: global"; \
		echo "Deletes: the web page and the database in both regions."; \
		echo "After this: the website is offline. Saved answers and metrics are gone for good." ;; \
	esac; \
	echo "Deleting can look stuck for several minutes. Do not press Ctrl+C."; \
	echo "Started at $$(date +%H:%M). Making the list..."; \
	terraform -chdir=$(TF)/$$setup init -input=false > /dev/null && \
	terraform -chdir=$(TF)/$$setup destroy || { \
		echo; echo "Stopped at $$setup. Parts already deleted stay deleted."; \
		echo "Read the message above, then run make destroy again to continue."; exit 1; }; \
	echo "Finished $$setup at $$(date +%H:%M)."; done
	@echo; echo "All 3 parts are deleted."
	@echo "Still in AWS: the DNS zone (about 0.50 dollars a month), the Terraform state bucket and the admin keys."
