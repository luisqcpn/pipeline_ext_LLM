import logging
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from analyzer import ContractAnalyzer
from sample_contracts import SAMPLE_CONTRACTS

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("pipeline.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

OUTPUT_CSV = Path("output/analise_contratos.csv")


def run_pipeline(contracts: list[dict]) -> pd.DataFrame:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError("Variável de ambiente GEMINI_API_KEY não definida.")

    analyzer = ContractAnalyzer(api_key=api_key)

    results = []
    failed = []

    for contract in contracts:
        contract_id = contract["id"]
        try:
            row = analyzer.analyze(contract_id, contract["texto"])
            results.append(row)
        except Exception as exc:
            logger.warning("Contrato %s ignorado após falha: %s", contract_id, exc)
            failed.append(contract_id)

    if failed:
        logger.warning("Contratos com falha (%d): %s", len(failed), ", ".join(failed))

    if not results:
        raise RuntimeError("Nenhum contrato foi processado com sucesso.")

    df = pd.DataFrame(results)

    # Garante a ordem das colunas
    column_order = [
        "id_contrato",
        "empresa_contratada",
        "valor_total",
        "nivel_risco",
        "clausulas_criticas",
    ]
    df = df[column_order]

    return df


def save_results(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")
    logger.info("Resultado salvo em %s (%d registros)", path, len(df))


def main() -> None:
    logger.info("=== Pipeline de Análise de Contratos iniciado ===")
    logger.info("Total de contratos na fila: %d", len(SAMPLE_CONTRACTS))

    try:
        df = run_pipeline(SAMPLE_CONTRACTS)
        save_results(df, OUTPUT_CSV)

        logger.info("=== Pipeline concluído com sucesso ===")
        print("\n--- Prévia dos resultados ---")
        print(df.to_string(index=False))

    except EnvironmentError as exc:
        logger.critical("Erro de configuração: %s", exc)
        sys.exit(1)
    except RuntimeError as exc:
        logger.critical("Pipeline falhou: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
