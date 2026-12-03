"""The machine a benchmark ran on, and how busy it was, for its report: each report names its machine and the
load the run met."""

import json
import os
import platform
import subprocess
from importlib.metadata import version


def processor() -> str:
    """The processor's name: macOS's brand string, or what the platform reports."""
    if platform.system() == "Darwin":
        found = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True)
        if found.returncode == 0 and found.stdout.strip():
            return found.stdout.strip()
    return platform.processor() or platform.machine()


def model() -> str | None:
    """The computer's model by name, such as MacBook Air, where the system reports one (macOS), else None."""
    if platform.system() != "Darwin":
        return None
    found = subprocess.run(["system_profiler", "SPHardwareDataType", "-json"], capture_output=True, text=True)
    try:
        return json.loads(found.stdout)["SPHardwareDataType"][0]["machine_name"] or None
    except (json.JSONDecodeError, KeyError, IndexError):
        return None


def machine() -> str:
    """The computer's model where known, the processor and its cores, the system, and the versions of Python
    and the solver."""
    system = f"macOS {platform.mac_ver()[0]}" if platform.system() == "Darwin" else platform.platform()
    name = model()
    return (f"{name + ', ' if name else ''}{processor()}, {os.cpu_count()} cores, {system}, "
            f"Python {platform.python_version()}, OR-Tools {version('ortools')}, PyJobShop {version('pyjobshop')}")


def load() -> float:
    """The system's load average over the last minute: the processes running or waiting to run."""
    return os.getloadavg()[0]


def load_text(start: float, end: float) -> str:
    """The load a run met, for its report: the one-minute load average as it started and as it ended."""
    return f"one-minute load average {start:.2f} as the run started and {end:.2f} as it ended"
