PYTHON ?= python3

.PHONY: install format lint typecheck test docs-check yaml-check validate validate-azure-architecture validate-portfolio-readiness generate-data-ci validate-data-ci generate-data-dev validate-data-dev generate-data-enterprise validate-data-enterprise development-pipeline forecast-passenger-demand-ci predict-flight-delays-ci analyse-aircraft-health-ci score-disruptions-ci monitor-platform-ci run-operations-assistant-ci build-dashboard-outputs-ci forecast-passenger-demand-dev predict-flight-delays-dev analyse-aircraft-health-dev score-disruptions-dev monitor-platform-dev run-operations-assistant-dev build-dashboard-outputs-dev test-data-generation test-schedule-generation test-ingestion-validation test-passenger-forecasting test-delay-prediction test-maintenance-analytics test-disruption-scoring test-monitoring test-genai-assistant test-dashboard-outputs test-azure-architecture test-portfolio-readiness describe-validation-ci describe-passenger-forecast-ci describe-delay-prediction-ci describe-aircraft-health-ci describe-disruption-scoring-ci describe-monitoring-ci describe-operations-assistant-ci describe-dashboard-outputs-ci quality clean

install:
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e ".[dev]"

format:
	$(PYTHON) -m ruff format .
	$(PYTHON) -m ruff check --fix .

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

typecheck:
	$(PYTHON) -m mypy

test:
	$(PYTHON) -m pytest

docs-check:
	$(PYTHON) -m pymarkdown --config .pymarkdown.yml scan README.md CONTRIBUTING.md SECURITY.md docs diagrams

yaml-check:
	$(PYTHON) -m yamllint .

validate:
	$(PYTHON) -m airline_operations_intelligence.cli validate-repository

validate-azure-architecture:
	$(PYTHON) scripts/validate_azure_architecture.py

validate-portfolio-readiness:
	$(PYTHON) scripts/validate_portfolio_readiness.py

generate-data-ci:
	$(PYTHON) -m airline_operations_intelligence.cli generate-data --config configs/data_generation_ci.yaml --run-id ci-quality --overwrite

validate-data-ci: generate-data-ci
	$(PYTHON) -m airline_operations_intelligence.cli validate-data --source-run-dir data/raw/ci-quality --config configs/validation_ci.yaml --validation-run-id ci-quality --overwrite

generate-data-dev:
	$(PYTHON) -m airline_operations_intelligence.cli generate-data --config configs/data_generation.yaml --run-id dev-quality --overwrite

validate-data-dev: generate-data-dev
	$(PYTHON) -m airline_operations_intelligence.cli validate-data --source-run-dir data/raw/dev-quality --config configs/validation.yaml --validation-run-id dev-quality --overwrite

generate-data-enterprise:
	$(PYTHON) -m airline_operations_intelligence.cli generate-data --config configs/data_generation_enterprise.yaml --run-id enterprise-benchmark --overwrite

validate-data-enterprise: generate-data-enterprise
	$(PYTHON) -m airline_operations_intelligence.cli validate-data --source-run-dir data/raw/enterprise-benchmark --config configs/validation.yaml --validation-run-id enterprise-benchmark --overwrite

forecast-passenger-demand-ci: validate-data-ci
	$(PYTHON) -m airline_operations_intelligence.cli forecast-passenger-demand --validation-report-dir reports/validation/ci-quality --config configs/passenger_forecasting_ci.yaml --forecast-run-id ci-quality --overwrite

predict-flight-delays-ci: validate-data-ci
	$(PYTHON) -m airline_operations_intelligence.cli predict-flight-delays --validation-report-dir reports/validation/ci-quality --config configs/delay_prediction_ci.yaml --delay-run-id ci-quality --overwrite

analyse-aircraft-health-ci: validate-data-ci
	$(PYTHON) -m airline_operations_intelligence.cli analyse-aircraft-health --validation-report-dir reports/validation/ci-quality --config configs/maintenance_analytics_ci.yaml --maintenance-run-id ci-quality --overwrite

score-disruptions-ci: validate-data-ci
	$(PYTHON) -m airline_operations_intelligence.cli score-disruptions --validation-report-dir reports/validation/ci-quality --config configs/disruption_scoring_ci.yaml --disruption-run-id ci-quality --overwrite

