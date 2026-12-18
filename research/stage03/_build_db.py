#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, os, re, csv
from collections import defaultdict, Counter

RAW = "/workspace/bd2/wiki/raw"
OUT = "/workspace/bd2/stage03"
SRC = OUT

chars = json.load(open(f"{OUT}/_extract_chars.json"))
multi = json.load(open(f"{OUT}/_extract_multi.json"))
dmap = json.load(open(f"{OUT}/_extract_d.json"))
effects_map = json.load(open(f"{OUT}/_extract_effects.json"))
tags_map = json.load(open(f"{OUT}/_extract_tags.json"))
hist_map = json.load(open(f"{OUT}/_extract_hist.json"))
prestige_map = json.load(open(f"{OUT}/_extract_prestige.json"))
old = json.load(open("/workspace/bd2/character-skills.json"))
mira_list = json.load(open("/workspace/bd2/wiki/mira_costumes.json"))

# summons from old + dbs parse
summons_old = old.get("summons", [])

BUCKET_TO_ZONE = {
  "ATK%": {"zone": "atkBuffMult", "notes": "物理攻击%乘区；压力影响增益部分"},
  "MATK%": {"zone": "atkBuffMult", "notes": "魔法力%乘区（与攻击%同结构）"},
  "CR": {"zone": "critMult", "notes": "致命率；溢出可转致命伤害（阶段02）"},
  "CDMG": {"zone": "critMult", "notes": "致命伤害加成"},
  "Chain": {"zone": "chainMult", "notes": "连锁相关状态，需结合技能文本"},
  "ChainDMG": {"zone": "chainMult", "notes": "增加每层连锁伤害（increaseChainDmg）"},
  "ADMG": {"zone": "propertyMult", "notes": "属性伤害增加"},
  "DMG": {"zone": "vulnAugMult", "notes": "role=take 为脆弱；role=deal 为增强/造成伤害增加"},
  "Barrier": {"zone": "other", "notes": "护盾/屏障，非直接伤害乘区"},
  "Shield%": {"zone": "other", "notes": "能量防卫等护盾"},
}
STAT_DEBUFF_TO_ZONE = {
  "DEF": {"zone": "defenseMult", "notes": "降低物理防御"},
  "MDEF": {"zone": "defenseMult", "notes": "降低魔法抵抗"},
  "MRES": {"zone": "defenseMult", "notes": "降低魔法抵抗"},
  "ATK": {"zone": "atkBuffMult", "notes": "降低敌方攻击"},
  "MATK": {"zone": "atkBuffMult", "notes": "降低敌方魔法力"},
}
DMGTYPE_MAP = {
  "normal": {"cn": "通常", "stage02": "通常伤害"},
  "fixed": {"cn": "固定", "stage02": "固定伤害 Fixed"},
  "pure": {"cn": "纯粹", "stage02": "纯粹伤害 Pure"},
  "constant": {"cn": "常量/固定值", "stage02": "需对照技能文本"},
  "hp": {"cn": "生命比例", "stage02": "缩放可能为HP"},
  "hpShield": {"cn": "护盾伤害", "stage02": "对护盾/特殊"},
}

SP_CONFLICTS = {
  ("Palette", "Miracle Violet"): {
    "mira": ["4","3","3","3","3","3"],
    "bd2db": ["5","4","4","4","4","4"],
    "status": "来源冲突",
    "note": "用户点名未解释冲突；双来源并列，计算时需人工选定",
  },
  ("Mamonir", "Night of Death"): {
    "mira": ["4","2","2","2","2","2"],
    "bd2db": ["4","3","3","3","3","3"],
    "status": "来源冲突",
    "note": "用户点名未解释冲突；双来源并列，计算时需人工选定",
  },
  ("Rubia", "The Empress of the Ocean"): {
    "mira": ["5","5","5","4","4","4"],
    "bd2db": ["4","4","4","3","3","3"],
    "status": "疑似版本差",
    "note": "用户称可由 2026-12-03 平衡解释；BD2DB 更可能为现行值",
  },
  ("Levia", "Overheat"): {
    "mira": ["5","4","4","4","4","4"],
    "bd2db": ["4","3","3","3","3","3"],
    "status": "疑似版本差",
    "note": "用户称可由 2026-12-03 平衡解释；BD2DB 更可能为现行值",
  },
}

