#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-17: 将 Valze / Dominant Santa 占位回填为 BD2DB 上线后数据。
数据源：src/ds/valze2_extract.json（从 BD2DB db-characters 包 2026-12-17 抓取中提取）。
只改 Dominant Santa 一条服装记录与 meta 统计；其余服装不动。"""
import json, csv, copy, re
OUT="/workspace/bd2/stage03"
db=json.load(open(f"{OUT}/characters.json",encoding="utf-8"))
x=json.load(open(f"{OUT}/src/ds/valze2_extract.json",encoding="utf-8"))
cos=x["costume"]; d=x["d"]; eff=x["a"]["effects"]

BUCKET=db["bucket_to_damage_zone"]; STAT=db["stat_debuff_to_damage_zone"]; DM=db["damage_type_map"]

def classify_effect(key, e):
  out={"key":key,"kind":e.get("kind"),"trigger":(e.get("timing") or {}).get("trigger"),
       "order":(e.get("timing") or {}).get("order"),"target":e.get("target"),
       "apply_target":e.get("applyTarget"),"fn":(e.get("legacy") or {}).get("fnName")}
  if e.get("damage"):
    dd=e["damage"]; dt=dd.get("damageType")
    out["damage"]={"value_ref":dd.get("value"),"hit_count":dd.get("hitCount"),"damage_type":dt,
      "damage_type_cn":DM.get(dt,{}).get("cn",dt),"stage02_ref":DM.get(dt,{}).get("stage02"),
      "cannot_be_evaded":bool(dd.get("cannotBeEvaded")),"scale_from":dd.get("scaleFrom"),"scale_source":dd.get("scaleSource")}
  if e.get("modifier"):
    m=e["modifier"]; zone=None
    if m.get("bucket"): zone=BUCKET.get(m["bucket"])
    elif m.get("statKey"): zone=STAT.get(m["statKey"])
    out["modifier"]={"value":m.get("value"),"role":m.get("role"),"duration":m.get("duration"),"bucket":m.get("bucket"),
      "stat_key":m.get("statKey"),"vulnerability_type":m.get("vulnerabilityType"),"atk_type":m.get("atkType"),
      "shield_kind":m.get("shieldKind"),"scale_from":m.get("scaleFrom"),"damage_zone":zone}
  for fld in ("cost","heal","appliedState","store","resource","state","summon","field"):
    if fld in e: out[fld if fld!="appliedState" else "applied_state"]=e[fld]
  return out

def synergy_from_effects(eo):
  tags=set(); details=[]
  for k,e in (eo or {}).items():
    m=e.get("modifier") or {}; aa=e.get("applyTarget")=="ally"; ae=e.get("applyTarget")=="enemy"
    fn=(e.get("legacy") or {}).get("fnName") or ""
    if aa and (m.get("bucket") in ("ATK%",) or m.get("statKey")=="ATK"): tags.add("提供攻击增益"); details.append({"tag":"提供攻击增益","effect_key":k,"target":e.get("target")})
    if aa and (m.get("bucket")=="MATK%" or m.get("statKey")=="MATK"): tags.add("提供魔法力增益"); details.append({"tag":"提供魔法力增益","effect_key":k,"target":e.get("target")})
    if aa and m.get("bucket") in ("CR","CDMG"): tags.add("提供致命相关增益"); details.append({"tag":"提供致命相关增益","effect_key":k,"bucket":m.get("bucket")})
    if aa and m.get("bucket")=="ADMG": tags.add("提供属性伤害增益"); details.append({"tag":"提供属性伤害增益","effect_key":k})
    if aa and m.get("bucket") in ("Chain","ChainDMG"): tags.add("连锁铺垫或连锁增伤"); details.append({"tag":"连锁铺垫或连锁增伤","effect_key":k,"bucket":m.get("bucket")})
    if ae and m.get("role")=="take" and m.get("bucket")=="DMG": tags.add("施加脆弱/易伤"); details.append({"tag":"施加脆弱/易伤","effect_key":k,"vulnerability_type":m.get("vulnerabilityType")})
    if ae and m.get("statKey") in ("DEF","MDEF","MRES"): tags.add("降低防御或魔抗"); details.append({"tag":"降低防御或魔抗","effect_key":k,"stat":m.get("statKey")})
    if aa and (m.get("bucket") in ("Barrier","Shield%") or m.get("shieldKind")): tags.add("提供护盾或能量防卫"); details.append({"tag":"提供护盾或能量防卫","effect_key":k})
    if "Sp" in fn or fn in ("applyActionSp","applyActionSp_increase","applyActionSp_state"): tags.add("回复或调整SP"); details.append({"tag":"回复或调整SP","effect_key":k,"fn":fn})
    if fn=="applyTaunt": tags.add("挑衅"); details.append({"tag":"挑衅","effect_key":k})
    if fn=="applyHeal": tags.add("治疗"); details.append({"tag":"治疗","effect_key":k})
    if fn=="applySummon": tags.add("召唤"); details.append({"tag":"召唤","effect_key":k})
    if fn in ("applyDomain","applyAura"): tags.add("领域或光环"); details.append({"tag":"领域或光环","effect_key":k,"fn":fn})
    if fn=="applyConcentratedFire": tags.add("集中攻击"); details.append({"tag":"集中攻击","effect_key":k})
    if "Chain" in fn or fn in ("applySelfChain","applyChain"): tags.add("连锁铺垫或连锁增伤"); details.append({"tag":"连锁铺垫或连锁增伤","effect_key":k,"fn":fn})
    if e.get("kind")=="damage" and e.get("damage"):
      tags.add("造成伤害")
      if e["damage"].get("damageType")=="fixed": tags.add("固定伤害")
      if e["damage"].get("damageType")=="pure": tags.add("纯粹伤害")
  return {"tags":sorted(tags),"details":details}

# range patterns from other costumes sharing the same BD2DB range code (Mira Template:Range)
def find_pattern(code):
  pats={}
  for c in db["characters"]:
    for y in c["costumes"]:
      r=y.get("range") or {}
      if r.get("code")==code and isinstance(r.get("mira"),dict) and r["mira"].get("base") and y["costume_id"]!="Valze_2":
        b=r["mira"]["base"]; pats[json.dumps([b.get("grid"),b.get("cells"),b.get("target_cell")])]=(b, y["costume_id"])
  assert len(pats)==1, (code, list(pats))
  return list(pats.values())[0]
base, base_from = find_pattern(cos["range"])
var_code=[p["value"] for p in cos["skillPotential"] if p["type"]=="Range"][0]
variant, var_from = find_pattern(var_code)

levels=[]
for i,lv in enumerate(cos["level"]):
  levels.append({"enhance":i,"sp":int(lv["SP"]),"cd":int(lv["CD"]),"values":{k:v for k,v in lv.items() if k.startswith("VALUE")}})

def fill(lines, lv):
  return "".join(s.replace("{VALUE1}",lv["values"]["VALUE1"]).replace("{VALUE2}",lv["values"]["VALUE2"]) for s in lines)

sp=[]
for idx,p in enumerate(cos["skillPotential"]):
  sp.append({"slot":idx+1,"type":p.get("type"),"text_tw":p.get("value"),
    "text_cn":d["skillPotential_CN"][idx]["value"],"text_en":d["skillPotential_en"][idx]["value"],
    "switches":p.get("switches") or [],"range_code_if_any":p.get("value") if p.get("type")=="Range" else None})
burst=[]
for b in cos["burst"]:
  bcn=next(z for z in d["burst_CN"] if z["level"]==b["level"]); ben=next(z for z in d["burst_en"] if z["level"]==b["level"])
  burst.append({"level":b["level"],"sp_cost":b["spCost"],"type":b["type"],"text_tw":b["value"],"text_cn":bcn["value"],"text_en":ben["value"],"switches":b.get("switches") or []})

effects=[classify_effect(k,e) for k,e in eff.items()]
syn=synergy_from_effects(eff)
lv5=levels[5]["values"]; lv0=levels[0]["values"]
summary=(f"applyDmg({lv5['VALUE1']}% x1段)[enemy/front]{{onHit}}; "
         f"applySelfBuff_stack(DMG 5/层, 最多40, 6回合, deal, 按命中目标持续伤害数叠加)[ally/self]{{afterEachHit}}; "
         f"applyDmg({lv5['VALUE2']}% x1段, 出血, 6回合)[enemy/front]{{turnEndBeforeNextTurn}}")

new={
 "costume_id": cos["costumeId"],
 "game_id": cos["gameId"],
 "names": {"cn": d["costumeName_CN"], "tw": d["costumeName"], "en": d["costumeName_en"], "ja": d["costumeName_ja"], "ko": d["costumeName_ko"],
            "nickname_tw": cos.get("costumeNickname"), "nickname_cn": None},
 "skill_names": {"cn": d["skillName_CN"], "tw": d["skillName"], "en": d["skillName_en"], "ja": d["skillName_ja"], "ko": d["skillName_ko"]},
 "element": "暗", "attack_type": "魔法",
 "target": cos["target"],
 "hit_count_chain": int(cos["chain"]),
 "range": {
   "code": cos["range"],
   "mira": {
     "kind": "potential_variant",
     "base": copy.deepcopy(base),
     "variant": copy.deepcopy(variant),
     "note": "第二形态多为潜能解锁范围",
     "raw": None,
     "derivation": (f"Miraheze Valze/Dominant Santa 页截至 2026-12-17 仍无 Range 模板；base 按 BD2DB 范围码 {cos['range']} 取同码服装 {base_from} 的 Mira 图案，"
                     f"variant（潜能 P3 替换码 {var_code}）取同码服装 {var_from} 的 Mira 图案。"
                     "GameWith 范围图：基础为 3x3 十字 5 格；GameWith 最大范围与神ゲー攻略范围图为 5x5 的 10 格，与上述图案一致。")
   },
   "sources": ["BD2DB:range code", f"Miraheze:Template:Range（同范围码服装 {base_from} / {var_from}）", "GameWith 范围图 range1_194/range2_194", "神ゲー攻略 范围图"],
   "verification": "社区推导"
 },
 "permanent_stats": cos["permanentStats"],
 "bonding_stats": cos["bondingStat"],
 "sp_by_level": [l["sp"] for l in levels],
 "cd_by_level": [l["cd"] for l in levels],
 "possible_sp_list": cos["possibleSPList"],
 "levels": levels,
 "skill_text": {
   "cn_lines": d["skill_CN"], "tw_lines": cos["skill"], "en_lines": d["skill_en"], "ja_lines": d["skill_ja"], "ko_lines": d["skill_ko"],
   "cn_lv0": fill(d["skill_CN"], levels[0]), "cn_lv5": fill(d["skill_CN"], levels[5]),
   "en_lv5": fill(d["skill_en"], levels[5]), "cn_template": "".join(d["skill_CN"]),
 },
 "scale_attr": "MATK",
 "skill_potential": sp,
 "potential_tree": cos["potential"],
 "burst": burst,
 "has_burst": bool(burst),
 "summons": cos.get("summons") or [],
 "special_get_way": cos.get("specialGetWay") or [],
 "prestige": x.get("e"),
 "effect_tags": x.get("g") or [],
 "effects": effects,
 "effects_summary": summary,
 "synergy_tags": syn["tags"],
 "synergy_details": syn["details"],
 "balance_history": None,
 "mira_release_date": "2026-12-17",
 "sp_conflict": None,
 "verification": {
   "status": "已验证",
   "sources": ["BD2DB:db-characters (2026-12-17 抓取)", "神ゲー攻略 ドミナント・サンタ 页 (2026/12/17 13:02 更新)", "GameWith ドミナント・サンタ 页 (2026年12月17日12:29 更新)", "Miraheze:costume__Valze_Dominant_Santa.txt (技能段仍为空)"],
   "as_of": "2026-12-17",
   "notes": [
     "2026-12-17 上线后由 BD2DB 回填（costume_id 由 Valze_Dominant_Santa_STUB 改为 BD2DB 的 Valze_2，game_id 068002）。",
     "SP +0→+5 = 4/3/3/3/3/3，CD 全 3；与神ゲー攻略、GameWith 一致。",
     "范围格子不是 Mira 本页数据，而是按 BD2DB 范围码对应的同码服装 Mira 图案推定，并与 GameWith / 神ゲー攻略 范围图核对一致；仍属社区推导，可用游戏内范围 UI 抽检。",
     "结构化 effects 未保留 BD2DB 的 condition=perHitTargetDot、stackIncrementSource=hitTargetDotCount、modifier.max=40、dotType=bleed、duration=6 等字段（与库内其他服装同样的简化）；这些信息以技能文本为准。",
     "潜能/爆发数值改动未自动代入 levels[].values；见 skill_potential.switches 与 burst.switches",
     "强化 +0..+5 完整保留于 levels / sp_by_level / cd_by_level",
     "技能文本“夺取/吸收/搾取/Exploit 敌人身上的持续伤害”是否会移除敌人的持续伤害，各语言文本均未明说；待游戏内确认。"
   ]
 },
 "source_refs": {"bd2db_costume_id": "Valze_2", "mira_file": "costume__Valze_Dominant_Santa.txt", "youtube": cos.get("youtube")},
}

valze=next(c for c in db["characters"] if c["character_id"]=="Valze")
idx=[i for i,y in enumerate(valze["costumes"]) if y["names"]["en"]=="Dominant Santa"]
assert len(idx)==1
old_keys=list(valze["costumes"][idx[0]].keys())
valze["costumes"][idx[0]]=new

# meta stats
st=db["meta"]["stats"]
st["costumes"]=st.get("costumes",193)+1
st["effects_from_dbc"]=st.get("effects_from_dbc",193)+1
st["range_structured"]=st.get("range_structured",193)+1
st["stub_costumes"]=0
db["meta"]["costumes"]=sum(len(c["costumes"]) for c in db["characters"])
db["meta"]["updated"]="2026-12-17"
note="2026-12-17：Valze / Dominant Santa（BD2DB Valze_2）上线后回填，stub 数归零"
if note not in db["meta"]["notes"]: db["meta"]["notes"].append(note)
if not any("BD2DB db-characters" in s for s in db["meta"]["primary_sources"]):
  db["meta"]["primary_sources"].append("BD2DB db-characters 包（2026-12-17 重新抓取，仅用于 Valze_2）")

# rebuild cooperation exactly as builder (skip generic damage tags)
from collections import defaultdict
coop=defaultdict(list)
for c in db["characters"]:
  for y in c["costumes"]:
    for t in y["synergy_tags"]:
      if t in ("造成伤害","固定伤害","纯粹伤害"): continue
      coop[t].append({"character_cn":c["names"]["cn"],"costume_cn":y["names"]["cn"],"costume_id":y["costume_id"],"attack_type":y["attack_type"],"element":c["element"]})
old_coop=db["cooperation"]
new_by={k:v for k,v in sorted(coop.items(), key=lambda x:-len(x[1]))}
print("cooperation unchanged:", new_by==old_coop["by_tag"])
db["cooperation"]={"method":old_coop["method"],"by_tag":new_by,"beneficiary_hints":old_coop["beneficiary_hints"]}

json.dump(db, open(f"{OUT}/characters.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(db["cooperation"], open(f"{OUT}/cooperation.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)

# CSV
rows=[]
for c in db["characters"]:
  for y in c["costumes"]:
    mira=(y["range"] or {}).get("mira")
    b=(mira or {}).get("base") if isinstance(mira,dict) else None
    rows.append({
      "character_cn": c["names"]["cn"], "character_en": c["names"]["en"], "element": c["element"], "attack_type": c["attack_type"], "star": c["star"],
      "costume_cn": y["names"]["cn"], "costume_en": y["names"]["en"], "skill_cn": y["skill_names"]["cn"], "target": y["target"],
      "hit_count_chain": y["hit_count_chain"], "range_code": (y["range"] or {}).get("code"),
      "range_grid": (b or {}).get("grid") if b else None,
      "range_cells": (b or {}).get("cells") if b else None,
      "sp_by_level": "/".join("" if v is None else str(v) for v in y["sp_by_level"]),
      "cd_by_level": "/".join("" if v is None else str(v) for v in y["cd_by_level"]),
      "scale_attr": y["scale_attr"], "has_burst": y["has_burst"], "synergy_tags": "|".join(y["synergy_tags"]),
      "verification": y["verification"]["status"], "sp_conflict": (y.get("sp_conflict") or {}).get("status") or "",
      "skill_text_cn_lv5": (y.get("skill_text") or {}).get("cn_lv5") or "",
    })
with open(f"{OUT}/characters.csv","w",encoding="utf-8-sig",newline="") as f:
  w=csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

bs=json.load(open(f"{OUT}/_build_stats.json",encoding="utf-8"))
bs["stats"]=dict(st)
bs["update_2026_12_17"]={"dominant_santa":"stub → BD2DB Valze_2 回填","costumes_total":db["meta"]["costumes"]}
json.dump(bs, open(f"{OUT}/_build_stats.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("keys added vs stub:", sorted(set(new)-set(old_keys)), "missing:", sorted(set(old_keys)-set(new)))
print(json.dumps(new, ensure_ascii=False, indent=1)[:200])
print(st, db["meta"]["costumes"], base_from, var_from, syn)
