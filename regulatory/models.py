from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from enum import Enum
import hashlib, json, math, re

class ScopeDecision(str, Enum):
    COVERED='COVERED'; EXCLUDED='EXCLUDED'; NOT_LISTED='NOT_LISTED'; AMBIGUOUS='AMBIGUOUS'; INSUFFICIENT_CODE='INSUFFICIENT_CODE'
class RuleType(str, Enum): INCLUDE='INCLUDE'; EXCLUDE='EXCLUDE'; EX_ENTRY='EX_ENTRY'
class ImporterRole(str, Enum): IMPORTER='IMPORTER'
class ObligationDecision(str, Enum): ABOVE_THRESHOLD='ABOVE_THRESHOLD'; BELOW_THRESHOLD='BELOW_THRESHOLD'; INSUFFICIENT_DATA='INSUFFICIENT_DATA'
class DatasetStatus(str, Enum): DRAFT='DRAFT'; IN_PROGRESS='IN_PROGRESS'; RECONCILIATION_PENDING='RECONCILIATION_PENDING'; COMPLETE='COMPLETE'; REOPENED='REOPENED'

OFFICIAL_REGULATION_SOURCE='https://eur-lex.europa.eu/eli/reg/2023/956/2025-10-20/eng'
THRESHOLD_EXEMPT_CN={'27160000':'electricity','28041000':'hydrogen'}

_CN_RE = re.compile(r'^(\d{2})(?:([ .\-/])(\d{2})(?:\2(\d{2})(?:\2(\d{2}))?)?)?$')

def normalize_cn_code(value: str|None) -> str:
    if value is None: return ''
    if not isinstance(value, str) or not value.strip(): raise ValueError('CN kodu gerekli.')
    if value.isdigit():
        result=value
    else:
        match=_CN_RE.fullmatch(value)
        if not match: raise ValueError('CN ayraçları geçersiz veya hatalı dizilimde.')
        result=''.join(part for part in match.groups() if part and part.isdigit())
    if len(result) not in (2,4,6,8): raise ValueError('CN kodu 2/4/6/8 haneli olmalıdır.')
    return result

def _iso(value: str, label: str) -> None:
    if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',value):
        raise ValueError(f'{label} YYYY-MM-DD biçiminde olmalıdır.')
    try: date.fromisoformat(value)
    except ValueError as exc: raise ValueError(f'{label} geçerli ISO tarih olmalıdır.') from exc

@dataclass(frozen=True)
class CNScopeRule:
    tenant_id: str; scope_rule_id: str; regulation_id: str; regulation_version: str; sector: str; cn_code: str; code_level: int
    description: str; rule_type: RuleType; description_condition: str|None; greenhouse_gases: tuple[str,...]
    effective_from: str; effective_to: str|None; source_title: str; source_url: str; source_article_or_annex: str
    publication_date: str; retrieved_at: str; record_status: str='active'; match_prefix: str|None=None; threshold_exempt: bool=False
    def __post_init__(self):
        if not isinstance(self.rule_type,RuleType): raise ValueError('rule_type geçersiz.')
        if not isinstance(self.threshold_exempt,bool): raise ValueError('threshold_exempt boolean olmalıdır.')
        if self.threshold_exempt and (self.cn_code not in THRESHOLD_EXEMPT_CN or self.sector != THRESHOLD_EXEMPT_CN[self.cn_code] or self.source_url != OFFICIAL_REGULATION_SOURCE or 'Annex I' not in self.source_article_or_annex): raise ValueError('Threshold exemption yalnızca yetkili elektrik/hidrojen CN kuralları için geçerlidir.')
        if len(self.cn_code)!=self.code_level or self.code_level not in (2,4,6,8) or not self.cn_code.isdigit(): raise ValueError('CN kural kodu 2/4/6/8 haneli olmalıdır.')
        _iso(self.effective_from,'effective_from'); _iso(self.publication_date,'publication_date'); _iso(self.retrieved_at,'retrieved_at')
        if self.effective_to: _iso(self.effective_to,'effective_to')
        if self.effective_to and self.effective_to < self.effective_from: raise ValueError('Geçersiz yürürlük aralığı.')
        if self.match_prefix is not None and (not self.match_prefix.isdigit() or not self.match_prefix.startswith(self.cn_code)): raise ValueError('Geçersiz kural eşleşme öneki.')

