from __future__ import annotations
from datetime import date
from dataclasses import dataclass
from regulatory.models import *

class RegulatoryIsolationError(PermissionError): pass

class RegulatoryRepository:
    def add_scope_rule(self, rule: CNScopeRule) -> None: raise NotImplementedError
    def list_scope_rules(self, tenant_id: str, regulation_version: str) -> list[CNScopeRule]: raise NotImplementedError
    def save_importer(self, tenant_id: str, importer: ImporterIdentity) -> None: raise NotImplementedError
    def get_importer(self, tenant_id: str, importer_id: str) -> ImporterIdentity|None: raise NotImplementedError
    def add_import(self, tenant_id: str, item: ImportTransaction) -> None: raise NotImplementedError
    def list_imports(self, tenant_id: str, importer_id: str, year: int) -> list[ImportTransaction]: raise NotImplementedError

class InMemoryRegulatoryRepository(RegulatoryRepository):
    def __init__(self): self.rules: dict[str,list[CNScopeRule]]={}; self.importers={}; self.imports: dict[str,list[ImportTransaction]]={}
    def add_scope_rule(self, rule): self.rules.setdefault(rule.tenant_id,[]).append(rule)
    def list_scope_rules(self, tenant_id, regulation_version): return [r for r in self.rules.get(tenant_id,[]) if r.regulation_version==regulation_version]
    def save_importer(self, tenant_id, importer): self.importers[(tenant_id,importer.importer_id)]=importer
    def get_importer(self, tenant_id, importer_id): return self.importers.get((tenant_id,importer_id))
    def add_import(self, tenant_id, item):
        if self.get_importer(tenant_id,item.importer_id) is None: raise RegulatoryIsolationError('İthalatçı tenant içinde bulunamadı.')
        self.imports.setdefault(tenant_id,[]).append(item)
    def list_imports(self, tenant_id, importer_id, year): return [x for x in self.imports.get(tenant_id,[]) if x.importer_id==importer_id and x.calendar_year==year]

class CNProductScopeService:
    def __init__(self, repository: RegulatoryRepository): self.repository=repository
    def assess(self, tenant_id: str, cn_code: str|None, evaluation_date: str, regulation_version: str, product_description: str|None=None) -> ScopeAssessment:
        normalized=''.join(ch for ch in (cn_code or '') if ch.isdigit())
        if not normalized: return ScopeAssessment(ScopeDecision.INSUFFICIENT_CODE,'',regulation_version,reason='CN kodu gerekli.')
        if len(normalized) not in (2,4,6,8): return ScopeAssessment(ScopeDecision.INSUFFICIENT_CODE,normalized,regulation_version,reason='CN kodu 2/4/6/8 haneli olmalıdır.')
        candidates=[r for r in self.repository.list_scope_rules(tenant_id,regulation_version) if normalized.startswith(r.cn_code) and r.effective_from<=evaluation_date and (not r.effective_to or evaluation_date<=r.effective_to)]
        if not candidates: return ScopeAssessment(ScopeDecision.NOT_LISTED,normalized,regulation_version,reason='Geçerli katalog kuralı bulunamadı.')
        best=max(candidates,key=lambda r:r.code_level); same=[r for r in candidates if r.code_level==best.code_level]
        if len({r.rule_type for r in same})>1: return ScopeAssessment(ScopeDecision.AMBIGUOUS,normalized,regulation_version,tuple(r.scope_rule_id for r in same),reason='Çakışan geçerli kurallar.')
        if best.description_condition and not product_description: return ScopeAssessment(ScopeDecision.AMBIGUOUS,normalized,regulation_version,(best.scope_rule_id,),('product_description',),'Ürün açıklaması kararı etkiliyor.')
        decision=ScopeDecision.COVERED if best.rule_type in (RuleType.INCLUDE,RuleType.EX_ENTRY) else ScopeDecision.EXCLUDED
        return ScopeAssessment(decision,normalized,regulation_version,(best.scope_rule_id,),reason=best.description or 'Katalog kuralı.')

class EUImporterObligationService:
    THRESHOLD_TONNES=50.0
    def __init__(self, repository: RegulatoryRepository): self.repository=repository
    def assess(self, tenant_id: str, importer_id: str, calendar_year: int, regulation_version: str) -> ImporterObligationAssessment:
        importer=self.repository.get_importer(tenant_id,importer_id)
        if importer is None: return ImporterObligationAssessment(ObligationDecision.INSUFFICIENT_DATA,importer_id,calendar_year,None,missing_information=('importer_identity',),regulation_version=regulation_version,reason='İthalatçı kimliği bulunamadı.')
        items=self.repository.list_imports(tenant_id,importer_id,calendar_year)
        if any(x.net_mass is None or not x.unit.strip() for x in items): return ImporterObligationAssessment(ObligationDecision.INSUFFICIENT_DATA,importer_id,calendar_year,None,missing_information=('net_mass_or_unit',),regulation_version=regulation_version,reason='Net kütle veya birim eksik.')
        covered=[x for x in items if x.scope_decision==ScopeDecision.COVERED]
        total=sum(x.net_mass for x in covered)
        # Electricity and hydrogen are exempt from the single mass threshold rule.
        threshold_items=[x for x in covered if x.sector.lower() not in ('electricity','hydrogen')]
        total=sum(x.net_mass for x in threshold_items)
        decision=ObligationDecision.ABOVE_THRESHOLD if total>self.THRESHOLD_TONNES else ObligationDecision.BELOW_THRESHOLD
        return ImporterObligationAssessment(decision,importer_id,calendar_year,total,reason='Kümülatif ithalatçı/yıl net kütlesi 50 ton eşiğiyle karşılaştırıldı.',regulation_version=regulation_version)
