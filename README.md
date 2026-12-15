# QNX Sentinel

QNX Sentinel compiles a C target with QNX `qcc`, runs it on a QNX 8.0 QEMU
instance over SSH, and collects runtime telemetry.

## Run a test

From `host_cli/`, run the default pulse-worker test:

```powershell
python sentinel.py
```

To run an existing QNX 8.0 ELF binary without compiling it, pass `--binary`:

```powershell
python sentinel.py --binary ..\qnx_target\pulse_worker --diagnose
```

When diagnosing a prebuilt binary, Sentinel uses the C source passed with
`--source` if that file exists. Otherwise, it supplies a note that the binary
was tested directly. The default SSH target is `127.0.0.1:2222` with the
`root` / `root` credentials; use `--host`, `--port`, `--user`, and `--password`
to override them.

## Tests

Run offline unit tests (the default CI selection):

```powershell
pytest -m "not qemu"
```

Run hardware-in-the-loop tests against a live QNX 8.0 QEMU instance listening
on `127.0.0.1:2222`:

```powershell
pytest -m qemu
```
