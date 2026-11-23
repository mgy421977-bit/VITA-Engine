from __future__ import annotations
from datetime import date
from regulatory.models import *

class RegulatoryIsolationError(PermissionError): pass
class RegulatoryRepository:
    def add_scope_rule(self, rule: CNScopeRule) -> None: raise NotImplementedError
    def list_scope_rules(self, tenant_id: str, regulation_version: str) -> list[CNScopeRule]: raise NotImplementedError
    def save_importer(self, tenant_id: str, importer: ImporterIdentity) -> None: raise NotImplementedError
    def get_importer(self, tenant_id: str, importer_id: str) -> ImporterIdentity|None: raise NotImplementedError
    def save_representative(self, tenant_id: str, representative: CustomsRepresentative) -> None: raise NotImplementedError
    def get_representative(self, tenant_id: str, representative_id: str) -> CustomsRepresentative|None: raise NotImplementedError
    def add_import(self, tenant_id: str, item: ImportTransaction) -> None: raise NotImplementedError
    def list_imports(self, tenant_id: str, importer_id: str, year: int) -> list[ImportTransaction]: raise NotImplementedError

class InMemoryRegulatoryRepository(RegulatoryRepository):
    def __init__(self): self.rules={}; self.importers={}; self.representatives={}; self.imports={}
    def add_scope_rule(self, rule):
        key=(rule.tenant_id,rule.regulation_version,rule.scope_rule_id)
        if any((r.tenant_id,r.regulation_version,r.scope_rule_id)==key for values in self.rules.values() for r in values): raise ValueError('Mükerrer regulatory kural kimliği.')
        self.rules.setdefault(rule.tenant_id,[]).append(rule)
    def list_scope_rules(self, tenant_id, regulation_version): return [r for r in self.rules.get(tenant_id,[]) if r.regulation_version==regulation_version and r.record_status=='active']
    def save_importer(self, tenant_id, importer): self.importers[(tenant_id,importer.importer_id)]=importer
    def get_importer(self, tenant_id, importer_id): return self.importers.get((tenant_id,importer_id))
    def save_representative(self, tenant_id, representative):
        if self.get_importer(tenant_id,representative.importer_id) is None: raise RegulatoryIsolationError('Temsil edilen ithalatçı tenant içinde bulunamadı.')
        self.representatives[(tenant_id,representative.representative_id)]=representative
    def get_representative(self, tenant_id, representative_id): return self.representatives.get((tenant_id,representative_id))
    def add_import(self, tenant_id, item):
        if self.get_importer(tenant_id,item.importer_id) is None: raise RegulatoryIsolationError('İthalatçı tenant içinde bulunamadı.')
        if item.representative_id and self.get_representative(tenant_id,item.representative_id) is None: raise RegulatoryIsolationError('Gümrük temsilcisi tenant içinde bulunamadı.')
        self.imports.setdefault(tenant_id,[]).append(item)
    def list_imports(self, tenant_id, importer_id, year): return [x for x in self.imports.get(tenant_id,[]) if x.importer_id==importer_id and x.calendar_year==year]

class CNProductScopeService:
    def __init__(self, repository): self.repository=repository
    def assess(self, tenant_id, cn_code, evaluation_date, regulation_version, product_description=None):
        try: normalized=normalize_cn_code(cn_code); date.fromisoformat(evaluation_date)
        except ValueError as exc: return ScopeAssessment(ScopeDecision.INSUFFICIENT_CODE,'' if not cn_code else str(cn_code),regulation_version,reason=str(exc))
        if not normalized: return ScopeAssessment(ScopeDecision.INSUFFICIENT_CODE,normalized,regulation_version,reason='CN kodu gerekli.')
        candidates=[r for r in self.repository.list_scope_rules(tenant_id,regulation_version) if normalized.startswith(r.match_prefix or r.cn_code) and r.effective_from<=evaluation_date and (not r.effective_to or evaluation_date<=r.effective_to)]
        if not candidates: return ScopeAssessment(ScopeDecision.NOT_LISTED,normalized,regulation_version,reason='Katalogda geçerli kural yok; katalog eksikliği nedeniyle kesin dışlama yapılmadı.')
        best_level=max(r.code_level for r in candidates); same=[r for r in candidates if r.code_level==best_level]
        if len({r.rule_type for r in same})>1: return ScopeAssessment(ScopeDecision.AMBIGUOUS,normalized,regulation_version,tuple(r.scope_rule_id for r in same),reason='Çakışan geçerli kurallar.')
        best=same[0]
        if best.description_condition and not product_description: return ScopeAssessment(ScopeDecision.AMBIGUOUS,normalized,regulation_version,(best.scope_rule_id,),('product_description',),'Ürün açıklaması kararı etkiliyor.')
        return ScopeAssessment(ScopeDecision.COVERED if best.rule_type in (RuleType.INCLUDE,RuleType.EX_ENTRY) else ScopeDecision.EXCLUDED,normalized,regulation_version,(best.scope_rule_id,),reason=best.description)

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
        uncertain=[x.transaction_id for x in items if x.scope_decision in (ScopeDecision.AMBIGUOUS,ScopeDecision.INSUFFICIENT_CODE,ScopeDecision.NOT_LISTED)]
        if uncertain: return ImporterObligationAssessment(ObligationDecision.INSUFFICIENT_DATA,importer_id,calendar_year,None,missing_information=tuple(f'uncertain_scope:{x}' for x in uncertain),regulation_version=regulation_version,reason='Bazı ithalatların CN kapsamı kesin değil.')
        try: masses=[(x,self._tonnes(x)) for x in items]
        except ValueError as exc: return ImporterObligationAssessment(ObligationDecision.INSUFFICIENT_DATA,importer_id,calendar_year,None,missing_information=('mass_unit',),regulation_version=regulation_version,reason=str(exc))
        total=sum(m for x,m in masses if x.scope_decision==ScopeDecision.COVERED and x.sector.lower() not in ('electricity','hydrogen'))
        decision=ObligationDecision.ABOVE_THRESHOLD if total>50 else ObligationDecision.BELOW_THRESHOLD
        return ImporterObligationAssessment(decision,importer_id,calendar_year,total,reason='Kümülatif ithalatçı/yıl net kütlesi ton cinsinden 50 ton eşiğiyle karşılaştırıldı.',regulation_version=regulation_version)