def norm(s):
  return re.sub(r"[^a-z0-9]", "", str(s or "").lower())

def split_top(s):
  parts=[]; depth=0; cur=[]
  for ch in s:
    if ch=="{": depth+=1; cur.append(ch)
    elif ch=="}": depth-=1; cur.append(ch)
    elif ch=="," and depth==0: parts.append("".join(cur).strip()); cur=[]
    else: cur.append(ch)
  if cur: parts.append("".join(cur).strip())
  return parts

def first_num(tok):
  for pat in [r"\{\{Bv-nc\|(\d+)\|", r"\{\{Hl\|(\d+)\}\}", r"\{\{Hl\|\{\{Bv-nc\|(\d+)\|", r"\{\{Bv\|(\d+)\|", r"\{\{Spv\|(\d+)\|", r"^(\d+)$"]:
    m=re.search(pat, tok.strip())
    if m: return m.group(1)
  nums=re.findall(r"\d+", tok)
  return nums[0] if nums else None

def parse_range_spec(spec):
  if not spec: return None
  parts=spec.split("|")
  out={"raw": spec}
  out["grid"]=parts[0]
  for p in parts[1:]:
    if "=" not in p: continue
    k,v=p.split("=",1)
    if k=="cells": out["cells"]=v
    elif k=="targetcell": out["target_cell"]=v
    elif k=="element": out["element"]=v
    else: out[k]=v
  cells=out.get("cells")
  if cells=="all3x3": out["cells_expanded"]=["1-1","1-2","1-3","2-1","2-2","2-3","3-1","3-2","3-3"]
  elif cells=="cross3x3": out["cells_expanded"]=["1-2","2-1","2-2","2-3","3-2"]
  elif cells=="diamond5x5": out["cells_expanded"]=["1-3","2-2","2-3","2-4","3-1","3-2","3-3","3-4","3-5","4-2","4-3","4-4","5-3"]
  elif cells and "-" in cells: out["cells_expanded"]=cells.split(",")
  return out

def parse_complex_range(raw):
  ranges=[parse_range_spec(m) for m in re.findall(r"\{\{Range\|([^}]+)\}\}", raw)]
  if not ranges:
    return {"kind":"unknown","raw":raw}
  if len(ranges)==1:
    return {"kind":"simple","base":ranges[0],"raw":raw}
  is_spv="{{Spv|" in raw
  is_bv=("{{Bv|" in raw) and ("{{Bv-nc|" not in raw)
  return {
    "kind": "potential_variant" if is_spv else ("burst_variant" if is_bv else "multi"),
    "base": ranges[0],
    "variant": ranges[1],
    "note": "第二形态多为潜能解锁范围" if is_spv else ("第二形态多为爆发解锁范围" if is_bv else "多形态范围"),
    "raw": raw,
  }

# Mira costumes
mira_by_file={r[3]:{"char_en":r[0],"costume_en":r[1],"release":r[2],"file":r[3]} for r in mira_list}
mira_costumes={}
for f in os.listdir(RAW):
  if not f.startswith("costume__"): continue
  text=open(os.path.join(RAW,f),encoding="utf-8",errors="replace").read()
  meta=mira_by_file.get(f,{})
  entry={"file":f, **meta}
  sp=re.search(r"\|sp=(.*)", text)
  cd=re.search(r"\|cooldown=(.*)", text)
  rg=re.search(r"\|range=(.*)", text)
  rd=re.search(r"\|releaseDate=([^\n|]+)", text)
  if sp:
    entry["sp_raw"]=sp.group(1).strip()
    entry["sp_by_level"]=[first_num(p) for p in split_top(sp.group(1).strip())]
  if cd:
    entry["cd_raw"]=cd.group(1).strip()
    entry["cd_by_level"]=[first_num(p) for p in split_top(cd.group(1).strip())]
  if rg:
    rraw=rg.group(1).strip()
    if rraw.startswith("{{Range|") and rraw.count("{{Range|")==1:
      inner=rraw[len("{{Range|"):-2] if rraw.endswith("}}") else rraw
      # strip trailing }}
      if inner.endswith("}"):
        inner=re.sub(r"\}+$","",inner)
      entry["range"]={"kind":"simple","base":parse_range_spec(inner),"raw":rraw}
    elif "{{Range|" in rraw:
      entry["range"]=parse_complex_range(rraw)
    else:
      entry["range"]={"kind":"plain","raw":rraw,"base":parse_range_spec(rraw)}
  if rd: entry["release_date"]=rd.group(1).strip()
  entry["skill_commented_out"]=bool(re.search(r"<!--[\s\S]*==Skill==[\s\S]*-->", text))
  if meta.get("char_en"):
    mira_costumes[norm(meta["char_en"])+"|"+norm(meta["costume_en"])]=entry

