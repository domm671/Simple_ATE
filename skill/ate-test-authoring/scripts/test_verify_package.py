"""复跑 micro:bit V2 实验样例并检查 Mock 的执行边界。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


SCRIPT_DIR = Path(__file__).resolve().parent
EXAMPLE = SCRIPT_DIR.parent / "assets" / "microbit-v2"
XML = EXAMPLE / "microbit-v2.xml"


class TestVerifyPackage(unittest.TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        config_dir = Path(temporary.name) / "config"
        shutil.copytree(EXAMPLE / "config", config_dir)
        self.config = config_dir / "station.debug.toml"
        self.mock = config_dir / "mock" / "microbit-v2.json"

    def verify(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-X", "utf8", str(SCRIPT_DIR / "verify_package.py"),
             str(XML), "--config", str(self.config), *args],
            capture_output=True, encoding="utf-8", timeout=15,
        )

    def test_static_validation_works_without_mock_fixture(self) -> None:
        self.mock.unlink()
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["validation"], "static")

    def test_manual_choices(self) -> None:
        for choice, verdict, code in (("pass", "PASS", 0), ("fail", "FAIL", 1),
                                      ("abort", "ABORT", 3)):
            with self.subTest(choice=choice):
                result = self.verify("--mock", "--manual", choice)
                self.assertEqual(result.returncode, code, result.stderr)
                run = json.loads(result.stdout)
                self.assertEqual(run["resource_backends"][0]["backend"], "mock")
                self.assertEqual(run["result"], verdict)
                self.assertEqual(run["items"][0]["value"], 1)
                self.assertEqual(run["items"][0]["result"], "PASS")
                self.assertEqual(run["items"][1]["judge_mode"], "manual")
                if choice == "abort":
                    self.assertEqual(run["termination_reason"], "manual_judge_aborted")
                    self.assertEqual(run["items"][1]["error_code"], "E310")
                else:
                    self.assertEqual(run["items"][1]["result"], verdict)

    def test_protocol_mismatch_is_fail(self) -> None:
        fixture = json.loads(self.mock.read_text(encoding="utf-8"))
        fixture["rules"][0]["response_data"] = "5A 01 00 02"
        self.mock.write_text(json.dumps(fixture), encoding="utf-8")
        result = self.verify("--mock", "--manual", "pass")
        self.assertEqual(result.returncode, 1, result.stderr)
        run = json.loads(result.stdout)
        self.assertEqual(run["result"], "FAIL")
        self.assertEqual(run["items"][0]["value"], 2)

    def test_no_response_is_error(self) -> None:
        self.mock.write_text('{"rules": []}', encoding="utf-8")
        result = self.verify("--mock", "--manual", "pass")
        self.assertEqual(result.returncode, 2, result.stderr)
        run = json.loads(result.stdout)
        self.assertEqual(run["result"], "ERROR")
        self.assertEqual(run["items"][0]["error_code"], "E301")

    def test_live_binding_is_rejected(self) -> None:
        config = self.config.read_text(encoding="utf-8")
        # XML 将资源协议从 serial 改为 usb，原配置的 mock_script 会失效。
        self.config.write_text(config.replace('type = "usb"', 'type = "serial"'),
                               encoding="utf-8")
        result = self.verify("--mock", "--manual", "pass")
        self.assertEqual(result.returncode, 2)
        self.assertIn("生效后端不是 Mock", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_manual_choice_is_required_for_mock(self) -> None:
        result = self.verify("--mock")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--manual", result.stderr)


if __name__ == "__main__":
    unittest.main()
