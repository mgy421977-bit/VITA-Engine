"""Immutable calculation input snapshot contract.

Persistence and calculation execution belong to a later slice. This model makes
that future contract explicit now: canonical content and catalog versions are
part of the immutable calculation input identity.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from typing import Any


@dataclass(frozen=True)
class InputSnapshot:
    calculation_run_id: str
    tenant_id: str
    content_json: str
    input_snapshot_hash: str
    rules_catalog_version: str
    methodology_version: str
    cn_catalog_version: str
    factor_catalog_version: str
    created_at: str

    @classmethod
    def create(
        cls,
        calculation_run_id: str,
        tenant_id: str,
        content: dict[str, Any],
        *,
        rules_catalog_version: str,
        methodology_version: str,
        cn_catalog_version: str,
        factor_catalog_version: str,
    ) -> "InputSnapshot":
        canonical = json.dumps(content, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return cls(
            calculation_run_id=calculation_run_id,
            tenant_id=tenant_id,
            content_json=canonical,
            input_snapshot_hash=digest,
            rules_catalog_version=rules_catalog_version,
            methodology_version=methodology_version,
            cn_catalog_version=cn_catalog_version,
            factor_catalog_version=factor_catalog_version,
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )

    def verify_integrity(self) -> bool:
        actual = hashlib.sha256(self.content_json.encode("utf-8")).hexdigest()
        return actual == self.input_snapshot_hash

    def content(self) -> dict[str, Any]:
        return json.loads(self.content_json)
