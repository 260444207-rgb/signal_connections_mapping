"""将工程师标注的案例导出为多轮 SFT JSONL。仅使用 Python 标准库。"""
import argparse
import json
from pathlib import Path


def require_text(row, key, where):
    value = row.get(key) if isinstance(row, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where} 缺少非空文本 {key}")
    return value.strip()


def convert(cases):
    if not isinstance(cases, list) or not cases:
        raise ValueError("输入文件应为非空的 JSON 案例数组")
    seen = set()
    for index, case in enumerate(cases, 1):
        case_id = require_text(case, "id", f"案例 {index}")
        if case_id in seen:
            raise ValueError(f"案例编号重复 {case_id}")
        seen.add(case_id)
        for field in ("group", "task", "source", "status", "review"):
            require_text(case, field, case_id)
        steps = case.get("steps")
        if not isinstance(steps, list) or not steps:
            raise ValueError(f"{case_id} 需要至少一个回合")
        messages = []
        for number, step in enumerate(steps, 1):
            for key, role in (("input", "user"), ("reply", "assistant")):
                content = require_text(step, key, f"{case_id} 第 {number} 轮")
                messages.append({"role": role, "content": content})
        yield {"messages": messages}


def main():
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=base / "cases.json")
    parser.add_argument("output", type=Path, nargs="?", default=base / "data" / "hardware_demo.jsonl")
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve() or args.output.suffix.lower() != ".jsonl":
        parser.error("请使用独立的 .jsonl 输出路径")
    cases = json.loads(args.source.read_text(encoding="utf-8-sig"))
    rows = list(convert(cases))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as output:
        for row in rows:
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(rows)} cases, {sum(len(r['messages']) // 2 for r in rows)} assistant turns")


if __name__ == "__main__":
    main()
