"""复用 Simple_ATE 校验工位和 XML，并执行内置 Mock。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from simple_ate.cli import _RESULT_EXIT
from simple_ate.config_loader import StationConfig, load_config
from simple_ate.engine import Engine, EngineListener, ScriptParser
from simple_ate.engine.model import Action, ConnectStmt, ManualJudgeRequest, Script, Step, Wait
from simple_ate.errors import ScriptParseErrors
from simple_ate.storage.file_store import FileResultStore


MANUAL_DECISIONS = {"pass": True, "fail": False, "abort": None}


class MockListener(EngineListener):
    """用预设结果验证人工判定分支。"""

    def __init__(self, decision: bool | None) -> None:
        self.decision = decision

    def on_manual_judge(self, request: ManualJudgeRequest) -> bool | None:
        return self.decision


def run_mock(config: StationConfig, script: Script, manual: str | None) -> dict[str, Any]:
    if config.mode != "debug":
        raise ValueError("Mock 验证需要 debug 工位配置")

    for stmt in script.statements:
        if not isinstance(stmt, Step):
            continue
        if stmt.limit is not None and stmt.limit.mode == "manual" and manual is None:
            raise ValueError(f"工步 {stmt.name} 需要用 --manual 指定模拟的人工选择")
        for instruction in stmt.instructions:
            if isinstance(instruction, Action):
                raise ValueError(f"工步 {stmt.name} 调用扩展，请使用静态校验或专门的验证环境")
            if isinstance(instruction, Wait) and instruction.mode == "file":
                raise ValueError(f"工步 {stmt.name} 会写入接收文件，请使用专门的验证环境")

    decision = MANUAL_DECISIONS[manual] if manual is not None else None
    with TemporaryDirectory(prefix="simple-ate-mock-") as directory:
        engine = Engine(config, FileResultStore(directory), MockListener(decision))
        for stmt in script.statements:
            # 复用引擎的生效绑定判断，覆盖 XML 内联切换协议的情况。
            if isinstance(stmt, ConnectStmt) and engine._resource_backend(stmt)["backend"] != "mock":
                raise ValueError(f"资源 {stmt.resource} 的生效后端不是 Mock")
        return engine.run(script, sn="SKILL-MOCK").to_dict()


def main() -> int:
    parser = argparse.ArgumentParser(description="校验 Simple_ATE 测试包及其 Mock 结果")
    parser.add_argument("script", type=Path, help="测试脚本 XML")
    parser.add_argument("--config", required=True, type=Path, help="工位配置 TOML")
    parser.add_argument("--mock", action="store_true", help="在静态校验后运行内置 Mock")
    parser.add_argument("--manual", choices=MANUAL_DECISIONS, help="模拟人工选择")
    args = parser.parse_args()
    if args.manual is not None and not args.mock:
        parser.error("--manual 需要配合 --mock 使用")

    try:
        config = load_config(args.config)
        script = ScriptParser(station=config).parse_file(str(args.script.resolve()))
        if args.mock:
            result = run_mock(config, script, args.manual)
        else:
            result = {"validation": "static", "result": "PASS", "script_name": script.name,
                      "script_version": script.version, "station_mode": config.mode}
    except (OSError, ScriptParseErrors, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return _RESULT_EXIT[result["result"]]


if __name__ == "__main__":
    raise SystemExit(main())
