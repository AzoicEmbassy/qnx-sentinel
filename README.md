# QNX Sentinel

QNX Sentinel compiles a C target with QNX `qcc`, runs it on a QNX 8.0 QEMU instance over SSH, and collects runtime telemetry.

## Prerequisites

- QNX SDP 8.0 with `qcc` available in your environment
- A running QNX 8.0 QEMU instance reachable over SSH (default `127.0.0.1:2222`)
- Python and `pytest` installed for running test suites

## Project Layout

- `host_cli/` — Host-side CLI runner (`sentinel.py`) and orchestration logic
- `qnx_target/` — QNX C target source code and built binaries (such as `pulse_worker`)

## Run a Test

From `host_cli/`, run the default pulse-worker test:

```bash
python sentinel.py