import argparse
import os
import sys

from ai_doctor import analyze_telemetry
from qemu_runner import compile_target, run_on_qnx_qemu
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

console = Console()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="QNX Sentinel: Autonomous AI Test & Telemetry Co-Pilot for QNX 8.0")
    parser.add_argument("--source", default="../qnx_target/pulse_worker.c", help="Path to C source file")
    parser.add_argument("--binary", default="", help="Path to a precompiled QNX 8.0 ELF binary (skip compilation)")
    parser.add_argument("--host", default="127.0.0.1", help="QNX QEMU SSH host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=2222, help="QNX QEMU SSH port (default: 2222)")
    parser.add_argument("--user", default="root", help="QNX SSH username (default: root)")
    parser.add_argument("--password", default="root", help="QNX SSH password (default: root)")
    parser.add_argument("--cycles", default="50", help="Number of timer cycles to run")
    parser.add_argument("--diagnose", action="store_true", help="Run AI Root-Cause Doctor on telemetry & logs")
    parser.add_argument("--report", default="../sentinel_report.md", help="Output path for Markdown verification report")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    source_path = os.path.abspath(args.source)

    console.print(Panel.fit("[bold cyan]QNX Sentinel v1.0[/bold cyan] — Autonomous Test & Telemetry Co-Pilot for QNX 8.0"))

    if args.binary:
        binary_path = os.path.abspath(args.binary)
        binary_name = os.path.splitext(os.path.basename(binary_path))[0]
        build_res = {
            "success": True,
            "returncode": 0,
            "stdout": "Skipped compilation (prebuilt binary)",
            "stderr": "",
            "binary_path": binary_path,
        }
        console.print(f"[bold yellow][1/4] Using prebuilt binary[/bold yellow] {binary_path}")
    else:
        source_dir = os.path.dirname(source_path)
        source_file = os.path.basename(source_path)
        binary_name = os.path.splitext(source_file)[0]

        # Step 1: Cross-compile with qcc
        console.print(f"[bold yellow][1/4] Cross-compiling[/bold yellow] {source_file} with qcc...")
        build_res = compile_target(source_dir=source_dir, source_file=source_file, output_name=binary_name)

    if not build_res["success"]:
        console.print(f"[bold red]Build Failed:[/bold red]\n{build_res['stderr']}")
        run_res = {"connected": False, "exit_code": -1, "stdout": "", "stderr": "Skipped due to build failure", "pidin": "", "slog2info": ""}
    else:
        console.print("[bold green]Build Succeeded![/bold green]")

        # Step 2: Deploy & run on QNX 8.0 QEMU
        console.print(f"[bold yellow][2/4] Deploying & executing[/bold yellow] {binary_name} on QNX 8.0 ({args.host}:{args.port})...")
        run_res = run_on_qnx_qemu(
            binary_path=build_res["binary_path"],
            host=args.host,
            port=args.port,
            username=args.user,
            password=args.password,
            args=args.cycles,
        )

    # Step 3: Display Telemetry
    console.print("[bold yellow][3/4] Harvested QNX 8.0 Telemetry:[/bold yellow]")
    console.print(Panel(run_res["stdout"] or run_res["stderr"] or "No stdout", title="Target Output"))
    if run_res["slog2info"]:
        console.print(Panel(run_res["slog2info"], title="slog2info Logs"))

    # Step 4: AI Root-Cause Analysis
    diagnosis = ""
    if args.diagnose or run_res["exit_code"] != 0 or not build_res["success"]:
        console.print("[bold yellow][4/4] Running AI Root-Cause Doctor...[/bold yellow]")
        if args.binary and not os.path.isfile(source_path):
            code_text = "// Prebuilt QNX ELF binary tested directly"
        else:
            with open(source_path, "r", encoding="utf-8") as f:
                code_text = f.read()
        diagnosis = analyze_telemetry(code_text, build_res, run_res)
        console.print(Panel(Markdown(diagnosis), title="AI Root-Cause & Patch Report", border_style="cyan"))

    # Write Markdown Report
    report_path = os.path.abspath(args.report)
    with open(report_path, "w", encoding="utf-8") as rep:
        rep.write("# QNX Sentinel Verification Report\n\n")
        rep.write(f"- **Target Binary:** `{binary_name}`\n")
        rep.write(f"- **Build Success:** `{build_res['success']}`\n")
        rep.write(f"- **QNX Exit Code:** `{run_res['exit_code']}`\n\n")
        rep.write(f"## Target Output\n```json\n{run_res['stdout'] or run_res['stderr']}\n```\n\n")
        rep.write(f"## Live `slog2info` Telemetry\n```\n{run_res['slog2info']}\n```\n\n")
        if diagnosis:
            rep.write(f"## AI Root-Cause Analysis\n{diagnosis}\n")

    console.print(f"[bold green]Report saved to:[/bold green] {report_path}")
    sys.exit(0 if (build_res["success"] and run_res["exit_code"] == 0) else 1)


if __name__ == "__main__":
    main()
