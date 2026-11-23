"""Immutable calculation input snapshot contract."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from typing import Any


SNAPSHOT_SCHEMA_VERSION = "vita.cbam.input-snapshot.v1"


def _reject_invalid_json_number(value: str) -> None:
    raise ValueError(f"Geçersiz JSON sayısal değeri: {value}")


def _canonical_json(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("Snapshot içeriği yalnızca geçerli JSON değerleri içermelidir.") from exc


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
        if not calculation_run_id.strip() or not tenant_id.strip():
            raise ValueError("Snapshot için calculation_run_id ve tenant_id zorunludur.")
        versions = (rules_catalog_version, methodology_version, cn_catalog_version, factor_catalog_version)
        if any(not version.strip() for version in versions):
            raise ValueError("Snapshot katalog ve metodoloji sürümleri boş olamaz.")
        if not isinstance(content, dict):
            raise ValueError("Snapshot içeriği JSON nesnesi olmalıdır.")
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        envelope = {
            "schema_version": SNAPSHOT_SCHEMA_VERSION,
            "calculation_run_id": calculation_run_id,
            "tenant_id": tenant_id,
            "rules_catalog_version": rules_catalog_version,
            "methodology_version": methodology_version,
            "cn_catalog_version": cn_catalog_version,
            "factor_catalog_version": factor_catalog_version,
            "created_at": created_at,
            "content": content,
        }
        canonical = _canonical_json(envelope)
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
            created_at=created_at,
        )

    def _expected_envelope(self) -> dict[str, Any]:
        parsed = json.loads(self.content_json, parse_constant=_reject_invalid_json_number)
        if not isinstance(parsed, dict) or parsed.get("schema_version") != SNAPSHOT_SCHEMA_VERSION:
            raise ValueError("Snapshot canonical zarfı geçersiz.")
        return {
            "schema_version": SNAPSHOT_SCHEMA_VERSION,
            "calculation_run_id": self.calculation_run_id,
            "tenant_id": self.tenant_id,
            "rules_catalog_version": self.rules_catalog_version,
            "methodology_version": self.methodology_version,
            "cn_catalog_version": self.cn_catalog_version,
            "factor_catalog_version": self.factor_catalog_version,
            "created_at": self.created_at,
            "content": parsed.get("content"),
        }

    def verify_integrity(self) -> bool:
        try:
            expected = _canonical_json(self._expected_envelope())
        except (TypeError, ValueError, json.JSONDecodeError):
            return False
        actual_hash = hashlib.sha256(expected.encode("utf-8")).hexdigest()
        return expected == self.content_json and actual_hash == self.input_snapshot_hash

    def content(self) -> dict[str, Any]:
        if not self.verify_integrity():
            raise ValueError("Snapshot bütünlük doğrulaması başarısız; içerik okunamaz.")
        parsed = json.loads(self.content_json, parse_constant=_reject_invalid_json_number)
        if not isinstance(parsed, dict) or not isinstance(parsed.get("content"), dict):
            raise ValueError("Snapshot içeriği geçerli canonical zarf değil.")
        return parsed["content"]
