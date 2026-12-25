import re
import shutil
import subprocess
import sys

REQUIRED_MEMORY_MB = 4096
REQUIRED_CPUS = 2

def run(command):
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=15
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return None

def get_config(key):
    config = run(["minikube", "config", "view"])
    if not config:
        return None

    match = re.search(
        rf"^\s*-?\s*{re.escape(key)}:\s*(\d+)",
        config,
        re.MULTILINE
    )
    return int(match.group(1)) if match else None

def main():
    if not shutil.which("minikube"):
        print("FAIL: Minikube is not installed")
        sys.exit(1)

    memory = get_config("memory")
    cpus = get_config("cpus")

    print(f"Minikube configured memory: {memory} MB")
    print(f"Minikube configured CPUs: {cpus}")

    failed = False

    if memory is None or memory < REQUIRED_MEMORY_MB:
        print("FAIL: Minimum required memory is 4096 MB")
        failed = True
    else:
        print("PASS: Memory requirement satisfied")

    if cpus is None or cpus < REQUIRED_CPUS:
        print("FAIL: Minimum required CPUs is 2")
        failed = True
    else:
        print("PASS: CPU requirement satisfied")

    status = run(["minikube", "status"])
    if status and "host: Running" in status:
        print("PASS: Minikube is running")
    else:
        print("INFO: Minikube is not running")

    if failed:
        sys.exit(1)

    print("SUCCESS: Minikube configuration meets Lab 6 requirements")

if __name__ == "__main__":
    main()
