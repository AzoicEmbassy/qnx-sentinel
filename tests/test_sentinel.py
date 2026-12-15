import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HOST_CLI = Path(__file__).resolve().parents[1] / "host_cli"
sys.path.insert(0, str(HOST_CLI))

import ai_doctor
import qemu_runner
import sentinel

REPOSITORY_ROOT = HOST_CLI.parent


def test_analyze_telemetry_reports_build_failure_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    report = ai_doctor.analyze_telemetry(
        "int main(void) { return 0; }",
        {"success": False, "returncode": 127, "stderr": "qcc missing"},
        {"exit_code": -1, "stdout": "", "stderr": "", "slog2info": ""},
    )

    assert "Build Failure" in report
    assert "`127`" in report
    assert "qcc missing" in report


def test_analyze_telemetry_reports_healthy_json_output_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    telemetry = '{"status":"completed","avg_jitter_ns":12}'

    report = ai_doctor.analyze_telemetry(
        "int main(void) { return 0; }",
        {"success": True, "returncode": 0, "stderr": ""},
        {"exit_code": 0, "stdout": telemetry, "stderr": "", "slog2info": ""},
    )

    assert "Healthy Execution" in report
    assert json.loads(telemetry)["status"] == "completed"
    assert telemetry in report


def test_analyze_telemetry_reports_runtime_fault_errno_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    telemetry = '{"status":"failed","errno":9}'

    report = ai_doctor.analyze_telemetry(
        "int main(void) { return 1; }",
        {"success": True, "returncode": 0, "stderr": ""},
        {"exit_code": 1, "stdout": telemetry, "stderr": "errno=9", "slog2info": "errno=9"},
    )

    assert "Runtime Fault (Exit Code 1)" in report
    assert "errno=9" in report


def test_compile_target_reports_missing_qcc(monkeypatch, tmp_path):
    def missing_qcc(*args, **kwargs):
        raise FileNotFoundError("qcc")

    monkeypatch.setattr(qemu_runner.subprocess, "run", missing_qcc)

    result = qemu_runner.compile_target(str(tmp_path))

    assert result["success"] is False
    assert result["returncode"] == 127


def test_sentinel_help_lists_binary_argument():
    result = subprocess.run(
        [sys.executable, str(HOST_CLI / "sentinel.py"), "--help"],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "--binary" in result.stdout


def test_sentinel_parser_accepts_binary_argument():
    parser = sentinel.build_parser()
    assert parser.parse_args([]).binary == ""

    args = parser.parse_args(["--binary", "prebuilt.elf"])
    assert args.binary == "prebuilt.elf"


@pytest.mark.parametrize(
    ("source_exists", "expected_code"),
    [
        (True, "int main(void) { return 0; }"),
        (False, "// Prebuilt QNX ELF binary tested directly"),
    ],
)
def test_binary_mode_skips_compile_and_supplies_diagnosis_source(
    monkeypatch, tmp_path, source_exists, expected_code
):
    binary_path = tmp_path / "prebuilt.elf"
    source_path = tmp_path / "source.c"
    report_path = tmp_path / "report.md"
    if source_exists:
        source_path.write_text(expected_code, encoding="utf-8")

    compile_called = False
    diagnosis_inputs = []
    run_inputs = []

    def unexpected_compile(**kwargs):
        nonlocal compile_called
        compile_called = True
        raise AssertionError("Compilation should be skipped for a prebuilt binary")

    monkeypatch.setattr(sentinel, "compile_target", unexpected_compile)
    monkeypatch.setattr(
        sentinel,
        "run_on_qnx_qemu",
        lambda **kwargs: run_inputs.append(kwargs)
        or {
            "connected": True,
            "exit_code": 0,
            "stdout": '{"status":"completed"}',
            "stderr": "",
            "pidin": "",
            "slog2info": "",
        },
    )
    monkeypatch.setattr(
        sentinel,
        "analyze_telemetry",
        lambda code_text, build_res, run_res: diagnosis_inputs.append(
            (code_text, build_res, run_res)
        )
        or "diagnosis",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "sentinel.py",
            "--binary",
            str(binary_path),
            "--source",
            str(source_path),
            "--diagnose",
            "--report",
            str(report_path),
        ],
    )

    with pytest.raises(SystemExit) as exc_info:
        sentinel.main()

    assert exc_info.value.code == 0
    assert compile_called is False
    assert run_inputs[0]["binary_path"] == os.path.abspath(binary_path)
    assert diagnosis_inputs[0][0] == expected_code
    assert diagnosis_inputs[0][1] == {
        "success": True,
        "returncode": 0,
        "stdout": "Skipped compilation (prebuilt binary)",
        "stderr": "",
        "binary_path": os.path.abspath(binary_path),
    }


@pytest.mark.qemu
def test_pulse_worker_runs_on_qnx_qemu(tmp_path):
    source_dir = REPOSITORY_ROOT / "qnx_target"
    build = qemu_runner.compile_target(
        source_dir=str(source_dir),
        source_file="pulse_worker.c",
        output_name=str(tmp_path / "pulse_worker"),
    )
    assert build["success"], build["stderr"]

    result = qemu_runner.run_on_qnx_qemu(
        build["binary_path"],
        host="127.0.0.1",
        port=2222,
    )

    assert result["connected"] is True, result["stderr"]
    assert result["exit_code"] == 0, result["stderr"]
    output_lines = [json.loads(line) for line in result["stdout"].splitlines() if line]
    assert any(line.get("status") == "completed" for line in output_lines)
    completed = next(line for line in output_lines if line.get("status") == "completed")
    assert "avg_jitter_ns" in completed
    assert "qnx_sentinel_probe" in result["slog2info"]


@pytest.mark.qemu
def test_fault_demo_reports_errno_on_qnx_qemu(tmp_path):
    source_dir = REPOSITORY_ROOT / "examples"
    build = qemu_runner.compile_target(
        source_dir=str(source_dir),
        source_file="sample_fault_demo.c",
        output_name=str(tmp_path / "sample_fault_demo"),
    )
    assert build["success"], build["stderr"]

    result = qemu_runner.run_on_qnx_qemu(
        build["binary_path"],
        host="127.0.0.1",
        port=2222,
    )

    assert result["connected"] is True, result["stderr"]
    assert result["exit_code"] != 0
    assert "errno=9" in result["stderr"]
    assert "errno=9" in result["slog2info"]