# old index
old_by_id={}
old_by_name={}
for ch in old["characters"]:
  for cos in ch["costumes"]:
    if cos.get("costume_id"): old_by_id[cos["costume_id"]]={"ch":ch,"cos":cos}
    old_by_name[norm(ch["character_en"])+"|"+norm(cos["costume_en"])]={"ch":ch,"cos":cos}

def find_mira(char_en, costume_en):
  k=norm(char_en)+"|"+norm(costume_en)
  if k in mira_costumes: return mira_costumes[k]
  cn=norm(char_en); cosn=norm(costume_en)
  for k2,v in mira_costumes.items():
    a,b=k2.split("|",1)
    if a==cn and (b==cosn or cosn in b or b in cosn):
      return v
  return None

def classify_effect(key, eff):
  out={
    "key": key,
    "kind": eff.get("kind"),
    "trigger": (eff.get("timing") or {}).get("trigger"),
    "order": (eff.get("timing") or {}).get("order"),
    "target": eff.get("target"),
    "apply_target": eff.get("applyTarget"),
    "fn": (eff.get("legacy") or {}).get("fnName"),
  }
  if eff.get("damage"):
    d=eff["damage"]
    dt=d.get("damageType")
    out["damage"]={
      "value_ref": d.get("value"),
      "hit_count": d.get("hitCount"),
      "damage_type": dt,
      "damage_type_cn": DMGTYPE_MAP.get(dt,{}).get("cn", dt),
      "stage02_ref": DMGTYPE_MAP.get(dt,{}).get("stage02"),
      "cannot_be_evaded": bool(d.get("cannotBeEvaded")),
      "scale_from": d.get("scaleFrom"),
      "scale_source": d.get("scaleSource"),
    }
  if eff.get("modifier"):
    m=eff["modifier"]
    zone=None
    if m.get("bucket"): zone=BUCKET_TO_ZONE.get(m["bucket"])
    elif m.get("statKey"): zone=STAT_DEBUFF_TO_ZONE.get(m["statKey"])
    out["modifier"]={
      "value": m.get("value"),
      "role": m.get("role"),
      "duration": m.get("duration"),
      "bucket": m.get("bucket"),
      "stat_key": m.get("statKey"),
      "vulnerability_type": m.get("vulnerabilityType"),
      "atk_type": m.get("atkType"),
      "shield_kind": m.get("shieldKind"),
      "scale_from": m.get("scaleFrom"),
      "damage_zone": zone,
    }
  for fld in ("cost","heal","appliedState","store","resource","state","summon","field"):
    if fld in eff: out[fld if fld!="appliedState" else "applied_state"]=eff[fld]
  return out

