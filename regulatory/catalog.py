from regulatory.models import CNScopeRule, RuleType

REGULATION='2023/956 as amended by 2025/2083'
SOURCE='https://eur-lex.europa.eu/eli/reg/2023/956/2025-10-20/eng'

def iron_steel_rules(tenant_id: str='default') -> list[CNScopeRule]:
    common=dict(tenant_id=tenant_id,regulation_id='EU-2023/956',regulation_version=REGULATION,sector='iron_and_steel',greenhouse_gases=('CO2',),effective_from='2026-01-01',effective_to=None,source_title='Regulation (EU) 2023/956, Annex I',source_url=SOURCE,source_article_or_annex='Annex I',publication_date='2023-05-16',retrieved_at='2026-11-23')
    def r(i,code,level,desc,typ,cond=None): return CNScopeRule(scope_rule_id=i,cn_code=code,code_level=level,description=desc,rule_type=typ,description_condition=cond,**common)
    return [
        r('IRON-26011200','26011200',8,'Agglomerated iron ores and concentrates, other than roasted iron pyrites',RuleType.INCLUDE),
        r('STEEL-72','72',2,'Chapter 72, subject to Annex I exceptions',RuleType.INCLUDE),
        r('STEEL-7202-EX','7202',4,'Ferro-alloy entries require product description',RuleType.EX_ENTRY,'ferro-alloy description'),
        r('STEEL-7204-EX','7204',4,'Iron or steel waste and scrap exception',RuleType.EXCLUDE),
        r('STEEL-7301','7301',4,'Selected Chapter 73 heading listed in Annex I',RuleType.INCLUDE),
        r('STEEL-7302-7311','7302',4,'Selected Chapter 73 headings listed in Annex I',RuleType.INCLUDE),
        r('STEEL-7318','7318',4,'Screws, bolts and similar articles listed in Annex I',RuleType.INCLUDE),
        r('STEEL-7326','7326',4,'Other articles of iron or steel listed in Annex I',RuleType.INCLUDE),
    ]
