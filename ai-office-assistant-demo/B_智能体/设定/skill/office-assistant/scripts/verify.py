#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""office-assistant 演示版自检：python scripts/verify.py（仅标准库）"""
import csv, json, re, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
B_DIR = SKILL.parents[2]
ROOT = SKILL.parents[3]
A_DATA, OUT = ROOT / "A_数据集", B_DIR / "产出"
res = []
def check(name, cond, detail=""):
    res.append((bool(cond), name, detail)); return bool(cond)

def main():
    jl = A_DATA / "sample_train.jsonl"
    recs, errs = [], []
    if check("数据集存在", jl.exists()):
        TOP = ["id","raw","clean","speaker","role","intent","is_action","action","confidence"]
        for i, l in enumerate(open(jl, encoding="utf-8"), 1):
            r = json.loads(l)
            if list(r.keys()) != TOP or r["id"] != f"S-{i:03d}": errs.append(i)
            if r["is_action"] != (r["intent"] == "任务分派"): errs.append(i)
            recs.append(r)
        check("27 条且 schema 合规", len(recs) == 27 and not errs, f"{len(recs)} 条，异常 {len(errs)}")
        check("role 覆盖 5 类", len({r["role"] for r in recs}) == 5)
        check("intent 覆盖 ≥6 类", len({r["intent"] for r in recs}) >= 6, f"{len({r['intent'] for r in recs})} 类")

    cp = SKILL / "work" / "02_待办事项_第45周.csv"
    if check("台账存在", cp.exists()):
        rows = list(csv.DictReader(open(cp, encoding="utf-8-sig")))
        check("台账 7 行 × 8 列", len(rows) == 7 and list(rows[0].keys()) ==
              ["序号","事项","责任人","协作人","完成时限","优先级","来源句id","状态"], f"{len(rows)} 行")
        ids = {r["id"] for r in recs}
        used = {x.strip() for r in rows for x in r["来源句id"].split(";") if x.strip()}
        check("来源句 id 可溯", used <= ids, f"用到 {len(used)} 个")

    docs = {
        "01_关于开展2026年度消防应急演练的通知.md": ["星海科技有限公司", "公司各部门：", "一、演练时间", "四、工作要求", "特此通知。"],
        "02_关于申请测试环境扩容经费的请示.md": ["关于申请测试环境扩容经费的请示", "公司总经理办公会：", "一、申请事由", "妥否，请批示。"],
        "03_研发中心2026年第45周工作例会纪要.md": ["研发中心2026年第45周工作例会纪要", "会议时间：", "一、议题及结论", "二、待办事项", "三、其他"],
    }
    for name, keys in docs.items():
        p = OUT / "成文" / name
        if check(f"成文存在：{name[:6]}", p.exists()):
            s = p.read_text(encoding="utf-8")
            miss = [k for k in keys if k not in s]
            check(f"六要素齐全：{name[:6]}", not miss, "缺 " + "、".join(miss) if miss else "齐")

    hp = OUT / "智能办公工作台.html"
    if check("工作台存在", hp.exists()):
        h = hp.read_text(encoding="utf-8")
        check("零外部依赖", len(re.findall(r"https?://", h, re.I)) == 0 and
              len(re.findall(r"<(script|link|img)[^>]+(src|href)=", h, re.I)) == 0, "外链 0")
        check("UTF-8 声明", 'charset="utf-8"' in h.lower())
        check("制度 12 条内嵌", h.count('{"c":"') == 12, str(h.count('{"c":"')))
        check("部门报销 5 组", h.count('{"d":"') == 5)
        check("待办 7 项", h.count('{id:"T') == 7)

    for f in ["会议纪要.prompt.md", "公文起草.prompt.md", "制度问答.prompt.md"]:
        p = B_DIR / "设定" / "prompts" / f
        if check(f"提示词：{f[:4]}", p.exists()):
            s = p.read_text(encoding="utf-8")
            miss = [k for k in ["角色与受众", "输入变量", "约束条件", "输出格式", "示例", "失败回退"] if k not in s]
            check(f"六要素：{f[:4]}", not miss, "缺 " + "、".join(miss) if miss else "齐")

    check("模板 3 份", len(list((SKILL / "templates").glob("*.tpl"))) == 3)
    cited = [OUT / "成文" / n for n in docs] + [OUT / "智能办公工作台.html", cp, SKILL / "work" / "03_督办通知_第45周.md"]
    miss = [c.name for c in cited if not c.exists()]
    check("run_log 引用的 6 个产物均存在", not miss, "缺 " + "、".join(miss) if miss else "6/6")

    ok = sum(1 for r in res if r[0])
    print()
    for g, n, d in res: print("{:<32}{:<7}{}".format(n[:30], "PASS" if g else "FAIL", d))
    print("-" * 70, f"\n合计 {len(res)} 项：PASS {ok}，FAIL {len(res) - ok}")
    return 0 if ok == len(res) else 1

if __name__ == "__main__":
    sys.exit(main())