def synergy_from_effects(effects_obj):
  tags=set(); details=[]
  for k,eff in (effects_obj or {}).items():
    m=eff.get("modifier") or {}
    apply_ally=eff.get("applyTarget")=="ally"
    apply_enemy=eff.get("applyTarget")=="enemy"
    fn=(eff.get("legacy") or {}).get("fnName") or ""
    if apply_ally and (m.get("bucket") in ("ATK%",) or m.get("statKey")=="ATK"):
      tags.add("提供攻击增益"); details.append({"tag":"提供攻击增益","effect_key":k,"target":eff.get("target")})
    if apply_ally and (m.get("bucket")=="MATK%" or m.get("statKey")=="MATK"):
      tags.add("提供魔法力增益"); details.append({"tag":"提供魔法力增益","effect_key":k,"target":eff.get("target")})
    if apply_ally and m.get("bucket") in ("CR","CDMG"):
      tags.add("提供致命相关增益"); details.append({"tag":"提供致命相关增益","effect_key":k,"bucket":m.get("bucket")})
    if apply_ally and m.get("bucket")=="ADMG":
      tags.add("提供属性伤害增益"); details.append({"tag":"提供属性伤害增益","effect_key":k})
    if apply_ally and m.get("bucket") in ("Chain","ChainDMG"):
      tags.add("连锁铺垫或连锁增伤"); details.append({"tag":"连锁铺垫或连锁增伤","effect_key":k,"bucket":m.get("bucket")})
    if apply_enemy and m.get("role")=="take" and m.get("bucket")=="DMG":
      tags.add("施加脆弱/易伤"); details.append({"tag":"施加脆弱/易伤","effect_key":k,"vulnerability_type":m.get("vulnerabilityType")})
    if apply_enemy and m.get("statKey") in ("DEF","MDEF","MRES"):
      tags.add("降低防御或魔抗"); details.append({"tag":"降低防御或魔抗","effect_key":k,"stat":m.get("statKey")})
    if apply_ally and (m.get("bucket") in ("Barrier","Shield%") or m.get("shieldKind")):
      tags.add("提供护盾或能量防卫"); details.append({"tag":"提供护盾或能量防卫","effect_key":k})
    if "Sp" in fn or fn in ("applyActionSp","applyActionSp_increase","applyActionSp_state"):
      tags.add("回复或调整SP"); details.append({"tag":"回复或调整SP","effect_key":k,"fn":fn})
    if fn=="applyTaunt": tags.add("挑衅"); details.append({"tag":"挑衅","effect_key":k})
    if fn=="applyHeal": tags.add("治疗"); details.append({"tag":"治疗","effect_key":k})
    if fn=="applySummon": tags.add("召唤"); details.append({"tag":"召唤","effect_key":k})
    if fn in ("applyDomain","applyAura"): tags.add("领域或光环"); details.append({"tag":"领域或光环","effect_key":k,"fn":fn})
    if fn=="applyConcentratedFire": tags.add("集中攻击"); details.append({"tag":"集中攻击","effect_key":k})
    if "Chain" in fn or fn in ("applySelfChain","applyChain"):
      tags.add("连锁铺垫或连锁增伤"); details.append({"tag":"连锁铺垫或连锁增伤","effect_key":k,"fn":fn})
    if eff.get("kind")=="damage" and eff.get("damage"):
      tags.add("造成伤害")
      if eff["damage"].get("damageType")=="fixed": tags.add("固定伤害")
      if eff["damage"].get("damageType")=="pure": tags.add("纯粹伤害")
  return {"tags":sorted(tags),"details":details}

def infer_scale(attack_type, effects_obj, skill_text):
  for eff in (effects_obj or {}).values():
    d=eff.get("damage") or {}
    if d.get("scaleFrom"): return d["scaleFrom"]
  t=skill_text or ""
  if re.search(r"最大生命|Max HP|最大HP", t, re.I): return "MAX_HP"
  if attack_type=="物理": return "ATK"
  if attack_type=="魔法": return "MATK"
  return None

chars_out=[]
synergy_index=[]
stats=Counter()

