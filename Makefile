# Central command runner for vibe-types.
# Run `make` (or `make help`) to list targets.

SHELL := /bin/bash
.DEFAULT_GOAL := help

PY_PROJECT  := projects/python-project
TS_PROJECT  := projects/typescript-project
SC_PROJECT  := projects/scala-project
PROBE_FLAGS := plugin/skills/verify-markdown-snippets/scripts/probe_flags.py
VERIFY      := plugin/skills/verify-markdown-snippets/scripts/verify_markdown.py
VERIFY_DOCS := bash plugin/skills/verify-markdown-snippets/scripts/verify_docs.sh

.PHONY: help setup verify scala-probe verify-python verify-python-evals verify-rust verify-rust-evals verify-scala verify-scala-evals verify-typescript verify-typescript-evals verify-lean verify-lean-evals tenets-check test check release-check clean eval-triggering eval-behavioral eval-all optimize optimize-all

help: ## List available targets
	@grep -E '^[a-zA-Z0-9_-]+:.*##' $(MAKEFILE_LIST) \
		| awk 'BEGIN{FS=":.*## "}{printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

setup: ## Install reference-project deps used by the snippet checkers (Python venv + TypeScript compiler)
	cd $(PY_PROJECT) && uv sync
	cd $(TS_PROJECT) && npm install

verify: ## Verify code snippets in one markdown file: make verify FILE=path/to.md [MATCH=1]
	@if [ -z "$(FILE)" ]; then echo "usage: make verify FILE=<markdown file> [MATCH=1]"; exit 2; fi; \
	python3 $(VERIFY) "$(FILE)" $(if $(MATCH),--match-errors,)

verify-python: ## Verify every Python doc snippet (catalog + usecases): make verify-python [MATCH=1]
	@$(VERIFY_DOCS) python python-project $(if $(MATCH),--match-errors,)

verify-python-evals: ## Check Python task fixtures, scorer regressions, and published runtime examples
	@for task in evals/behavioral/tasks/python/*.json; do python3 evals/behavioral/score.py "$$task" --validate || exit $$?; done
	uv run --project $(PY_PROJECT) --locked pytest -q evals/behavioral/test_python_probes.py $(PY_PROJECT)/test_skill_examples.py

verify-rust: ## Verify every Rust doc snippet (slow; first run builds deps): make verify-rust [MATCH=1]
	@$(VERIFY_DOCS) rust rust-project $(if $(MATCH),--match-errors,)
	cd projects/rust-project && cargo test --doc --locked

verify-rust-evals: ## Check the four Rust evaluation tasks and division regressions
	@for task in evals/behavioral/tasks/rust/*.json; do python3 evals/behavioral/score.py "$$task" --validate || exit $$?; done
	uv run --with pytest pytest -q evals/behavioral/test_rust_division.py

verify-scala: ## Verify every Scala doc snippet (slow; first run fetches the compiler): make verify-scala [MATCH=1]
	@$(VERIFY_DOCS) scala3 scala-project $(if $(MATCH),--match-errors,)

verify-scala-evals: ## Check Scala task fixtures, scorer regressions, and executable guide examples
	@for task in evals/behavioral/tasks/scala3/*.json; do python3 evals/behavioral/score.py "$$task" --validate || exit $$?; done
	uv run --with pytest pytest -q evals/behavioral/test_scala_probes.py $(SC_PROJECT)/test_skill_examples.py

verify-typescript: ## Verify every TypeScript doc snippet (run `make setup` first): make verify-typescript [MATCH=1]
	@$(VERIFY_DOCS) typescript typescript-project $(if $(MATCH),--match-errors,)

verify-typescript-evals: ## Check TypeScript task fixtures, scorer regressions, and executable guide examples
	@for task in evals/behavioral/tasks/typescript/*.json; do python3 evals/behavioral/score.py "$$task" --validate || exit $$?; done
	uv run --with pytest pytest -q evals/behavioral/test_typescript_probes.py $(TS_PROJECT)/test_skill_examples.py

verify-lean-evals: ## Check all Lean fixtures, scorer regressions, and executable skill examples
	@for task in evals/behavioral/tasks/lean/*.json; do python3 evals/behavioral/score.py "$$task" --validate || exit $$?; done
	uv run --with pytest pytest -q evals/behavioral/test_lean_probes.py projects/lean-project/test_skill_examples.py

scala-probe: ## Compile an ad-hoc Scala file with the exact config the doc checker uses: make scala-probe FILE=path/to.scala
	@if [ -z "$(FILE)" ]; then echo "usage: make scala-probe FILE=<scala file>"; exit 2; fi; \
	if [ ! -f "$(FILE)" ]; then echo "no such file: $(FILE)"; exit 2; fi; \
	flags=$$(python3 $(PROBE_FLAGS)) || exit $$?; \
	cd $(SC_PROJECT) && scala-cli compile --server=false $$flags "$(abspath $(FILE))"

verify-lean: ## Verify every Lean doc snippet (needs the Lean toolchain via elan): make verify-lean [MATCH=1]
	@$(VERIFY_DOCS) lean lean-project $(if $(MATCH),--match-errors,)

CORE_SKILL := plugin/skills/core-tenets/SKILL.md
TENET_TITLES := sed -nE 's/^([0-9]+\. \*\*[^*]+\*\*).*/\1/p'
SHORT_TENETS := awk '/^\*\*The cost rule/{show=1} /^---$$/{show=0} show && NF'

