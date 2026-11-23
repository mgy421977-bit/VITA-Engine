from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
import math

class ScopeDecision(str, Enum):
    COVERED='COVERED'; EXCLUDED='EXCLUDED'; NOT_LISTED='NOT_LISTED'; AMBIGUOUS='AMBIGUOUS'; INSUFFICIENT_CODE='INSUFFICIENT_CODE'
class RuleType(str, Enum): INCLUDE='INCLUDE'; EXCLUDE='EXCLUDE'; EX_ENTRY='EX_ENTRY'
class ImporterRole(str, Enum): IMPORTER='IMPORTER'; INDIRECT_CUSTOMS_REPRESENTATIVE='INDIRECT_CUSTOMS_REPRESENTATIVE'
class ObligationDecision(str, Enum): ABOVE_THRESHOLD='ABOVE_THRESHOLD'; BELOW_THRESHOLD='BELOW_THRESHOLD'; INSUFFICIENT_DATA='INSUFFICIENT_DATA'

@dataclass(frozen=True)
class CNScopeRule:
    tenant_id: str; scope_rule_id: str; regulation_id: str; regulation_version: str; sector: str; cn_code: str; code_level: int
    description: str; rule_type: RuleType; description_condition: str|None; greenhouse_gases: tuple[str,...]
    effective_from: str; effective_to: str|None; source_title: str; source_url: str; source_article_or_annex: str
    publication_date: str; retrieved_at: str; record_status: str='active'
    def __post_init__(self):
        if self.code_level not in (2,4,6,8) or len(self.cn_code)!=self.code_level or not self.cn_code.isdigit(): raise ValueError('CN kodu 2/4/6/8 haneli sayısal olmalıdır.')
        if date.fromisoformat(self.effective_to) < date.fromisoformat(self.effective_from) if self.effective_to else False: raise ValueError('Geçersiz yürürlük aralığı.')

@dataclass(frozen=True)
class ImporterIdentity:
    importer_id: str; legal_name: str; eu_country: str; role: ImporterRole
    def __post_init__(self):
        if not all(v.strip() for v in (self.importer_id,self.legal_name,self.eu_country)): raise ValueError('İthalatçı kimliği eksik.')

@dataclass(frozen=True)
class ImportTransaction:
    transaction_id: str; importer_id: str; calendar_year: int; cn_code: str; net_mass: float; unit: str; scope_decision: ScopeDecision; sector: str
    def __post_init__(self):
        if isinstance(self.net_mass,bool) or not isinstance(self.net_mass,(int,float)) or not math.isfinite(self.net_mass) or self.net_mass < 0: raise ValueError('Net kütle sonlu ve negatif olmayan sayı olmalıdır.')
        if len(str(self.calendar_year))!=4: raise ValueError('Takvim yılı geçersiz.')
        if not self.cn_code.isdigit() or len(self.cn_code) not in (2,4,6,8): raise ValueError('Geçersiz CN kodu.')

@dataclass(frozen=True)
class ScopeAssessment:
    decision: ScopeDecision; cn_code: str; regulation_version: str; matched_rule_ids: tuple[str,...]=(); missing_information: tuple[str,...]=(); reason: str=''

@dataclass(frozen=True)
class ImporterObligationAssessment:
    decision: ObligationDecision; importer_id: str; calendar_year: int; cumulative_mass: float|None; threshold_tonnes: float=50.0
    missing_information: tuple[str,...]=(); reason: str=''; regulation_version: str=''