for ch in chars:
  m=multi.get(ch["characterId"], {})
  old_ch=next((x for x in old["characters"] if norm(x["character_en"])==norm(ch["enName"])), None)
  atk_type="物理" if ch.get("atkType")=="物" else ("魔法" if ch.get("atkType")=="魔" else ch.get("atkType"))
  character={
    "character_id": ch["characterId"],
    "game_id": ch.get("gameId"),
    "names": {
      "cn": m.get("character_CN") or (old_ch or {}).get("character_cn"),
      "tw": ch.get("character"),
      "en": ch.get("enName"),
      "ja": m.get("character_ja"),
      "ko": m.get("character_ko"),
    },
    "nickname": m.get("nickname_CN") or ch.get("nickname"),
    "element": ch.get("attribute"),
    "attack_type": atk_type,
    "star": str(ch.get("star")),
    "target_type": ch.get("atkPosition"),
    "knockback_dir": ch.get("knockback"),
    "gender": ch.get("gender"),
    "base_stats_max_level": ch.get("maxlevel"),
    "engraving": ch.get("evgraving") or [],
    "awakening": ch.get("awakening") or [],
    "weapon_icon": ch.get("weapon"),
    "verification": {
      "status": "已验证",
      "sources": ["BD2DB:dbc.js", "BD2DB:character-skills.json"],
      "as_of": "2026-12-16",
      "note": "基础面板来自 BD2DB 图鉴数据包；本阶段无游戏内实测",
    },
    "costumes": [],
  }
  for cos in ch.get("costumes", []):
    stats["costumes"]+=1
    d=dmap.get(cos["costumeId"], {})
    eff_rich=effects_map.get(cos["costumeId"])
    old_hit=old_by_id.get(cos["costumeId"]) or old_by_name.get(norm(ch["enName"])+"|"+norm(d.get("costumeName_en") or cos.get("costumeName")))
    old_cos=(old_hit or {}).get("cos")
    costume_en=d.get("costumeName_en") or (old_cos or {}).get("costume_en") or cos.get("costumeName")
    mira=find_mira(ch["enName"], costume_en)

    levels=[]
    for i,lv in enumerate(cos.get("level") or []):
      levels.append({
        "enhance": i,
        "sp": int(lv["SP"]) if str(lv.get("SP","")).isdigit() else (None if lv.get("SP") in (None,"") else lv.get("SP")),
        "cd": int(lv["CD"]) if str(lv.get("CD","")).isdigit() else (None if lv.get("CD") in (None,"") else lv.get("CD")),
        "values": {k:v for k,v in lv.items() if k.startswith("VALUE")},
      })
    sp_by_level=[l["sp"] for l in levels]
    cd_by_level=[l["cd"] for l in levels]

    sp_conflict=SP_CONFLICTS.get((ch["enName"], costume_en))

    skill_potential=[]
    for idx,p in enumerate(cos.get("skillPotential") or []):
      skill_potential.append({
        "slot": idx+1,
        "type": p.get("type"),
        "text_tw": p.get("value"),
        "text_cn": ((d.get("skillPotential_CN") or [{}])*10)[idx].get("value") if idx < len(d.get("skillPotential_CN") or []) else None,
        "text_en": ((d.get("skillPotential_en") or [{}])*10)[idx].get("value") if idx < len(d.get("skillPotential_en") or []) else None,
        "switches": p.get("switches") or [],
        "range_code_if_any": p.get("value") if p.get("type")=="Range" else None,
      })

    burst=None
    if cos.get("burst"):
      burst=[]
      for b in cos["burst"]:
        bcn=next((x for x in (d.get("burst_CN") or []) if x.get("level")==b.get("level")), None)
        ben=next((x for x in (d.get("burst_en") or []) if x.get("level")==b.get("level")), None)
        burst.append({
          "level": b.get("level"),
          "sp_cost": b.get("spCost"),
          "type": b.get("type"),
          "text_tw": b.get("value"),
          "text_cn": (bcn or {}).get("value"),
          "text_en": (ben or {}).get("value"),
          "switches": b.get("switches") or [],
        })

    if eff_rich and eff_rich.get("effects"):
      effects=[classify_effect(k,e) for k,e in eff_rich["effects"].items()]
      syn=synergy_from_effects(eff_rich["effects"])
      stats["effects_from_dbc"]+=1
    else:
      effects=[]
      syn={"tags":[],"details":[]}
      stats["effects_missing"]+=1

    skill_text_cn="".join(d.get("skill_CN") or cos.get("skill") or [])
    scale_attr=infer_scale(atk_type, (eff_rich or {}).get("effects"), skill_text_cn)

    range_obj={"code": cos.get("range"), "mira": (mira or {}).get("range"), "sources": [], "verification": None}
    if cos.get("range"):
      range_obj["sources"].append("BD2DB:range code")
    if (mira or {}).get("range"):
      range_obj["sources"].append("Miraheze:Template:Range")
      range_obj["verification"]="社区推导"
      stats["range_structured"]+=1
    elif cos.get("range"):
      range_obj["verification"]="已验证"
      stats["range_code_only"]+=1
    else:
      range_obj["verification"]="待验证"
      stats["range_missing"]+=1

    skill_lines=cos.get("skill") or []
    skill_empty=not skill_lines or all(not s for s in skill_lines)
    if skill_empty: stats["skill_empty"]+=1
    if (mira or {}).get("skill_commented_out"): stats["mira_skill_stub"]+=1

    vstatus="待验证" if skill_empty else ("来源冲突" if sp_conflict and sp_conflict["status"]=="来源冲突" else "已验证")
    if sp_conflict and sp_conflict["status"]=="疑似版本差" and not skill_empty:
      vstatus="社区推导"

    costume={
      "costume_id": cos["costumeId"],
      "game_id": cos.get("gameId"),
      "names": {
        "cn": d.get("costumeName_CN") or (old_cos or {}).get("costume_cn"),
        "tw": cos.get("costumeName"),
        "en": costume_en,
        "ja": d.get("costumeName_ja"),
        "ko": d.get("costumeName_ko"),
        "nickname_tw": cos.get("costumeNickname"),
        "nickname_cn": d.get("costumeNickname_CN"),
      },
      "skill_names": {
        "cn": d.get("skillName_CN") or (old_cos or {}).get("skill_name_cn"),
        "tw": cos.get("skillName"),
        "en": d.get("skillName_en") or (old_cos or {}).get("skill_name_en"),
        "ja": d.get("skillName_ja"),
        "ko": d.get("skillName_ko"),
      },
      "element": character["element"],
      "attack_type": atk_type,
      "target": cos.get("target"),
      "hit_count_chain": int(cos["chain"]) if str(cos.get("chain","")).isdigit() else cos.get("chain"),
      "range": range_obj,
      "permanent_stats": cos.get("permanentStats") or [],
      "bonding_stats": cos.get("bondingStat") or [],
      "sp_by_level": sp_by_level,
      "cd_by_level": cd_by_level,
      "possible_sp_list": cos.get("possibleSPList") or [],
      "levels": levels,
      "skill_text": {
        "cn_lines": d.get("skill_CN"),
        "tw_lines": cos.get("skill"),
        "en_lines": d.get("skill_en"),
        "ja_lines": d.get("skill_ja"),
        "ko_lines": d.get("skill_ko"),
        "cn_lv0": (old_cos or {}).get("skill_text_cn_lv0"),
        "cn_lv5": (old_cos or {}).get("skill_text_cn_lv5"),
        "en_lv5": (old_cos or {}).get("skill_text_en_lv5"),
        "cn_template": (old_cos or {}).get("skill_text_cn_template"),
      },
      "scale_attr": scale_attr,
      "skill_potential": skill_potential,
      "potential_tree": cos.get("potential"),
      "burst": burst,
      "has_burst": bool(burst),
      "summons": cos.get("summons") or [],
      "special_get_way": cos.get("specialGetWay") or [],
      "prestige": prestige_map.get(cos["costumeId"]),
      "effect_tags": tags_map.get(cos["costumeId"]) or (old_cos or {}).get("effect_tags_tw") or [],
      "effects": effects,
      "effects_summary": (old_cos or {}).get("effects_summary"),
      "synergy_tags": syn["tags"],
      "synergy_details": syn["details"],
      "balance_history": hist_map.get(cos["costumeId"]),
      "mira_release_date": (mira or {}).get("release_date") or (mira or {}).get("release"),
      "sp_conflict": sp_conflict,
      "verification": {
        "status": vstatus,
        "sources": ["BD2DB:dbc.js","BD2DB:character-skills.json"] + (["Miraheze wiki"] if mira else []),
        "as_of": "2026-12-16",
        "notes": [x for x in [
          "技能文本为空（未实装或资料未更新）" if skill_empty else None,
          sp_conflict["note"] if sp_conflict else None,
          "潜能/爆发数值改动未自动代入 levels[].values；见 skill_potential.switches 与 burst.switches",
          "强化 +0..+5 完整保留于 levels / sp_by_level / cd_by_level",
        ] if x],
      },
      "source_refs": {
        "bd2db_costume_id": cos["costumeId"],
        "mira_file": (mira or {}).get("file"),
        "youtube": cos.get("youtube"),
      },
    }
    character["costumes"].append(costume)
    synergy_index.append({
      "character_id": character["character_id"],
      "character_cn": character["names"]["cn"],
      "costume_id": costume["costume_id"],
      "costume_cn": costume["names"]["cn"],
      "attack_type": atk_type,
      "element": character["element"],
      "tags": syn["tags"],
    })
  chars_out.append(character)