tenets-check: ## Check the full tenets, the short skill, and the README summary
	@fail=0; \
	for lang in scala3 rust python lean typescript; do \
		if diff -q \
			<(awk '/^## Core tenets/{f=1;next} /^## Full catalog/{f=0} f' plugin/skills/$$lang/SKILL.md | sed -E 's/ → .*$$//') \
			<(awk '/^---$$/{f=1;next} f' docs/core-tenets.md) >/dev/null; then \
			echo "  ok    $$lang"; \
		else \
			echo "  DRIFT $$lang"; fail=1; \
		fi; \
	done; \
	if [ $$fail -ne 0 ]; then \
		echo "tenets out of sync: edit docs/core-tenets.md, then propagate the wording to the skills"; \
		exit 1; \
	fi
	@diff -u <($(TENET_TITLES) docs/core-tenets.md) <($(TENET_TITLES) $(CORE_SKILL))
	@diff -u <($(SHORT_TENETS) README.md) <($(SHORT_TENETS) $(CORE_SKILL))
	@echo "  ok    core-tenets"

# All eval/optimize targets take MODEL=<id> (or set VT_MODEL once for the whole shell).
# Default = your CLI-configured model. The model only affects L1/L2 (claude -p);
# the L0 snippet checks (verify-*) are compiler-driven and model-independent.

eval-triggering: ## L1 eval — do the right language skills trigger? make eval-triggering [MODEL=…] [RUNS=3]
	python3 evals/triggering/run_triggering.py --runs-per-query $(or $(RUNS),3) $(if $(MODEL),--model $(MODEL),) --verbose

eval-behavioral: ## L2 eval. make eval-behavioral [MODEL=…] [RUNS=3] [TASK=…] [SKILL=rust|typescript|python|scala3|lean] [BACKEND=claude|openai] [API_BASE=http://vllm:8000/v1]
	uv run --no-project --with litellm python evals/behavioral/run_behavioral.py --runs $(or $(RUNS),3) $(if $(MODEL),--model $(MODEL),) $(if $(TASK),--task $(TASK),) $(if $(SKILL),--lang $(SKILL),) $(if $(BACKEND),--backend $(BACKEND),) $(if $(API_BASE),--api-base $(API_BASE),) --verbose

eval-all: eval-triggering eval-behavioral ## Run both behavioral layers (L1 + L2) for a model: make eval-all MODEL=…

optimize: ## L1 GEPA-optimize a skill description (needs OPENAI_API_KEY): make optimize SKILL=typescript [MODEL=…] [BUDGET=60] [REFLECT=openai/gpt-5]
	@if [ -z "$(SKILL)" ]; then echo "usage: make optimize SKILL=<rust|python|scala3|lean|typescript> [MODEL=…] [BUDGET=60] [REFLECT=…]"; exit 2; fi
	uv run --no-project --with gepa --with litellm python evals/triggering/optimize.py --skill $(SKILL) $(if $(MODEL),--model $(MODEL),) $(if $(BUDGET),--max-metric-calls $(BUDGET),) $(if $(REFLECT),--reflection-model $(REFLECT),)

optimize-all: ## L1 GEPA-optimize ALL five skill descriptions (expensive): make optimize-all [MODEL=…] [BUDGET=60]
	@for s in scala3 rust python lean typescript; do \
		echo "===================== optimize $$s ====================="; \
		$(MAKE) --no-print-directory optimize SKILL=$$s MODEL=$(MODEL) BUDGET=$(BUDGET) REFLECT=$(REFLECT); \
	done

test: ## Run the snippet extractor and verifier tests
	cd plugin/skills/verify-markdown-snippets/scripts && uv run --with pytest pytest -q

check: tenets-check test ## Run the fast, dependency-light checks (tenets sync + extractor tests)

release-check: check verify-scala verify-scala-evals verify-python verify-python-evals verify-rust verify-rust-evals verify-typescript verify-typescript-evals verify-lean verify-lean-evals ## Verify all five language guides, evaluations, portable skill installs, and Claude commands
	uv run --script scripts/check_release.py

clean: ## Remove caches and generated snippet reports
	find . -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
	rm -rf $(PY_PROJECT)/reports