def ruleset_catalog_hash(rules: tuple[CNScopeRule,...]|list[CNScopeRule]) -> str:
    rows=[{
        'tenant_id':r.tenant_id,'scope_rule_id':r.scope_rule_id,'regulation_id':r.regulation_id,
        'regulation_version':r.regulation_version,'sector':r.sector,'cn_code':r.cn_code,
        'code_level':r.code_level,'description':r.description,'rule_type':r.rule_type.value,
        'description_condition':r.description_condition,'greenhouse_gases':list(r.greenhouse_gases),
        'effective_from':r.effective_from,'effective_to':r.effective_to,'source_title':r.source_title,
        'source_url':r.source_url,'source_article_or_annex':r.source_article_or_annex,
        'publication_date':r.publication_date,'retrieved_at':r.retrieved_at,
        'record_status':r.record_status,'match_prefix':r.match_prefix,'threshold_exempt':r.threshold_exempt,
    } for r in sorted(rules,key=lambda x:(x.scope_rule_id,x.cn_code,x.code_level))]
    canonical=json.dumps(rows,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

@dataclass(frozen=True)
class ImporterIdentity:
    importer_id: str; legal_name: str; eu_country: str; role: ImporterRole=ImporterRole.IMPORTER
    def __post_init__(self):
        if not all(isinstance(v,str) and v.strip() for v in (self.importer_id,self.legal_name,self.eu_country)): raise ValueError('İthalatçı kimliği eksik.')
        if not isinstance(self.role,ImporterRole) or self.role is not ImporterRole.IMPORTER: raise ValueError('ImporterIdentity yalnızca gerçek importer rolünü taşıyabilir.')

@dataclass(frozen=True)
class CustomsRepresentative:
    representative_id: str; legal_name: str; eu_country: str; importer_id: str
    def __post_init__(self):
        if not all(isinstance(v,str) and v.strip() for v in (self.representative_id,self.legal_name,self.eu_country,self.importer_id)): raise ValueError('Gümrük temsilcisi alanları geçersiz.')

@dataclass(frozen=True)
class ImporterYearDataset:
    dataset_id: str; tenant_id: str; importer_id: str; calendar_year: int; status: DatasetStatus=DatasetStatus.DRAFT
    created_at: str=''; updated_at: str=''; revision: int=1; regulation_version: str|None=None
    def __post_init__(self):
        if not all(isinstance(v,str) and v.strip() for v in (self.dataset_id,self.tenant_id,self.importer_id)):
            raise ValueError('Importer year dataset kimlik alanları gerekli.')
        if isinstance(self.calendar_year,bool) or not isinstance(self.calendar_year,int) or not 2000 <= self.calendar_year <= 9999:
            raise ValueError('Dataset takvim yılı geçersiz.')
        if not isinstance(self.status,DatasetStatus): raise ValueError('Dataset status geçersiz.')
        if isinstance(self.revision,bool) or not isinstance(self.revision,int) or self.revision < 1:
            raise ValueError('Dataset revision pozitif tam sayı olmalıdır.')

@dataclass(frozen=True)
class ScopeAssessment:
    tenant_id: str; cn_code: str; evaluation_date: str; regulation_version: str; decision: ScopeDecision
    matched_rule_ids: tuple[str,...]=(); missing_information: tuple[str,...]=(); reason: str=''; assessment_id: str=''; assessment_fingerprint: str=''; product_description: str|None=None; threshold_exempt: bool=False; catalog_hash: str=''
    def __post_init__(self):
        if not isinstance(self.decision,ScopeDecision): raise ValueError('Scope kararı geçersiz.')
        if self.product_description is not None and (not isinstance(self.product_description,str) or not self.product_description.strip()): raise ValueError('product_description geçersiz.')
        if not isinstance(self.threshold_exempt,bool): raise ValueError('threshold_exempt boolean olmalıdır.')
        _iso(self.evaluation_date,'evaluation_date')
        if self.decision is ScopeDecision.INSUFFICIENT_CODE and self.cn_code == '': normalized=''
        else: normalized=normalize_cn_code(self.cn_code)
        if normalized != self.cn_code: raise ValueError('ScopeAssessment CN kodu normalize edilmiş olmalıdır.')
        if not self.assessment_id: object.__setattr__(self,'assessment_id',self.identity())
        if self.assessment_id != self.identity(): raise ValueError('Scope assessment kimliği geçersiz.')
        if not self.assessment_fingerprint: object.__setattr__(self,'assessment_fingerprint',self.fingerprint())
    def identity(self) -> str:
        raw='|'.join((self.tenant_id,self.cn_code,self.evaluation_date,self.regulation_version,self.product_description or ''))
        return hashlib.sha256(raw.encode()).hexdigest()
    def fingerprint(self) -> str:
        raw='|'.join((self.tenant_id,self.cn_code,self.evaluation_date,self.regulation_version,self.decision.value,','.join(self.matched_rule_ids),self.product_description or '',str(self.threshold_exempt)))
        return hashlib.sha256(raw.encode()).hexdigest()

@dataclass(frozen=True)
class ImportTransaction:
    transaction_id: str; importer_id: str; calendar_year: int; cn_code: str; net_mass: float; unit: str; scope_decision: ScopeDecision; sector: str; representative_id: str|None=None; scope_assessment: ScopeAssessment|None=None
    def __post_init__(self):
        if isinstance(self.net_mass,bool) or not isinstance(self.net_mass,(int,float)) or not math.isfinite(self.net_mass) or self.net_mass < 0: raise ValueError('Net kütle sonlu ve negatif olmayan sayı olmalıdır.')
        if not isinstance(self.calendar_year,int) or isinstance(self.calendar_year,bool) or not 2000 <= self.calendar_year <= 9999: raise ValueError('Takvim yılı geçersiz.')
        normalize_cn_code(self.cn_code)
        if not isinstance(self.unit,str) or not self.unit.strip(): raise ValueError('Kütle birimi gerekli.')
        if not isinstance(self.scope_decision,ScopeDecision): raise ValueError('Scope kararı geçersiz.')

@dataclass(frozen=True)
class ImporterObligationAssessment:
    decision: ObligationDecision; importer_id: str; calendar_year: int; cumulative_mass: float|None; threshold_tonnes: float=50.0
    missing_information: tuple[str,...]=(); reason: str=''; regulation_version: str=''; threshold_exempt_mass: float=0.0; obligation_continues: bool|None=None