monitor-platform-ci: score-disruptions-ci forecast-passenger-demand-ci predict-flight-delays-ci analyse-aircraft-health-ci
	$(PYTHON) -m airline_operations_intelligence.cli monitor-platform --generation-run-dir data/raw/ci-quality --validation-report-dir reports/validation/ci-quality --passenger-forecast-report-dir reports/passenger_forecasting/ci-quality --delay-prediction-report-dir reports/delay_prediction/ci-quality --maintenance-report-dir reports/maintenance_analytics/ci-quality --disruption-report-dir reports/disruption_scoring/ci-quality --config configs/monitoring_ci.yaml --monitoring-run-id ci-quality --overwrite

run-operations-assistant-ci: monitor-platform-ci
	$(PYTHON) -m airline_operations_intelligence.cli run-operations-assistant --generation-run-dir data/raw/ci-quality --validation-report-dir reports/validation/ci-quality --passenger-forecast-report-dir reports/passenger_forecasting/ci-quality --delay-prediction-report-dir reports/delay_prediction/ci-quality --maintenance-report-dir reports/maintenance_analytics/ci-quality --disruption-report-dir reports/disruption_scoring/ci-quality --monitoring-report-dir reports/monitoring/ci-quality --config configs/genai_assistant_ci.yaml --intent executive_operations_brief --assistant-run-id ci-quality --overwrite

build-dashboard-outputs-ci: monitor-platform-ci
	$(PYTHON) -m airline_operations_intelligence.cli build-dashboard-outputs --generation-run-dir data/raw/ci-quality --validation-report-dir reports/validation/ci-quality --passenger-forecast-report-dir reports/passenger_forecasting/ci-quality --delay-prediction-report-dir reports/delay_prediction/ci-quality --maintenance-report-dir reports/maintenance_analytics/ci-quality --disruption-report-dir reports/disruption_scoring/ci-quality --monitoring-report-dir reports/monitoring/ci-quality --config configs/dashboard_outputs_ci.yaml --dashboard-run-id ci-quality --overwrite

forecast-passenger-demand-dev: validate-data-dev
	$(PYTHON) -m airline_operations_intelligence.cli forecast-passenger-demand --validation-report-dir reports/validation/dev-quality --config configs/passenger_forecasting.yaml --forecast-run-id dev-quality --overwrite

predict-flight-delays-dev: validate-data-dev
	$(PYTHON) -m airline_operations_intelligence.cli predict-flight-delays --validation-report-dir reports/validation/dev-quality --config configs/delay_prediction.yaml --delay-run-id dev-quality --overwrite

analyse-aircraft-health-dev: validate-data-dev
	$(PYTHON) -m airline_operations_intelligence.cli analyse-aircraft-health --validation-report-dir reports/validation/dev-quality --config configs/maintenance_analytics.yaml --maintenance-run-id dev-quality --overwrite

score-disruptions-dev: validate-data-dev
	$(PYTHON) -m airline_operations_intelligence.cli score-disruptions --validation-report-dir reports/validation/dev-quality --config configs/disruption_scoring.yaml --disruption-run-id dev-quality --overwrite

monitor-platform-dev: score-disruptions-dev forecast-passenger-demand-dev predict-flight-delays-dev analyse-aircraft-health-dev
	$(PYTHON) -m airline_operations_intelligence.cli monitor-platform --generation-run-dir data/raw/dev-quality --validation-report-dir reports/validation/dev-quality --passenger-forecast-report-dir reports/passenger_forecasting/dev-quality --delay-prediction-report-dir reports/delay_prediction/dev-quality --maintenance-report-dir reports/maintenance_analytics/dev-quality --disruption-report-dir reports/disruption_scoring/dev-quality --config configs/monitoring.yaml --monitoring-run-id dev-quality --overwrite

run-operations-assistant-dev: monitor-platform-dev
	$(PYTHON) -m airline_operations_intelligence.cli run-operations-assistant --generation-run-dir data/raw/dev-quality --validation-report-dir reports/validation/dev-quality --passenger-forecast-report-dir reports/passenger_forecasting/dev-quality --delay-prediction-report-dir reports/delay_prediction/dev-quality --maintenance-report-dir reports/maintenance_analytics/dev-quality --disruption-report-dir reports/disruption_scoring/dev-quality --monitoring-report-dir reports/monitoring/dev-quality --config configs/genai_assistant.yaml --intent executive_operations_brief --assistant-run-id dev-quality --overwrite

