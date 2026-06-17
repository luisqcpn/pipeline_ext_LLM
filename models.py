from enum import Enum
from pydantic import BaseModel, Field


class NivelRisco(str, Enum):
    ALTO = "ALTO"
    MEDIO = "MEDIO"
    BAIXO = "BAIXO"


class ContractAnalysis(BaseModel):
    empresa_contratada: str = Field(
        description="Nome da empresa contratada conforme consta no contrato"
    )
    valor_total: str = Field(
        description="Valor total do contrato, incluindo moeda e formatação original"
    )
    nivel_risco: NivelRisco = Field(
        description="Nível de risco geral do contrato: ALTO, MEDIO ou BAIXO"
    )
    clausulas_criticas: list[str] = Field(
        description="Lista de cláusulas críticas ou problemáticas identificadas no contrato"
    )
