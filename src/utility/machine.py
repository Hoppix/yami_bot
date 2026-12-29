"""host metrics from /proc and /sys, a container sees the host's values there"""

import shutil
from pathlib import Path

THERMAL_ZONE = Path("/sys/class/thermal/thermal_zone0/temp")


def cpu_temperature_celsius() -> float | None:
    if not THERMAL_ZONE.exists():
        return None
    return int(THERMAL_ZONE.read_text()) / 1000


def load_average_1m() -> float:
    return float(Path("/proc/loadavg").read_text().split()[0])


def memory_used_percent() -> float:
    meminfo = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        name, value = line.split(":", 1)
        meminfo[name] = int(value.split()[0])
    return 100 * (1 - meminfo["MemAvailable"] / meminfo["MemTotal"])


def disk_used_percent(path: str = "/") -> float:
    usage = shutil.disk_usage(path)
    return 100 * usage.used / usage.total


def read_machine_stats() -> dict[str, float | None]:
    return {
        "cpu_temp_c": cpu_temperature_celsius(),
        "load_1m": load_average_1m(),
        "memory_used_percent": memory_used_percent(),
        "disk_used_percent": disk_used_percent(),
    }