# Add Dominant Santa stub if missing
valze=next((c for c in chars_out if c["character_id"]=="Valze"), None)
if valze and not any(x["names"]["en"]=="Dominant Santa" for x in valze["costumes"]):
  mira=find_mira("Valze","Dominant Santa") or mira_costumes.get(norm("Valze")+"|"+norm("Dominant Santa"))
  valze["costumes"].append({
    "costume_id": "Valze_Dominant_Santa_STUB",
    "game_id": None,
    "names": {"cn": "支配圣诞", "tw": "支配聖誕", "en": "Dominant Santa", "ja": None, "ko": None, "nickname_tw": None, "nickname_cn": None},
    "skill_names": {"cn": None, "tw": None, "en": None, "ja": None, "ko": None},
    "element": valze["element"],
    "attack_type": valze["attack_type"],
    "target": None,
    "hit_count_chain": None,
    "range": {"code": None, "mira": None, "sources": ["Miraheze stub page"], "verification": "待验证"},
    "permanent_stats": [],
    "bonding_stats": [],
    "sp_by_level": [],
    "cd_by_level": [],
    "possible_sp_list": [],
    "levels": [],
    "skill_text": {"cn_lines": None, "tw_lines": None, "en_lines": None, "ja_lines": None, "ko_lines": None, "cn_lv0": None, "cn_lv5": None, "en_lv5": None, "cn_template": None},
    "scale_attr": None,
    "skill_potential": [],
    "potential_tree": None,
    "burst": None,
    "has_burst": True,
    "summons": [],
    "special_get_way": [],
    "prestige": None,
    "effect_tags": [],
    "effects": [],
    "effects_summary": None,
    "synergy_tags": [],
    "synergy_details": [],
    "balance_history": None,
    "mira_release_date": (mira or {}).get("release_date") or "2026-12-17",
    "sp_conflict": None,
    "verification": {
      "status": "待验证",
      "sources": ["Miraheze:costume__Valze_Dominant_Santa.txt"],
      "as_of": "2026-12-16",
      "notes": ["预定 2026-12-17 上线；Mira 技能段仍注释为空；BD2DB 数据包中无此服装。不编造技能数据。"],
    },
    "source_refs": {"bd2db_costume_id": None, "mira_file": "costume__Valze_Dominant_Santa.txt", "youtube": None},
  })
  stats["stub_costumes"]=1

