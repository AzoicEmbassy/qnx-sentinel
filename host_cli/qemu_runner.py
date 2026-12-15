import os
import subprocess

import paramiko


def compile_target(source_dir: str, source_file: str = "pulse_worker.c", output_name: str = "pulse_worker") -> dict:
    """Cross-compiles a C source file using QNX qcc."""
    cmd = ["qcc", "-Vgcc_ntox86_64", "-Wall", "-Wextra", "-O2", "-o", output_name, source_file, "-lslog2"]
    try:
        proc = subprocess.run(cmd, cwd=source_dir, capture_output=True, text=True, check=False)
        return {
            "success": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "binary_path": os.path.join(source_dir, output_name),
        }
    except FileNotFoundError:
        return {
            "success": False,
            "returncode": 127,
            "stdout": "",
            "stderr": "qcc compiler not found. Run qnxsdp-env.bat or source qnxsdp-env.sh first.",
            "binary_path": "",
        }


def run_on_qnx_qemu(
    binary_path: str,
    host: str = "127.0.0.1",
    port: int = 2222,
    username: str = "root",
    password: str = "root",
    remote_dir: str = "/tmp",
    args: str = "50",
) -> dict:
    """Uploads compiled binary to QNX 8.0 QEMU via SFTP, executes it, and harvests pidin + slog2info."""
    binary_name = os.path.basename(binary_path)
    remote_path = f"{remote_dir}/{binary_name}"

    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        ssh.connect(hostname=host, port=port, username=username, password=password, timeout=10, disabled_algorithms={"macs": ["umac-64-etm@openssh.com", "umac-128-etm@openssh.com", "umac-64@openssh.com", "umac-128@openssh.com", "hmac-sha2-512", "hmac-sha2-512-etm@openssh.com"], "ciphers": ["aes128-gcm@openssh.com", "aes256-gcm@openssh.com", "chacha20-poly1305@openssh.com"]})

        # Clear old slog2 buffer entries before test run if supported
        ssh.exec_command("slog2info -c")

        # Upload binary via SFTP
        sftp = ssh.open_sftp()
        sftp.put(binary_path, remote_path)
        sftp.chmod(remote_path, 0o755)
        sftp.close()

        # Execute the QNX binary
        _, stdout, stderr = ssh.exec_command(f"{remote_path} {args}")
        exit_code = stdout.channel.recv_exit_status()
        run_stdout = stdout.read().decode("utf-8", errors="replace").strip()
        run_stderr = stderr.read().decode("utf-8", errors="replace").strip()

        # Harvest QNX system telemetry (pidin & slog2info)
        _, pidin_out, _ = ssh.exec_command("pidin -p " + binary_name + " info 2>/dev/null || pidin a | head -n 15")
        pidin_text = pidin_out.read().decode("utf-8", errors="replace").strip()

        _, slog_out, _ = ssh.exec_command("slog2info | grep -Ev 'io_usb_otg|iousb0' | tail -n 25")
        slog_text = slog_out.read().decode("utf-8", errors="replace").strip()

        return {
            "connected": True,
            "exit_code": exit_code,
            "stdout": run_stdout,
            "stderr": run_stderr,
            "pidin": pidin_text,
            "slog2info": slog_text,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "connected": False,
            "exit_code": -1,
            "stdout": "",
            "stderr": f"SSH/QEMU connection error: {exc}",
            "pidin": "",
            "slog2info": "",
        }
    finally:
        ssh.close()
