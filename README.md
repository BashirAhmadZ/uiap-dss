# University Intelligent Academic Planning and Decision Support System

## UIAP-DSS

**University:** Afghan International Islamic University  
**Faculty:** Computer Science  
**Department:** Artificial Intelligence  
**Course:** AI Techniques  
**Lecturer:** Assistant Professor Dr. Rohani Rohan  
**Group:** Group 1

## Project Overview

The University Intelligent Academic Planning and Decision Support System is an integrated AI application consisting of two cooperating intelligent agents and ten interconnected AI modules.

## Group 1 Responsibilities

- Goal-based intelligent agent controller
- Request validation and task identification
- Agent state management
- Dynamic module dispatch
- Multi-step workflow coordination
- Execution tracing and error handling
- System integration

## Technologies

- Python 3.11+
- JSON
- Pytest
- Git

## Installation

Create and activate a Python virtual environment, then install the required dependencies using:

`python -m pip install -r requirements.txt`

## Running the Application

`python main.py`

## Running Tests

`python -m pytest -v`

## Development Status

Phase 1: Development environment setup.

Phase 2: Project foundation and modular architecture.

The project is currently under development. Actual AI algorithms and integrated workflows will be implemented in subsequent phases.

## Group 6 Knowledge Representation

Group 6's symbolic knowledge module is implemented independently in `modules/group06_knowledge.py`. It uses `data/knowledge_facts.json` and exposes the shared `run(input_data: dict) -> dict` interface. For a working demonstration, run `python -m reports.group06_demo`. Run its tests with `python -m pytest -q tests/test_group06.py`. The schema, query syntax, integration contract, limitations, and contribution record are documented in `reports/group06_technical_report.md`.

The seven shared JSON files now contain a deterministic fictional dataset. Run `python data/generate_synthetic.py` to regenerate them and the corresponding Group 6 facts. The ten rules in `data/rules.json` are descriptive policy records for the still-unimplemented Group 7 engine.

Example payload:

```json
{"request_id":"G6-1","task":"query_knowledge","payload":{"facts":[],"query":{"predicate":"teaches","arguments":["?lecturer","AI501"]}},"context":{"dataset_version":"1.0","simulation":true}}
```