build-dashboard-outputs-dev: monitor-platform-dev
	$(PYTHON) -m airline_operations_intelligence.cli build-dashboard-outputs --generation-run-dir data/raw/dev-quality --validation-report-dir reports/validation/dev-quality --passenger-forecast-report-dir reports/passenger_forecasting/dev-quality --delay-prediction-report-dir reports/delay_prediction/dev-quality --maintenance-report-dir reports/maintenance_analytics/dev-quality --disruption-report-dir reports/disruption_scoring/dev-quality --monitoring-report-dir reports/monitoring/dev-quality --config configs/dashboard_outputs.yaml --dashboard-run-id dev-quality --overwrite

development-pipeline: build-dashboard-outputs-dev run-operations-assistant-dev

test-data-generation:
	$(PYTHON) -m pytest tests/integration/test_data_generation.py

test-schedule-generation:
	$(PYTHON) -m pytest tests/unit/test_schedule_generation.py

test-ingestion-validation:
	$(PYTHON) -m pytest tests/unit/test_validation_config.py tests/unit/test_ingestion_validation.py tests/integration/test_validation_pipeline.py

test-passenger-forecasting:
	$(PYTHON) -m pytest tests/unit/test_passenger_forecasting_config.py tests/unit/test_passenger_forecasting.py tests/integration/test_passenger_forecasting_pipeline.py

test-delay-prediction:
	$(PYTHON) -m pytest tests/unit/test_delay_prediction_config.py tests/unit/test_delay_prediction.py tests/integration/test_delay_prediction_pipeline.py

test-maintenance-analytics:
	$(PYTHON) -m pytest tests/unit/test_maintenance_analytics_config.py tests/unit/test_maintenance_analytics.py tests/integration/test_maintenance_analytics_pipeline.py

test-disruption-scoring:
	$(PYTHON) -m pytest tests/unit/test_disruption_scoring_config.py tests/unit/test_disruption_scoring.py tests/integration/test_disruption_scoring_pipeline.py

test-monitoring:
	$(PYTHON) -m pytest tests/unit/test_monitoring_config.py tests/unit/test_monitoring.py tests/integration/test_monitoring_pipeline.py

test-genai-assistant:
	$(PYTHON) -m pytest tests/unit/test_genai_assistant_config.py tests/unit/test_genai_assistant.py tests/integration/test_genai_assistant_pipeline.py

test-dashboard-outputs:
	$(PYTHON) -m pytest tests/unit/test_dashboard_outputs_config.py tests/unit/test_dashboard_outputs.py tests/integration/test_dashboard_outputs_pipeline.py

test-azure-architecture:
	$(PYTHON) -m pytest tests/unit/test_azure_architecture_mapping.py tests/integration/test_azure_architecture_static.py

test-portfolio-readiness:
	$(PYTHON) -m pytest tests/unit/test_portfolio_readiness.py

describe-validation-ci:
	$(PYTHON) -m airline_operations_intelligence.cli describe-validation --report-dir reports/validation/ci-quality

describe-passenger-forecast-ci:
	$(PYTHON) -m airline_operations_intelligence.cli describe-passenger-forecast --forecast-report-dir reports/passenger_forecasting/ci-quality

describe-delay-prediction-ci:
	$(PYTHON) -m airline_operations_intelligence.cli describe-delay-prediction --delay-report-dir reports/delay_prediction/ci-quality

describe-aircraft-health-ci:
	$(PYTHON) -m airline_operations_intelligence.cli describe-aircraft-health --maintenance-report-dir reports/maintenance_analytics/ci-quality

describe-disruption-scoring-ci:
	$(PYTHON) -m airline_operations_intelligence.cli describe-disruption-scoring --disruption-report-dir reports/disruption_scoring/ci-quality

describe-monitoring-ci:
	$(PYTHON) -m airline_operations_intelligence.cli describe-monitoring --monitoring-report-dir reports/monitoring/ci-quality

describe-operations-assistant-ci:
	$(PYTHON) -m airline_operations_intelligence.cli describe-operations-assistant --assistant-report-dir reports/genai_assistant/ci-quality

describe-dashboard-outputs-ci:
	$(PYTHON) -m airline_operations_intelligence.cli describe-dashboard-outputs --dashboard-report-dir reports/dashboard_outputs/ci-quality

quality: lint typecheck test docs-check yaml-check validate validate-azure-architecture validate-portfolio-readiness generate-data-ci validate-data-ci forecast-passenger-demand-ci predict-flight-delays-ci analyse-aircraft-health-ci score-disruptions-ci monitor-platform-ci run-operations-assistant-ci build-dashboard-outputs-ci validate-data-dev clean

