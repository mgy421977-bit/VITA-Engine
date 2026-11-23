"""VITA Engine boundary for ANNE price intelligence.

VITA owns engineering/product identity. ANNE owns web research, evidence
handling and verification. This adapter only translates the two contracts;
it never invents or writes a commercial price.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class VitaPriceResearchRequest:
    item: str
    product_code: str = ""
    brand: str = ""
    model: str = ""
    required_spec: str = ""
    market: str = "Türkiye"
    currency: str = "TRY"
    unit: str = "adet"
    max_searches: int = 5

    def validate(self) -> None:
        if not self.item.strip():
            raise ValueError("item is required")
        if not self.market.strip() or not self.currency.strip() or not self.unit.strip():
            raise ValueError("market, currency and unit are required")
        if self.max_searches < 1:
            raise ValueError("max_searches must be positive")


@dataclass(frozen=True)
class AnnePriceResearchRequest:
    item: str
    product_code: str = ""
    brand: str = ""
    model: str = ""
    required_spec: str = ""
    market: str = "Türkiye"
    currency: str = "TRY"
    unit: str = "adet"
    max_searches: int = 5


@dataclass(frozen=True)
class AnnePriceResearchResponse:
    status: str
    factual_status: str
    evidence_status: str
    verification_status: str
    sources: tuple[str, ...] = ()
    reason: str = ""
    observations: tuple[dict[str, Any], ...] = ()
    requires_human: bool = True


class AnnePriceResearchClient(Protocol):
    """Runtime boundary implemented by an ANNE API/process client."""

    def research(
        self, request: AnnePriceResearchRequest
    ) -> AnnePriceResearchResponse:
        ...


class VitaPriceIntelligenceAdapter:
    """Translate VITA catalog/BOM needs into ANNE's price-research contract."""

    def __init__(self, client: AnnePriceResearchClient) -> None:
        self.client = client

    @staticmethod
    def to_anne_request(request: VitaPriceResearchRequest) -> AnnePriceResearchRequest:
        request.validate()
        return AnnePriceResearchRequest(
            item=request.item.strip(),
            product_code=request.product_code.strip(),
            brand=request.brand.strip(),
            model=request.model.strip(),
            required_spec=request.required_spec.strip(),
            market=request.market.strip(),
            currency=request.currency.strip(),
            unit=request.unit.strip(),
            max_searches=request.max_searches,
        )

    def research(self, request: VitaPriceResearchRequest) -> AnnePriceResearchResponse:
        return self.client.research(self.to_anne_request(request))

    @staticmethod
    def can_apply_to_bom(response: AnnePriceResearchResponse) -> bool:
        """Only an ANNE-verified, source-backed result can enter automated BOM flow."""
        return (
            response.status.upper() == "VERIFIED"
            and response.factual_status.upper() == "VERIFIED"
            and response.verification_status.upper() == "VERIFIED"
            and response.evidence_status.lower() in {"available", "verified"}
            and bool(response.sources)
            and not response.requires_human
        )
