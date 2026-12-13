"""Offline unit tests: the Gemini client is faked, so no API key or network is needed."""

from types import SimpleNamespace

import pandas as pd
import pytest
from pydantic import ValidationError

import main
from analyzer import ContractAnalyzer
from models import ContractAnalysis, NivelRisco
from sample_contracts import SAMPLE_CONTRACTS

PARSED = ContractAnalysis(
    empresa_contratada="INFRASERVICES S.A.",
    valor_total="R$ 480.000,00",
    nivel_risco=NivelRisco.ALTO,
    clausulas_criticas=["Multa de 30%", "Responsabilidade ilimitada"],
)


class FakeModels:
    def __init__(self, parsed):
        self.parsed = parsed

    def generate_content(self, model, contents, config):
        return SimpleNamespace(parsed=self.parsed)


def _analyzer(parsed) -> ContractAnalyzer:
    analyzer = ContractAnalyzer(api_key="test-key")
    analyzer.client = SimpleNamespace(models=FakeModels(parsed))
    return analyzer


def test_schema_rejects_unknown_risk_level():
    with pytest.raises(ValidationError):
        ContractAnalysis(empresa_contratada="X", valor_total="1", nivel_risco="CRITICO", clausulas_criticas=[])


def test_analyze_flattens_result_into_a_csv_ready_row():
    row = _analyzer(PARSED).analyze("CTR-001", "texto")
    assert row == {
        "id_contrato": "CTR-001",
        "empresa_contratada": "INFRASERVICES S.A.",
        "valor_total": "R$ 480.000,00",
        "nivel_risco": "ALTO",
        "clausulas_criticas": "Multa de 30%; Responsabilidade ilimitada",
    }


def test_analyze_raises_when_model_returns_no_structured_output():
    with pytest.raises(ValueError, match="CTR-009"):
        _analyzer(None).analyze("CTR-009", "texto")


class FlakyAnalyzer:
    """Stands in for ContractAnalyzer: fails on contracts whose text says FAIL."""

    def __init__(self, api_key):
        pass

    def analyze(self, contract_id, text):
        if "FAIL" in text:
            raise RuntimeError("API error")
        return {"clausulas_criticas": "", "nivel_risco": "BAIXO", "valor_total": "1",
                "empresa_contratada": "E", "id_contrato": contract_id}


@pytest.fixture
def flaky(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(main, "ContractAnalyzer", FlakyAnalyzer)


def test_one_failed_contract_does_not_stop_the_batch(flaky):
    df = main.run_pipeline([{"id": "A", "texto": "ok"}, {"id": "B", "texto": "FAIL"}, {"id": "C", "texto": "ok"}])
    assert list(df["id_contrato"]) == ["A", "C"]
    assert list(df.columns) == ["id_contrato", "empresa_contratada", "valor_total", "nivel_risco", "clausulas_criticas"]


def test_pipeline_fails_loudly_when_every_contract_fails(flaky):
    with pytest.raises(RuntimeError, match="Nenhum contrato"):
        main.run_pipeline([{"id": "B", "texto": "FAIL"}])


def test_pipeline_requires_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(EnvironmentError):
        main.run_pipeline(SAMPLE_CONTRACTS)


def test_csv_keeps_portuguese_accents(tmp_path):
    path = tmp_path / "out" / "result.csv"
    main.save_results(pd.DataFrame([{"empresa_contratada": "QUÍMICA São João"}]), path)
    assert pd.read_csv(path, encoding="utf-8-sig")["empresa_contratada"][0] == "QUÍMICA São João"


def test_sample_contracts_are_well_formed():
    ids = [c["id"] for c in SAMPLE_CONTRACTS]
    assert len(ids) == len(set(ids)) and all(c["texto"].strip() for c in SAMPLE_CONTRACTS)
