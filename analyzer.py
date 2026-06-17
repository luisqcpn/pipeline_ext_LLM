import logging
from google import genai
from google.genai import types

from models import ContractAnalysis

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Você é um especialista em análise jurídica de contratos empresariais brasileiros.
Analise o texto do contrato fornecido e extraia as informações solicitadas com precisão.

Para o campo nivel_risco, use os seguintes critérios:
- ALTO: Cláusulas abusivas, responsabilidade ilimitada, multas excessivas (>20%), exclusividade severa, ausência de proteções básicas
- MEDIO: Algumas cláusulas desfavoráveis, riscos moderados, proteções parciais
- BAIXO: Contrato equilibrado, cláusulas padrão, riscos controlados e proteções adequadas

Para clausulas_criticas, liste apenas cláusulas que representem risco real ou atenção especial para o contratante."""


class ContractAnalyzer:
    def __init__(self, api_key: str, model: str = "gemini-2.5-flash"):
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=ContractAnalysis,
        )
        logger.info("ContractAnalyzer inicializado com modelo %s", self.model)

    def analyze(self, contract_id: str, contract_text: str) -> dict:
        """Analisa um contrato e retorna os campos estruturados como dicionário."""
        logger.info("Iniciando análise do contrato %s", contract_id)

        prompt = f"Analise o seguinte contrato e extraia as informações solicitadas:\n\n{contract_text}"

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=self.config,
            )

            # O SDK já valida e retorna o objeto Pydantic quando response_schema é fornecido
            result: ContractAnalysis = response.parsed

            if result is None:
                raise ValueError(f"Resposta sem conteúdo estruturado para contrato {contract_id}")

            logger.info(
                "Contrato %s analisado | Empresa: %s | Risco: %s | Cláusulas críticas: %d",
                contract_id,
                result.empresa_contratada,
                result.nivel_risco.value,
                len(result.clausulas_criticas),
            )

            return {
                "id_contrato": contract_id,
                **result.model_dump(),
                "nivel_risco": result.nivel_risco.value,
                "clausulas_criticas": "; ".join(result.clausulas_criticas),
            }

        except Exception as exc:
            logger.error("Falha ao analisar contrato %s: %s", contract_id, exc, exc_info=True)
            raise
