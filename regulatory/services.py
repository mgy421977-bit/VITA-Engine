from __future__ import annotations
from datetime import date
import re
from regulatory.models import *

class RegulatoryIsolationError(PermissionError): pass

def _calculate_scope(rules, normalized, evaluation_date, product_description=None):
    active=[r for r in rules if r.effective_from<=evaluation_date and (not r.effective_to or evaluation_date<=r.effective_to)]
    candidates=[r for r in active if normalized.startswith(r.match_prefix or r.cn_code)]
    if not candidates: return ScopeDecision.NOT_LISTED,(), 'Katalogda geçerli kural yok; katalog eksikliği nedeniyle kesin dışlama yapılmadı.',False
    best_level=max(r.code_level for r in candidates); same=[r for r in candidates if r.code_level==best_level]
    if len({r.rule_type for r in same})>1: return ScopeDecision.AMBIGUOUS,tuple(r.scope_rule_id for r in same),'Çakışan geçerli kurallar.',False
    best=same[0]; ids=[r.scope_rule_id for r in same]
    descendants=[r for r in active if (r.match_prefix or r.cn_code).startswith(normalized) and (r.match_prefix or r.cn_code)!=normalized]
    conflicting=[r for r in descendants if r.rule_type != best.rule_type]
    if len(normalized)<8 and conflicting:
        ids.extend(r.scope_rule_id for r in conflicting)
        return ScopeDecision.AMBIGUOUS,tuple(ids),'Kısmi CN kodunun altında farklı hukuki kapsam kuralları bulunuyor.',False
    if best.description_condition and not product_description: return ScopeDecision.AMBIGUOUS,tuple(ids),'Ürün açıklaması kararı etkiliyor.',False
    decision=ScopeDecision.COVERED if best.rule_type in (RuleType.INCLUDE,RuleType.EX_ENTRY) else ScopeDecision.EXCLUDED
    return decision,tuple(ids),best.description,(decision is ScopeDecision.COVERED and best.threshold_exempt)

class RegulatoryRepository:
    def add_scope_rule(self, rule: CNScopeRule) -> None: raise NotImplementedError
    def list_scope_rules(self, tenant_id: str, regulation_version: str) -> list[CNScopeRule]: raise NotImplementedError
    def catalog_hash(self, tenant_id: str, regulation_version: str) -> str: raise NotImplementedError
    def save_scope_assessment(self, assessment: ScopeAssessment) -> None: raise NotImplementedError
    def get_scope_assessment(self, tenant_id: str, assessment_id: str) -> ScopeAssessment|None: raise NotImplementedError
    def save_importer(self, tenant_id: str, importer: ImporterIdentity) -> None: raise NotImplementedError
    def get_importer(self, tenant_id: str, importer_id: str) -> ImporterIdentity|None: raise NotImplementedError
    def save_representative(self, tenant_id: str, representative: CustomsRepresentative) -> None: raise NotImplementedError
    def get_representative(self, tenant_id: str, representative_id: str) -> CustomsRepresentative|None: raise NotImplementedError
    def add_import(self, tenant_id: str, item: ImportTransaction) -> None: raise NotImplementedError
    def list_imports(self, tenant_id: str, importer_id: str, year: int, regulation_version: str|None=None) -> list[ImportTransaction]: raise NotImplementedError
    def create_importer_year_dataset(self, dataset: ImporterYearDataset) -> ImporterYearDataset: raise NotImplementedError
    def get_importer_year_dataset(self, tenant_id: str, dataset_id: str) -> ImporterYearDataset|None: raise NotImplementedError
    def transition_importer_year_dataset(self, tenant_id: str, dataset_id: str, target_status: DatasetStatus) -> ImporterYearDataset: raise NotImplementedError

