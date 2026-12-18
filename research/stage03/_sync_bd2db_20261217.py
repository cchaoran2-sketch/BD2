#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-17: 同步 BD2DB 新包相对 2026-12-16 旧包（wiki/dbc.js）中除 Valze_2 以外的服装变动。
只改库内覆盖的字段；角色资料（export p，台词/简介）不在库内字段中，不同步。"""
import json, csv, copy
from collections import defaultdict
OUT="/workspace/bd2/stage03"
db=json.load(open(f"{OUT}/characters.json",encoding="utf-8"))
idx={y["costume_id"]:(c,y) for c in db["characters"] for y in c["costumes"]}
log=[]

# 1) Rou_1 白色猫咪：新增爆发
c,rou=idx["Rou_1"]
assert rou["burst"] is None and rou["has_burst"] is False
rou["burst"]=[
 {"level":1,"sp_cost":1,"type":"Range","text_tw":"dark_052","text_cn":"dark_052","text_en":"dark_052","switches":[]},
 {"level":2,"sp_cost":1,"type":"Fire","text_tw":"衝撞傷害量 +50%","text_cn":"冲撞伤害量+50%","text_en":"Collision DMG +50%","switches":[{"target":"VALUE1","value":50}]},
 {"level":3,"sp_cost":1,"type":"Fire","text_tw":"流血傷害量 +85%","text_cn":"出血伤害量+85%","text_en":"Bleed DMG +85%","switches":[{"target":"VALUE2","value":85}]},
]
rou["has_burst"]=True
rm=rou["range"]["mira"]
assert rm["kind"]=="simple"
variant={"raw":"3x3|cells=2-1,2-2,2-3|targetcell=2-2|element=darkness","grid":"3x3","cells":"2-1,2-2,2-3","target_cell":"2-2","element":"darkness","cells_expanded":["2-1","2-2","2-3"]}
rou["range"]["mira"]={"kind":"burst_variant","base":rm["base"],"variant":variant,"note":"第二形态多为爆发解锁范围","raw":None,
  "derivation":"BD2DB 2026-12-17 新增 Rou_1 爆发 1 阶 type=Range → dark_052。dark_052 在当前服装中无其他使用者；BD2DB 平衡历史快照（2025/06/19）中艾尼尔·穿透魔弓的范围为 dark_052，Mira 该页版本记录显示其 2 周年调整前范围为 3x3 cells=2-1,2-2,2-3 targetcell=2-2。神ゲー攻略白猫页爆发 1 阶「スキル範囲増加」附图为 3x3 中间一行左右两格 + 中央目标格（蓝），即 2-1,2-2,2-3。两处一致，仍属社区推导。"}
rou["range"]["sources"]=rou["range"]["sources"]+["BD2DB:burst Range dark_052 (2026-12-17)","Miraheze:Eleaneer/Piercing Magic Bow 版本记录（旧范围 dark_052）","神ゲー攻略 白猫 爆发1阶范围图"]
rou["verification"]["notes"].append("2026-12-17：BD2DB 新包为 Rou_1 新增爆发数据（此前 burst=null、has_burst=false），已同步；爆发 1 阶扩大范围为社区推导，见 range.mira.derivation。")
rou["verification"]["sources"]=rou["verification"]["sources"]+["BD2DB:db-characters (2026-12-17)"]
log.append("Rou_1")

# 2) Refithea_1 爆发文案
c,rf=idx["Refithea_1"]
for b in rf["burst"]:
  assert b["text_tw"]=="自身致命傷害強化 +50%" and b["text_cn"]=="自身暴击伤害提升+50%" and b["text_en"]=="Crit DMG Reinforcement +50% to self"
  b["text_tw"]="致命傷害強化 +50%"; b["text_cn"]="暴击伤害强化+50%"; b["text_en"]="Crit DMG Reinforcement +50%"
rf["verification"]["notes"].append("2026-12-17：BD2DB 新包调整爆发 1–3 阶文案（去掉「自身」），数值 switches 不变。")
log.append("Refithea_1")

# 3) SacredJustia_1 爆发 1 阶繁中文案
c,sj=idx["SacredJustia_1"]
assert sj["burst"][0]["text_tw"]=="每個目標的額外傷害量 80%"
sj["burst"][0]["text_tw"]="每命中一個目標，傷害量額外增加 +80%"
sj["verification"]["notes"].append("2026-12-17：BD2DB 新包调整爆发 1 阶繁中文案，与 2、3 阶措辞一致；中/英文案与数值 switches 不变。")
log.append("SacredJustia_1")

# 4) 皮肤 / 缘分客人
c,p2=idx["Palette_2"]
assert p2["prestige"]==[{"costumeId":"Palette_2","character":"帕萊特","costumeName":"奇蹟紫羅蘭","type":"fatedGuest"}]
p2["prestige"]=[
 {"costumeId":"Palette_2","character":"帕萊特","costumeName":"奇蹟紫羅蘭","type":"special","name":"奇蹟贈禮","name_CN":"奇迹馈赠","name_en":"Miracle Present","name_ja":"ミラクル・プレゼント","name_ko":"미라클 프레젠트"},
 {"costumeId":"Palette_2","character":"帕萊特","costumeName":"奇蹟紫羅蘭","type":"fatedGuest"}]
p2["verification"]["notes"].append("2026-12-17：BD2DB 新包为 Palette_2 新增特殊皮肤「奇迹馈赠」（Miracle Present），原缘分客人标记保留。")
log.append("Palette_2")
c,e3=idx["Eleaneer_3"]
assert e3["prestige"] is None
e3["prestige"]=[{"costumeId":"Eleaneer_3","character":"艾尼爾","costumeName":"酷魅兔女郎","type":"fatedGuest"}]
e3["verification"]["notes"].append("2026-12-17：BD2DB 新包为 Eleaneer_3 新增缘分客人（fatedGuest）标记。")
log.append("Eleaneer_3")

# 5) 效果标签
tags_new={"SacredJustia_2":["物理傷害","攻擊力增益","能力值強化","SP消耗減少","疊加","本家限定","限定服裝"],
          "Yozakura_1":["魔法傷害","普攻傷害增強","脆弱","輔助","聯動限定","限定服裝"],
          "Mamonir_3":["生命傷害","防護罩","復活"]}
for k,v in tags_new.items():
  c,y=idx[k]
  log.append(f"{k} tags {y['effect_tags']} -> {v}")
  y["effect_tags"]=v
  y["verification"]["notes"].append("2026-12-17：BD2DB 新包更新 effect_tags（展示用标签；synergy_tags 仍只由结构化 effects 归纳，未随之改变）。")

# cooperation 重算（与构建脚本相同规则）
coop=defaultdict(list)
for c in db["characters"]:
  for y in c["costumes"]:
    for t in y["synergy_tags"]:
      if t in ("造成伤害","固定伤害","纯粹伤害"): continue
      coop[t].append({"character_cn":c["names"]["cn"],"costume_cn":y["names"]["cn"],"costume_id":y["costume_id"],"attack_type":y["attack_type"],"element":c["element"]})
new_by={k:v for k,v in sorted(coop.items(), key=lambda x:-len(x[1]))}
print("cooperation unchanged:", new_by==db["cooperation"]["by_tag"])

note="2026-12-17：同步 BD2DB 新包中其他服装变动（Rou_1 新增爆发、Refithea_1 / SacredJustia_1 爆发文案、Palette_2 / Eleaneer_3 皮肤与缘分客人、3 套服装 effect_tags）"
if note not in db["meta"]["notes"]: db["meta"]["notes"].append(note)
json.dump(db, open(f"{OUT}/characters.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)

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
print("\n".join(log))
print("has_burst", sum(1 for c in db["characters"] for y in c["costumes"] if y["has_burst"]))
