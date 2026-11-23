from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from enum import Enum
import math, re

class ScopeDecision(str, Enum):
    COVERED='COVERED'; EXCLUDED='EXCLUDED'; NOT_LISTED='NOT_LISTED'; AMBIGUOUS='AMBIGUOUS'; INSUFFICIENT_CODE='INSUFFICIENT_CODE'
class RuleType(str, Enum): INCLUDE='INCLUDE'; EXCLUDE='EXCLUDE'; EX_ENTRY='EX_ENTRY'
class ImporterRole(str, Enum): IMPORTER='IMPORTER'; INDIRECT_CUSTOMS_REPRESENTATIVE='INDIRECT_CUSTOMS_REPRESENTATIVE'
class ObligationDecision(str, Enum): ABOVE_THRESHOLD='ABOVE_THRESHOLD'; BELOW_THRESHOLD='BELOW_THRESHOLD'; INSUFFICIENT_DATA='INSUFFICIENT_DATA'

def normalize_cn_code(value: str|None) -> str:
    if value is None: return ''
    if not isinstance(value,str) or not value.strip() or not re.fullmatch(r'[0-9][0-9 .\-/]*',value): raise ValueError('CN kodu yalnızca rakam ve tanımlı ayraçları içerebilir.')
    result=re.sub(r'[ .\-/]','',value)
    if len(result) not in (2,4,6,8): raise ValueError('CN kodu 2/4/6/8 haneli olmalıdır.')
    return result

def _iso(value: str, label: str) -> None:
    try: date.fromisoformat(value)
    except (TypeError,ValueError) as exc: raise ValueError(f'{label} geçerli ISO tarih olmalıdır.') from exc

@dataclass(frozen=True)
class CNScopeRule:
    tenant_id: str; scope_rule_id: str; regulation_id: str; regulation_version: str; sector: str; cn_code: str; code_level: int
    description: str; rule_type: RuleType; description_condition: str|None; greenhouse_gases: tuple[str,...]
    effective_from: str; effective_to: str|None; source_title: str; source_url: str; source_article_or_annex: str
    publication_date: str; retrieved_at: str; record_status: str='active'; match_prefix: str|None=None
    def __post_init__(self):
        if len(self.cn_code)!=self.code_level or self.code_level not in (2,4,6,8) or not self.cn_code.isdigit(): raise ValueError('CN kural kodu 2/4/6/8 haneli olmalıdır.')
        _iso(self.effective_from,'effective_from'); _iso(self.publication_date,'publication_date'); _iso(self.retrieved_at,'retrieved_at')
        if self.effective_to: _iso(self.effective_to,'effective_to');
        if self.effective_to and self.effective_to < self.effective_from: raise ValueError('Geçersiz yürürlük aralığı.')
        if self.match_prefix is not None and (not self.match_prefix.isdigit() or not self.match_prefix.startswith(self.cn_code)):
            raise ValueError('Geçersiz kural eşleşme öneki.')

@dataclass(frozen=True)
class ImporterIdentity:
    importer_id: str; legal_name: str; eu_country: str; role: ImporterRole=ImporterRole.IMPORTER
    def __post_init__(self):
        if not all(isinstance(v,str) and v.strip() for v in (self.importer_id,self.legal_name,self.eu_country)): raise ValueError('İthalatçı kimliği eksik.')

@dataclass(frozen=True)
class CustomsRepresentative:
    representative_id: str; legal_name: str; eu_country: str; importer_id: str
    def __post_init__(self):
        if not all(v.strip() for v in (self.representative_id,self.legal_name,self.eu_country,self.importer_id)): raise ValueError('Gümrük temsilcisi ilişkisi eksik.')

@dataclass(frozen=True)
class ImportTransaction:
    transaction_id: str; importer_id: str; calendar_year: int; cn_code: str; net_mass: float; unit: str; scope_decision: ScopeDecision; sector: str; representative_id: str|None=None
    def __post_init__(self):
        if isinstance(self.net_mass,bool) or not isinstance(self.net_mass,(int,float)) or not math.isfinite(self.net_mass) or self.net_mass < 0: raise ValueError('Net kütle sonlu ve negatif olmayan sayı olmalıdır.')
        if not isinstance(self.calendar_year,int) or isinstance(self.calendar_year,bool) or not 2000 <= self.calendar_year <= 9999: raise ValueError('Takvim yılı geçersiz.')
        normalize_cn_code(self.cn_code)
        if not isinstance(self.unit,str) or not self.unit.strip(): raise ValueError('Kütle birimi gerekli.')

@dataclass(frozen=True)
class ScopeAssessment:
    decision: ScopeDecision; cn_code: str; regulation_version: str; matched_rule_ids: tuple[str,...]=(); missing_information: tuple[str,...]=(); reason: str=''
@dataclass(frozen=True)
class ImporterObligationAssessment:
    decision: ObligationDecision; importer_id: str; calendar_year: int; cumulative_mass: float|None; threshold_tonnes: float=50.0
    missing_information: tuple[str,...]=(); reason: str=''; regulation_version: str=''