class InMemoryRegulatoryRepository(RegulatoryRepository):
    def __init__(self):
        self.rules={}; self.assessments={}; self.importers={}; self.representatives={}; self.imports={}; self.ruleset_locks=set()
    def add_scope_rule(self, rule):
        if (rule.tenant_id,rule.regulation_version) in self.ruleset_locks: raise ValueError('Kilitli regulation version değiştirilemez; yeni sürüm oluşturulmalı.')
        key=(rule.tenant_id,rule.regulation_version,rule.scope_rule_id)
        if any((r.tenant_id,r.regulation_version,r.scope_rule_id)==key for values in self.rules.values() for r in values): raise ValueError('Mükerrer regulatory kural kimliği.')
        self.rules.setdefault(rule.tenant_id,[]).append(rule)
    def list_scope_rules(self, tenant_id, regulation_version): return [r for r in self.rules.get(tenant_id,[]) if r.regulation_version==regulation_version and r.record_status=='active']
    def catalog_hash(self, tenant_id, regulation_version): return ruleset_catalog_hash(self.list_scope_rules(tenant_id,regulation_version))
    def save_scope_assessment(self, assessment):
        if assessment.assessment_id != assessment.identity(): raise ValueError('Scope assessment değiştirilemez veya geçersiz.')
        if assessment.fingerprint() != assessment.assessment_fingerprint: raise ValueError('Scope assessment fingerprint doğrulaması başarısız.')
        if assessment.decision is not ScopeDecision.INSUFFICIENT_CODE:
            decision,rule_ids,_,threshold_exempt=_calculate_scope(self.list_scope_rules(assessment.tenant_id,assessment.regulation_version),assessment.cn_code,assessment.evaluation_date,assessment.product_description)
            if decision != assessment.decision or rule_ids != assessment.matched_rule_ids or threshold_exempt != assessment.threshold_exempt: raise ValueError('Scope assessment aktif katalogdan türemiyor.')
        key=(assessment.tenant_id,assessment.assessment_id); existing=self.assessments.get(key)
        if existing is not None and existing != assessment: raise ValueError('Scope assessment geçmişi değiştirilemez.')
        self.assessments[key]=assessment; self.ruleset_locks.add((assessment.tenant_id,assessment.regulation_version))
    def get_scope_assessment(self, tenant_id, assessment_id): return self.assessments.get((tenant_id,assessment_id))
    def save_importer(self, tenant_id, importer): self.importers[(tenant_id,importer.importer_id)]=importer
    def get_importer(self, tenant_id, importer_id): return self.importers.get((tenant_id,importer_id))
    def save_representative(self, tenant_id, representative):
        if self.get_importer(tenant_id,representative.importer_id) is None: raise RegulatoryIsolationError('Temsil edilen ithalatçı tenant içinde bulunamadı.')
        self.representatives[(tenant_id,representative.representative_id)]=representative
    def get_representative(self, tenant_id, representative_id): return self.representatives.get((tenant_id,representative_id))
    def add_import(self, tenant_id, item):
        if self.get_importer(tenant_id,item.importer_id) is None: raise RegulatoryIsolationError('İthalatçı tenant içinde bulunamadı.')
        if item.representative_id and self.get_representative(tenant_id,item.representative_id) is None: raise RegulatoryIsolationError('Gümrük temsilcisi tenant içinde bulunamadı.')
        assessment=item.scope_assessment
        if assessment is None: raise ValueError('Import transaction doğrulanmış scope assessment gerektirir.')
        stored=self.get_scope_assessment(tenant_id,assessment.assessment_id)
        if stored is None or stored != assessment: raise ValueError('Scope assessment repository içinde doğrulanmamış.')
        if assessment.cn_code != normalize_cn_code(item.cn_code) or assessment.decision != item.scope_decision: raise ValueError('Transaction ve scope assessment uyuşmuyor.')
        if assessment.evaluation_date[:4] != str(item.calendar_year): raise ValueError('Transaction yılı ve scope değerlendirme tarihi uyuşmuyor.')
        self.imports.setdefault(tenant_id,[]).append(item)
    def list_imports(self, tenant_id, importer_id, year, regulation_version=None): return [x for x in self.imports.get(tenant_id,[]) if x.importer_id==importer_id and x.calendar_year==year]

