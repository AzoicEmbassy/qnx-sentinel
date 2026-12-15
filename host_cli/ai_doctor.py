import os


def analyze_telemetry(code_text: str, build_res: dict, run_res: dict) -> str:
    """Analyzes QNX 8.0 build output, stdout, pidin, and slog2info telemetry."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key:
        try:
            from google import genai

            client = genai.Client(api_key=api_key)
            prompt = (
                "You are a QNX Neutrino 8.0 real-time systems engineer. Diagnose the build/runtime "
                "telemetry below and provide a concise root-cause analysis and C patch if needed.\n\n"
                f"### Source Code\n```c\n{code_text}\n```\n\n"
                f"### Build Result\n{build_res}\n\n"
                f"### Runtime & Telemetry (`stdout`, `stderr`, `pidin`, `slog2info`)\n{run_res}\n"
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            if response.text:
                return response.text
        except Exception as exc:  # noqa: BLE001
            fallback_note = f"> *AI API fallback ({exc}); showing rule-based QNX telemetry summary.*\n\n"
    else:
        fallback_note = "> *`GEMINI_API_KEY` not set; showing rule-based QNX telemetry summary.*\n\n"

    if not build_res.get("success"):
        return (
            f"{fallback_note}### Build Failure\n"
            f"- **Return Code:** `{build_res.get('returncode')}`\n"
            f"- **Error:**\n```\n{build_res.get('stderr', '').strip()}\n```\n"
            "- **Action:** Ensure QNX SDP 8.0 environment variables (`qnxsdp-env.bat`) are sourced in this shell."
        )

    exit_code = run_res.get("exit_code", -1)
    status = "Healthy Execution" if exit_code == 0 else f"Runtime Fault (Exit Code {exit_code})"
    return (
        f"{fallback_note}### {status}\n"
        f"- **Target Output:** `{run_res.get('stdout', '').strip() or 'None'}`\n"
        f"- **Target Stderr:** `{run_res.get('stderr', '').strip() or 'None'}`\n"
        f"- **`slog2info` Tail:**\n```\n{run_res.get('slog2info', '').strip() or 'No slog2 entries'}\n```"
    )