clean:
	rm -rf .mypy_cache .pytest_cache .ruff_cache build dist *.egg-info data/raw/ci-quality data/raw/.ci-quality.tmp data/raw/dev-quality data/raw/.dev-quality.tmp data/raw/enterprise-benchmark data/raw/.enterprise-benchmark.tmp data/raw/e02-scale-1000 data/raw/e02-scale-5000 data/raw/e02-scale-10000 data/raw/.e02-scale-1000.tmp data/raw/.e02-scale-5000.tmp data/raw/.e02-scale-10000.tmp data/interim/ci-quality data/interim/.ci-quality.tmp data/interim/dev-quality data/interim/.dev-quality.tmp data/processed/ci-quality data/processed/.ci-quality.tmp data/processed/dev-quality data/processed/.dev-quality.tmp reports/validation/ci-quality reports/validation/.ci-quality.tmp reports/validation/dev-quality reports/validation/.dev-quality.tmp reports/validation/enterprise-benchmark reports/validation/.enterprise-benchmark.tmp reports/validation/e02-scale-1000 reports/validation/e02-scale-5000 reports/validation/e02-scale-10000 reports/validation/.e02-scale-1000.tmp reports/validation/.e02-scale-5000.tmp reports/validation/.e02-scale-10000.tmp data/interim/e02-scale-1000 data/interim/e02-scale-5000 data/interim/e02-scale-10000 data/processed/e02-scale-1000 data/processed/e02-scale-5000 data/processed/e02-scale-10000 outputs/passenger_forecasting/ci-quality outputs/passenger_forecasting/.ci-quality.tmp outputs/passenger_forecasting/dev-quality outputs/passenger_forecasting/.dev-quality.tmp outputs/models/passenger_forecasting/ci-quality outputs/models/passenger_forecasting/.ci-quality.tmp outputs/models/passenger_forecasting/dev-quality outputs/models/passenger_forecasting/.dev-quality.tmp reports/passenger_forecasting/ci-quality reports/passenger_forecasting/.ci-quality.tmp reports/passenger_forecasting/dev-quality reports/passenger_forecasting/.dev-quality.tmp outputs/delay_prediction/ci-quality outputs/delay_prediction/.ci-quality.tmp outputs/delay_prediction/dev-quality outputs/delay_prediction/.dev-quality.tmp outputs/models/delay_prediction/ci-quality outputs/models/delay_prediction/.ci-quality.tmp outputs/models/delay_prediction/dev-quality outputs/models/delay_prediction/.dev-quality.tmp reports/delay_prediction/ci-quality reports/delay_prediction/.ci-quality.tmp reports/delay_prediction/dev-quality reports/delay_prediction/.dev-quality.tmp outputs/maintenance_analytics/ci-quality outputs/maintenance_analytics/.ci-quality.tmp outputs/maintenance_analytics/dev-quality outputs/maintenance_analytics/.dev-quality.tmp reports/maintenance_analytics/ci-quality reports/maintenance_analytics/.ci-quality.tmp reports/maintenance_analytics/dev-quality reports/maintenance_analytics/.dev-quality.tmp outputs/disruption_scoring/ci-quality outputs/disruption_scoring/.ci-quality.tmp outputs/disruption_scoring/dev-quality outputs/disruption_scoring/.dev-quality.tmp reports/disruption_scoring/ci-quality reports/disruption_scoring/.ci-quality.tmp reports/disruption_scoring/dev-quality reports/disruption_scoring/.dev-quality.tmp outputs/monitoring/ci-quality outputs/monitoring/.ci-quality.tmp outputs/monitoring/dev-quality outputs/monitoring/.dev-quality.tmp reports/monitoring/ci-quality reports/monitoring/.ci-quality.tmp reports/monitoring/dev-quality reports/monitoring/.dev-quality.tmp outputs/genai_assistant/ci-quality outputs/genai_assistant/.ci-quality.tmp outputs/genai_assistant/dev-quality outputs/genai_assistant/.dev-quality.tmp reports/genai_assistant/ci-quality reports/genai_assistant/.ci-quality.tmp reports/genai_assistant/dev-quality reports/genai_assistant/.dev-quality.tmp dashboard/outputs/ci-quality dashboard/outputs/.ci-quality.tmp dashboard/outputs/dev-quality dashboard/outputs/.dev-quality.tmp reports/dashboard_outputs/ci-quality reports/dashboard_outputs/.ci-quality.tmp reports/dashboard_outputs/dev-quality reports/dashboard_outputs/.dev-quality.tmp
