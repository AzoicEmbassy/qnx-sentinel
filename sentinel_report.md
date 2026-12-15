
# QNX Sentinel Verification Report

- **Target Binary:** `pulse_worker`
- **Build Success:** `True`
- **QNX Exit Code:** `0`

## Target Output
```json
{"status":"started","cycles":50,"period_ns":10000000}
{"status":"completed","cycles":50,"avg_jitter_ns":619306,"max_jitter_ns":1882749}
```

## Live `slog2info` Telemetry
```
Dec 14 14:33:43.742     qnx_sentinel_probe.1880085            telemetry*     0  Starting QNX pulse telemetry probe for 50 cycles
Dec 14 14:33:44.247     qnx_sentinel_probe.1880085            telemetry      0  Probe complete: avg_jitter=619306 ns, max_jitter=1882749 ns
```

## AI Root-Cause Analysis
> *`GEMINI_API_KEY` not set; showing rule-based QNX telemetry summary.*

### Healthy Execution
- **Target Output:** `{"status":"started","cycles":50,"period_ns":10000000}
{"status":"completed","cycles":50,"avg_jitter_ns":619306,"max_jitter_ns":1882749}`
- **Target Stderr:** `None`
- **`slog2info` Tail:**
```
Dec 14 14:33:43.742     qnx_sentinel_probe.1880085            telemetry*     0  Starting QNX pulse telemetry probe for 50 cycles
Dec 14 14:33:44.247     qnx_sentinel_probe.1880085            telemetry      0  Probe complete: avg_jitter=619306 ns, max_jitter=1882749 ns
```
