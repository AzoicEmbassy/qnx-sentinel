# QNX Sentinel Verification Report

- **Target Binary:** `sample_fault_demo`
- **Build Success:** `True`
- **QNX Exit Code:** `1`

## Target Output
```json
Fatal QNX IPC error: Bad file descriptor (errno=9)
```

## Live `slog2info` Telemetry
```
Dec 14 14:32:42.534 qnx_sentinel_fault_demo.1761301               faults*     0  FAULT in sample_fault_demo: MsgSendPulse(coid=9999, prio=255) failed with errno=9 (Bad file descriptor)
```

## AI Root-Cause Analysis
> *`GEMINI_API_KEY` not set; showing rule-based QNX telemetry summary.*

### Runtime Fault (Exit Code 1)
- **Target Output:** `None`
- **Target Stderr:** `Fatal QNX IPC error: Bad file descriptor (errno=9)`
- **`slog2info` Tail:**
```
Dec 14 14:32:42.534 qnx_sentinel_fault_demo.1761301               faults*     0  FAULT in sample_fault_demo: MsgSendPulse(coid=9999, prio=255) failed with errno=9 (Bad file descriptor)
```