# Summons enrichment
summons_out=[]
for s in summons_old:
  summons_out.append({
    **s,
    "sp_cd_note": "自爆类召唤物在 BD2DB level 中无 SP/CD；魔法增幅器 ET001 有 SP/CD=1/1",
    "verification": {"status": "社区推导" if not s.get("sp_lv0") else "已验证", "sources": ["BD2DB:db-summons"], "as_of": "2026-12-16"},
  })
  if not s.get("sp_lv0"): stats["summons_missing_spcd"]+=1

# Cooperation summary: group by tag
coop=defaultdict(list)
for row in synergy_index:
  for t in row["tags"]:
    if t in ("造成伤害","固定伤害","纯粹伤害"): continue
    coop[t].append({
      "character_cn": row["character_cn"],
      "costume_cn": row["costume_cn"],
      "costume_id": row["costume_id"],
      "attack_type": row["attack_type"],
      "element": row["element"],
    })

cooperation={
  "method": "仅根据 BD2DB 结构化 effects 与技能效果函数归纳，不写攻略式推荐，不默认账号持有",
  "by_tag": {k: v for k,v in sorted(coop.items(), key=lambda x: -len(x[1]))},
  "beneficiary_hints": {
    "提供攻击增益": "主要受益：物理输出（缩放 ATK）",
    "提供魔法力增益": "主要受益：魔法输出（缩放 MATK）",
    "提供致命相关增益": "受益：依赖致命的输出",
    "提供属性伤害增益": "受益：属性克制时的输出",
    "施加脆弱/易伤": "受益：全队对该目标的对应伤害类型",
    "降低防御或魔抗": "受益：对应物理或魔法输出",
    "回复或调整SP": "受益：同队高耗 SP 技能循环",
    "连锁铺垫或连锁增伤": "受益：多段/后手输出",
  },
}

