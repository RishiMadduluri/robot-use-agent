"""Distil failure signatures from DEV transcripts into short lessons.  python -m rua.memory runs/dev*.jsonl
The result is frozen in rua/memory.json before any hidden seed is run, and is only ever looked up by failure code."""
import json, re, sys
from collections import defaultdict
from pathlib import Path
from .llm import ClaudeCLI

CODES = ["GRASP_EMPTY", "DROPPED", "NOT_VISIBLE", "BLOCKED", "UNREACHABLE", "CHECK_FAILED", "GOAL_UNMET"]
def cases(files):
    out = defaultdict(list)
    for f in files:
        for l in open(f):
            r = json.loads(l); assert r["split"] == "dev", "lessons may only come from dev seeds"; T = r["transcript"]
            for a, b in zip(T, T[1:] + [None]):
                for c in set(a["codes"]) & set(CODES): out[c].append(dict(task=r["task"], solved=r["success"], saw=a["out"][-500:], then=(b or {}).get("reply", "(episode ended)")[:900], next_out=(b or {}).get("out", "")[-350:]))
    return out
def main():
    from .agent import API, SKILLS, VERIFY, ROLL
    C = cases(sys.argv[1:]); pick = {c: sorted(v, key=lambda x: -x["solved"])[:4] + [x for x in v if not x["solved"]][:4] for c, v in C.items()}; print({c: len(v) for c, v in C.items()})
    llm = ClaudeCLI("You write short, general, factual lessons for a robot agent. Output JSON only.", "claude-opus-5-6", "medium")
    a = llm.ask(f"The agent's API:\n{API}{SKILLS}{VERIFY}{ROLL}\n\nBelow are moments from practice episodes where a failure code fired, what the agent did next, and how it went.\n{json.dumps(pick)[:60000]}\n\nWrite at most 2 lessons per code, for codes {CODES}. A lesson is one or two sentences: the likely causes and the concrete next action that worked. Lessons must be general: no coordinates or layouts from these episodes, no task names. Return a JSON list of {{\"code\": ..., \"remedy\": ...}}.")
    L = json.loads(re.search(r"\[.*\]", a, re.S)[0]); L = [x for x in L if x["code"] in CODES]; Path(__file__).with_name("memory.json").write_text(json.dumps(L, indent=1)); print(f"${llm.cost:.3f}"); [print("-", x["code"], x["remedy"]) for x in L]; llm.close()
if __name__ == "__main__": main()