class CNProductScopeService:
    def __init__(self, repository): self.repository=repository
    def assess(self, tenant_id, cn_code, evaluation_date, regulation_version, product_description=None):
        try:
            normalized=normalize_cn_code(cn_code)
            if not isinstance(evaluation_date,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',evaluation_date): raise ValueError('evaluation_date YYYY-MM-DD biçiminde olmalıdır.')
            date.fromisoformat(evaluation_date)
        except (TypeError,ValueError) as exc: return ScopeAssessment(tenant_id,'','2000-01-01',regulation_version,ScopeDecision.INSUFFICIENT_CODE,reason=str(exc))
        decision,ids,reason,threshold_exempt=_calculate_scope(self.repository.list_scope_rules(tenant_id,regulation_version),normalized,evaluation_date,product_description)
        result=ScopeAssessment(tenant_id,normalized,evaluation_date,regulation_version,decision,ids,reason=reason,product_description=product_description,threshold_exempt=threshold_exempt,catalog_hash=self.repository.catalog_hash(tenant_id,regulation_version)); self.repository.save_scope_assessment(result); return result

class EUImporterObligationService:
    THRESHOLD_TONNES=50.0
    def __init__(self, repository): self.repository=repository
    @staticmethod
    def _tonnes(item):
        unit=item.unit.strip().lower()
        if unit in ('t','tonne','tonnes'): return float(item.net_mass)
        if unit=='kg': return float(item.net_mass)/1000
        raise ValueError('Bilinmeyen kütle birimi.')
    def assess(self, tenant_id, importer_id, calendar_year, regulation_version):
        if self.repository.get_importer(tenant_id,importer_id) is None: return ImporterObligationAssessment(ObligationDecision.INSUFFICIENT_DATA,importer_id,calendar_year,None,missing_information=('importer_identity',),regulation_version=regulation_version,reason='İthalatçı kimliği bulunamadı.')
        items=self.repository.list_imports(tenant_id,importer_id,calendar_year)
        versions={x.scope_assessment.regulation_version for x in items if x.scope_assessment is not None}
        if any(version != regulation_version for version in versions): return ImporterObligationAssessment(ObligationDecision.INSUFFICIENT_DATA,importer_id,calendar_year,None,missing_information=('regulation_version',),regulation_version=regulation_version,reason='Aynı yıl içinde farklı mevzuat sürümleri bulundu; eşik hesabı güvenli biçimde birleştirilemedi.')
        uncertain=[x.transaction_id for x in items if x.scope_assessment is None or x.scope_assessment.decision in (ScopeDecision.AMBIGUOUS,ScopeDecision.INSUFFICIENT_CODE,ScopeDecision.NOT_LISTED)]
        if uncertain: return ImporterObligationAssessment(ObligationDecision.INSUFFICIENT_DATA,importer_id,calendar_year,None,missing_information=tuple(f'uncertain_scope:{x}' for x in uncertain),regulation_version=regulation_version,reason='Bazı ithalatların CN kapsamı kesin değil.')
        try: masses=[(x,self._tonnes(x)) for x in items]
        except ValueError as exc: return ImporterObligationAssessment(ObligationDecision.INSUFFICIENT_DATA,importer_id,calendar_year,None,missing_information=('mass_unit',),regulation_version=regulation_version,reason=str(exc))
        exempt_mass=sum(m for x,m in masses if x.scope_decision==ScopeDecision.COVERED and x.scope_assessment.threshold_exempt)
        total=sum(m for x,m in masses if x.scope_decision==ScopeDecision.COVERED and not x.scope_assessment.threshold_exempt)
        decision=ObligationDecision.ABOVE_THRESHOLD if total>self.THRESHOLD_TONNES else ObligationDecision.BELOW_THRESHOLD
        reason='Kümülatif doğrulanmış kapsam kararları ton cinsinden 50 ton eşiğiyle karşılaştırıldı.'
        obligation_continues = True if decision is ObligationDecision.ABOVE_THRESHOLD or exempt_mass > 0 else False
        if exempt_mass: reason += ' Elektrik/hidrojen ithalatı eşik dışında olsa da CBAM yükümlülüğü devam eder.'
        return ImporterObligationAssessment(decision,importer_id,calendar_year,total,reason=reason,regulation_version=regulation_version,threshold_exempt_mass=exempt_mass,obligation_continues=obligation_continues)