db={
  "meta": {
    "stage": "03",
    "title": "棕色尘埃2 结构化角色数据库",
    "collected": "2026-12-16",
    "timezone": "Asia/Shanghai",
    "characters": len(chars_out),
    "costumes": sum(len(c["costumes"]) for c in chars_out),
    "summons": len(summons_out),
    "primary_sources": [
      "BD2DB https://browndust2-db.souseha.com/cn/ (dbc.js / character-skills.json)",
      "Miraheze Brown Dust 2 Wiki (costume pages, Template:Range)",
    ],
    "notes": [
      "强化等级保留 +0 到 +5；不默认满强化",
      "潜能与爆发数值改动分开列出，不自动代入 levels.values",
      "范围：BD2DB 提供 range code；格子图案来自 Mira Template:Range（社区推导）",
      "未修改 stage01/stage02 已提交文件，也未修改 /workspace/bd2/character-skills.* 与 combat-logic.md",
    ],
    "stats": dict(stats),
  },
  "bucket_to_damage_zone": BUCKET_TO_ZONE,
  "stat_debuff_to_damage_zone": STAT_DEBUFF_TO_ZONE,
  "damage_type_map": DMGTYPE_MAP,
  "characters": chars_out,
  "summons": summons_out,
  "cooperation": cooperation,
}

json.dump(db, open(f"{OUT}/characters.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("wrote characters.json", db["meta"]["characters"], db["meta"]["costumes"], db["meta"]["stats"])

# CSV readable
rows=[]
for c in chars_out:
  for cos in c["costumes"]:
    rows.append({
      "character_cn": c["names"]["cn"],
      "character_en": c["names"]["en"],
      "element": c["element"],
      "attack_type": c["attack_type"],
      "star": c["star"],
      "costume_cn": cos["names"]["cn"],
      "costume_en": cos["names"]["en"],
      "skill_cn": cos["skill_names"]["cn"],
      "target": cos["target"],
      "hit_count_chain": cos["hit_count_chain"],
      "range_code": (cos["range"] or {}).get("code"),
      "range_grid": (((cos["range"] or {}).get("mira") or {}).get("base") or {}).get("grid") if isinstance((cos["range"] or {}).get("mira"), dict) else None,
      "range_cells": (((cos["range"] or {}).get("mira") or {}).get("base") or {}).get("cells") if isinstance((cos["range"] or {}).get("mira"), dict) else None,
      "sp_by_level": "/".join("" if x is None else str(x) for x in cos["sp_by_level"]),
      "cd_by_level": "/".join("" if x is None else str(x) for x in cos["cd_by_level"]),
      "scale_attr": cos["scale_attr"],
      "has_burst": cos["has_burst"],
      "synergy_tags": "|".join(cos["synergy_tags"]),
      "verification": cos["verification"]["status"],
      "sp_conflict": (cos.get("sp_conflict") or {}).get("status") or "",
      "skill_text_cn_lv5": (cos.get("skill_text") or {}).get("cn_lv5") or "",
    })

with open(f"{OUT}/characters.csv","w",encoding="utf-8-sig",newline="") as f:
  w=csv.DictWriter(f, fieldnames=list(rows[0].keys()))
  w.writeheader(); w.writerows(rows)
print("wrote characters.csv", len(rows))

# compact synergies md later
json.dump(cooperation, open(f"{OUT}/cooperation.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump({"sp_conflicts": {f"{a}|{b}":v for (a,b),v in SP_CONFLICTS.items()}, "stats": dict(stats)}, open(f"{OUT}/_build_stats.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("done")
