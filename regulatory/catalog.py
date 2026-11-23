from regulatory.models import CNScopeRule, RuleType, OFFICIAL_REGULATION_SOURCE
REGULATION='2023/956 as amended by 2025/2083'; SOURCE=OFFICIAL_REGULATION_SOURCE
def iron_steel_rules(tenant_id='default'):
 common=dict(tenant_id=tenant_id,regulation_id='EU-2023/956',regulation_version=REGULATION,sector='iron_and_steel',greenhouse_gases=('CO2',),effective_from='2026-01-01',effective_to=None,source_title='Regulation (EU) 2023/956, Annex I',source_url=SOURCE,source_article_or_annex='Annex I',publication_date='2023-05-16',retrieved_at='2026-11-23')
 def r(i,code,level,desc,typ,prefix=None,sector=None,exempt=False): return CNScopeRule(scope_rule_id=i,cn_code=code,code_level=level,description=desc,rule_type=typ,description_condition=None,match_prefix=prefix,threshold_exempt=exempt,**({**common,'sector':sector} if sector else common))
 out=[r('IRON-26011200','26011200',8,'Agglomerated iron ores and concentrates',RuleType.INCLUDE),r('STEEL-72','72',2,'Chapter 72 subject to listed exceptions',RuleType.INCLUDE),r('STEEL-7204','7204',4,'Iron or steel waste and scrap exception',RuleType.EXCLUDE)]
 out.append(r('STEEL-72022','7202',4,'Annex I Chapter 72 ferro-silicon exception',RuleType.EXCLUDE,'72022'))
 for code in ('72023000','72025000','72027000','72028000','72029100','72029200','72029300','720299'):
  out.append(r('STEEL-'+code,code,len(code),'Annex I Chapter 72 ferro-alloy exception',RuleType.EXCLUDE))
 for code in ('7301','7302','730300','7304','7305','7306','7307','7308','730900','7310','731100','7318','7326'):
  out.append(r('STEEL-'+code,code,len(code),'Chapter 73 heading expressly listed in Annex I',RuleType.INCLUDE))
 out.extend([r('ENERGY-27160000','27160000',8,'Annex I Electricity — electrical energy',RuleType.INCLUDE,sector='electricity',exempt=True),r('ENERGY-28041000','28041000',8,'Annex I Hydrogen',RuleType.INCLUDE,sector='hydrogen',exempt=True)])
 return out
