# Contract Intelligence Pipeline

> Structured information extraction from unstructured legal text using **Gemini 2.5 Flash**, **Pydantic v2**, and **Pandas** — built as a production-ready AI data pipeline.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini_2.5_Flash-google--genai-4285F4?style=flat&logo=google&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?style=flat&logo=pydantic&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-2.x-150458?style=flat&logo=pandas&logoColor=white)
![tests](https://github.com/luisqcpn/pipeline_ext_LLM/actions/workflows/tests.yml/badge.svg)

---

## What This Project Demonstrates

This pipeline tackles a core **AI Engineering challenge**: turning dense, inconsistent natural language documents into reliable, typed, queryable data — at scale.

Key competencies showcased:

- **LLM-native structured output** — uses `response_schema` with Pydantic models directly in the API call, eliminating fragile JSON parsing and regex post-processing
- **Schema-enforced extraction** — the LLM is constrained to return a typed object; the SDK validates the response before it ever reaches application code
- **Production pipeline design** — per-record error isolation, dual-sink logging, environment-based config, and CSV export with proper encoding
- **Applied NLP on a real domain** — Brazilian corporate contracts, with a domain-calibrated risk scoring rubric embedded in the system prompt

---

## Architecture

```
 Raw Contract Text (str)
         │
         ▼
 ┌───────────────────┐
 │  System Prompt    │  ← domain-specific risk rubric
 │  + User Prompt    │
 └────────┬──────────┘
          │
          ▼
 ┌───────────────────────────────────────────┐
 │  Gemini 2.5 Flash  (google-genai SDK)     │
 │                                           │
 │  GenerateContentConfig(                   │
 │    response_mime_type = "application/json"│
 │    response_schema   = ContractAnalysis   │  ← Pydantic model as schema
 │  )                                        │
 └────────┬──────────────────────────────────┘
          │  response.parsed → ContractAnalysis
          ▼
 ┌───────────────────┐
 │   Pydantic v2     │  ← type-safe, enum-validated object
 │  ContractAnalysis │
 └────────┬──────────┘
          │  .model_dump()
          ▼
 ┌───────────────────┐
 │  Pandas DataFrame │  ← aggregates all contract results
 └────────┬──────────┘
          │  .to_csv()
          ▼
 output/analise_contratos.csv  +  pipeline.log
```

---

## Extracted Schema

The model is constrained to return exactly this structure on every call:

```python
class NivelRisco(str, Enum):
    ALTO  = "ALTO"
    MEDIO = "MEDIO"
    BAIXO = "BAIXO"

class ContractAnalysis(BaseModel):
    empresa_contratada: str        # contracting company name
    valor_total:        str        # total contract value, original formatting
    nivel_risco:        NivelRisco # risk classification (ENUM-enforced)
    clausulas_criticas: list[str]  # flagged clauses requiring attention
```

No prompt engineering tricks to parse free-form JSON. The schema is the contract.

---

## Sample Output

```
id_contrato  empresa_contratada          valor_total              nivel_risco  clausulas_criticas
CTR-001      INFRASERVICES S.A.          R$ 480.000,00            ALTO         Multa de 30% por rescisão antecipada; Exclusividade por 24 meses pós-encerramento; Responsabilidade ilimitada por danos
CTR-002      CLOUDSOFT TECHNOLOGIES      R$ 85.000,00 anuais      BAIXO        Pagamento antecipado anual; Uso de dados anonimizados pela licenciante
CTR-003      QUIMICA INDUSTRIAL BRASIL   R$ 2.350.000,00 anuais   MEDIO        Reajuste mensal pelo IPCA sem limite; Suspensão de entregas sem aviso prévio; Garantia de volume mínimo de 70%
```

---

## Tests

```bash
pytest -q
```

8 offline unit tests (the Gemini client is faked, so no API key is needed) check that the schema rejects invalid risk levels, that model output is flattened into a CSV-ready row, that a missing structured response raises a clear error, that **one failing contract does not stop the batch** while a fully failed run stops loudly, that the API key is required, and that Portuguese accents survive the CSV export. They run on every push with GitHub Actions.

---

## Tech Stack & Design Decisions

| Concern | Choice | Rationale |
|---|---|---|
| LLM | Gemini 2.5 Flash | Best latency/quality ratio for structured extraction; native `response_schema` support |
| Structured output | `response_schema` (native SDK) | Avoids regex/JSON parsing fragility; schema violation raises before application code runs |
| Data validation | Pydantic v2 | Industry standard; Enum enforcement prevents invalid risk values from ever reaching the DataFrame |
| Data layer | Pandas | Standard for tabular output in DS/analytics pipelines; trivial extension to parquet/SQL |
| Config | python-dotenv | 12-factor app pattern; keeps credentials out of source |
| Logging | stdlib `logging` | Dual-sink (stdout + file); structured format for easy parsing by log aggregators |

---

## Key Engineering Patterns

**Per-record fault isolation** — a failure on one contract does not abort the pipeline. Failed IDs are collected and reported in a summary log, so the batch always produces the maximum possible output.

**Separation of concerns** — the Gemini client (`analyzer.py`), domain models (`models.py`), and pipeline orchestration (`main.py`) are decoupled. Swapping the LLM provider or output format requires touching one file.

**Schema-as-source-of-truth** — `ContractAnalysis` is defined once in `models.py` and used in three places: as the `response_schema` for the API call, as the type annotation on `response.parsed`, and as the template for `model_dump()`. There is no duplicated field definition anywhere.

---

## Setup

```bash
# Clone and enter
git clone https://github.com/<your-username>/pipeline_ext_LLM.git
cd pipeline_ext_LLM

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux / macOS

# Install dependencies
pip install -r requirements.txt

# Configure API key (get yours at https://aistudio.google.com/apikey)
cp .env.example .env          # Linux / macOS
# copy .env.example .env      # Windows (PowerShell)
# Edit .env → set GEMINI_API_KEY=<your_key>

# Run
python main.py
```

Output is written to `output/analise_contratos.csv`. Logs go to `pipeline.log` and stdout simultaneously.

---

## Project Structure

```
pipeline_ext_LLM/
├── main.py               # Pipeline orchestration, logging config, CSV export
├── analyzer.py           # Gemini client wrapper, prompt construction, response parsing
├── models.py             # Pydantic schema (ContractAnalysis + NivelRisco enum)
├── sample_contracts.py   # Three realistic Brazilian contracts for demonstration
├── tests/                # offline unit tests (pytest)
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
└── output/
    └── analise_contratos.csv   # Generated at runtime (excluded from git)
```

---

## Extending This Pipeline

The pipeline is designed to be straightforward to extend:

- **Different document types** — swap `sample_contracts.py` for any text source (PDFs via `pypdf`, database queries, S3 files)
- **New extracted fields** — add a field to `ContractAnalysis`; the schema propagates automatically to the API call
- **Batch processing** — wrap `run_pipeline()` in a loop over file chunks or paginated API results
- **Alternative LLMs** — replace `ContractAnalyzer` internals; the rest of the pipeline is provider-agnostic

---

## Stack

`Python 3.11` · `google-genai` · `Gemini 2.5 Flash` · `Pydantic v2` · `Pandas` · `python-dotenv`
