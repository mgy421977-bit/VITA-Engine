from integrations.anne_price_intelligence import (
    AnnePriceResearchResponse,
    VitaPriceIntelligenceAdapter,
    VitaPriceResearchRequest,
)


class FakeAnneClient:
    def __init__(self, response):
        self.response = response
        self.received = None

    def research(self, request):
        self.received = request
        return self.response


def test_adapter_preserves_vita_product_identity():
    response = AnnePriceResearchResponse(
        status="REVIEW_REQUIRED",
        factual_status="UNVERIFIED",
        evidence_status="candidate",
        verification_status="UNVERIFIED",
    )
    client = FakeAnneClient(response)
    adapter = VitaPriceIntelligenceAdapter(client)

    result = adapter.research(
        VitaPriceResearchRequest(
            item="100 kW inverter",
            product_code="INV-HUA-100-M2",
            brand="Huawei",
            model="SUN2000-100KTL-M2",
            required_spec="100 kW, 3-phase",
        )
    )

    assert result is response
    assert client.received.product_code == "INV-HUA-100-M2"
    assert client.received.brand == "Huawei"
    assert client.received.model == "SUN2000-100KTL-M2"


def test_unverified_result_cannot_enter_automated_bom_flow():
    response = AnnePriceResearchResponse(
        status="REVIEW_REQUIRED",
        factual_status="VERIFIED",
        evidence_status="available",
        verification_status="VERIFIED",
        sources=("https://example.com/price",),
        requires_human=True,
    )
    assert not VitaPriceIntelligenceAdapter.can_apply_to_bom(response)


def test_verified_source_backed_result_can_enter_automated_bom_flow():
    response = AnnePriceResearchResponse(
        status="VERIFIED",
        factual_status="VERIFIED",
        evidence_status="available",
        verification_status="VERIFIED",
        sources=("https://example.com/price",),
        requires_human=False,
    )
    assert VitaPriceIntelligenceAdapter.can_apply_to_bom(response)


def test_rejected_overall_status_cannot_enter_automated_bom_flow():
    response = AnnePriceResearchResponse(
        status="REJECTED",
        factual_status="VERIFIED",
        evidence_status="available",
        verification_status="VERIFIED",
        sources=("https://example.com/price",),
        requires_human=False,
    )
    assert not VitaPriceIntelligenceAdapter.can_apply_to_bom(response)


def test_request_validation_rejects_empty_item():
    client = FakeAnneClient(None)
    adapter = VitaPriceIntelligenceAdapter(client)

    try:
        adapter.research(VitaPriceResearchRequest(item=""))
    except ValueError as exc:
        assert str(exc) == "item is required"
    else:
        raise AssertionError("expected ValueError")
