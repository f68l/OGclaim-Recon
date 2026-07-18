#!/usr/bin/env python3
"""OGclaim - cyber-styled public-data OSINT console.

Branding: by f68l | discord.gg/ofclam | STATION!
Based on the original GhostTrack project by HunxByts.
Use only for lawful, authorized research involving public information.
"""

from __future__ import annotations

import json
import os
import platform
import random
import re
import socket
import subprocess
import sys
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone as dt_timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote, urlparse

def ensure_dependencies() -> None:
    """Offer to install the few external packages required by this single-file build."""
    required = {
        "requests": "requests",
        "phonenumbers": "phonenumbers",
        "rich": "rich",
    }
    missing: list[str] = []
    for module, package in required.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(package)

    if not missing:
        return

    print("[OGclaim] Missing dependencies: " + ", ".join(missing))
    if not sys.stdin.isatty():
        print(
            "Install them with: "
            + sys.executable
            + " -m pip install "
            + " ".join(missing)
        )
        raise SystemExit(1)

    answer = input("Install missing dependencies now? [Y/n]: ").strip().lower()
    if answer not in {"", "y", "yes"}:
        print(
            "Install them later with: "
            + sys.executable
            + " -m pip install "
            + " ".join(missing)
        )
        raise SystemExit(1)

    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", *missing]
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"[OGclaim] Dependency installation failed: {exc}")
        raise SystemExit(1) from exc


ensure_dependencies()

import phonenumbers
import requests
from phonenumbers import carrier, geocoder, timezone
from rich import box
from rich.align import Align
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.status import Status
from rich.table import Table
from rich.text import Text

APP_NAME = "OGclaim"
VERSION = "4.2"
AUTHOR = "f68l"
COMMUNITY = "discord.gg/ofclam"
SIGNATURE = f"by {AUTHOR}  //  {COMMUNITY}  //  STATION!"
REQUEST_TIMEOUT = 10
WEBHOOK_TIMEOUT = 6
EXPORT_DIR = Path("ogclaim_results")
CONFIG_PATH = Path("ogclaim_config.json")

console = Console(highlight=False)

NEON = "bright_green"
CYAN = "bright_cyan"
MAGENTA = "bright_magenta"
MUTED = "grey62"
DANGER = "bright_red"
WARN = "yellow"
WHITE = "bright_white"

BANNER = r"""
  ██████╗  ██████╗  ██████╗██╗      █████╗ ██╗███╗   ███╗
 ██╔═══██╗██╔════╝ ██╔════╝██║     ██╔══██╗██║████╗ ████║
 ██║   ██║██║  ███╗██║     ██║     ███████║██║██╔████╔██║
 ██║   ██║██║   ██║██║     ██║     ██╔══██║██║██║╚██╔╝██║
 ╚██████╔╝╚██████╔╝╚██████╗███████╗██║  ██║██║██║ ╚═╝ ██║
  ╚═════╝  ╚═════╝  ╚═════╝╚══════╝╚═╝  ╚═╝╚═╝╚═╝     ╚═╝
"""

SOCIAL_SITES = [
    ("GitHub", "https://github.com/{}"),
    ("Instagram", "https://www.instagram.com/{}/"),
    ("TikTok", "https://www.tiktok.com/@{}"),
    ("Twitch", "https://www.twitch.tv/{}"),
    ("Reddit", "https://www.reddit.com/user/{}"),
    ("Pinterest", "https://www.pinterest.com/{}/"),
    ("Medium", "https://medium.com/@{}"),
    ("SoundCloud", "https://soundcloud.com/{}"),
    ("Telegram", "https://t.me/{}"),
    ("YouTube", "https://www.youtube.com/@{}"),
    ("Behance", "https://www.behance.net/{}"),
    ("Dribbble", "https://dribbble.com/{}"),
    ("Product Hunt", "https://www.producthunt.com/@{}"),
    ("Flickr", "https://www.flickr.com/people/{}"),
]

DEFAULT_CONFIG: dict[str, Any] = {
    "sound_enabled": True,
    "webhook_enabled": False,
    "webhook_url": "",
    "webhook_include_targets": False,
}

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            f"AppleWebKit/537.36 Chrome/124 Safari/537.36 {APP_NAME}/{VERSION}"
        )
    }
)

CONFIG: dict[str, Any] = {}
SESSION_ID = f"OG-{random.randrange(0x100000, 0xFFFFFF):06X}"
EVENT_LOG: deque[str] = deque(maxlen=7)
PRIVACY_REPORT: dict[str, Any] = {}
PRIVACY_CHECK_MONOTONIC = 0.0


def utc_now() -> str:
    return datetime.now(dt_timezone.utc).isoformat(timespec="seconds")


def log_event(message: str) -> None:
    EVENT_LOG.appendleft(f"{datetime.now().strftime('%H:%M:%S')}  {message}")


def load_config() -> dict[str, Any]:
    config = DEFAULT_CONFIG.copy()
    if CONFIG_PATH.exists():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for key in DEFAULT_CONFIG:
                    if key in loaded:
                        config[key] = loaded[key]
        except (OSError, json.JSONDecodeError):
            log_event("CONFIG parse failed; defaults loaded")

    environment_url = os.getenv("OGCLAIM_WEBHOOK_URL", "").strip()
    if environment_url:
        config["webhook_url"] = environment_url
        config["webhook_enabled"] = True
    return config


def save_config() -> bool:
    try:
        CONFIG_PATH.write_text(json.dumps(CONFIG, indent=2), encoding="utf-8")
        return True
    except OSError as exc:
        show_error(f"Could not save configuration: {exc}", notify=False)
        return False


def clear() -> None:
    if os.name == "nt":
        os.system("cls")
    elif sys.stdout.isatty() and os.getenv("TERM"):
        os.system("clear")
    else:
        console.print("\033[2J\033[H", end="")


def sound(kind: str = "command") -> None:
    """Play a short Windows-native sound; use terminal bell elsewhere."""
    if not CONFIG.get("sound_enabled", True):
        return

    if os.name == "nt":
        try:
            import winsound

            aliases = {
                "startup": winsound.MB_ICONASTERISK,
                "command": winsound.MB_OK,
                "success": winsound.MB_ICONASTERISK,
                "warning": winsound.MB_ICONEXCLAMATION,
                "error": winsound.MB_ICONHAND,
                "exit": winsound.MB_OK,
            }
            winsound.MessageBeep(aliases.get(kind, winsound.MB_OK))
            return
        except (ImportError, RuntimeError):
            pass

    # Cross-platform fallback. Most terminal emulators map this to a short alert.
    try:
        sys.stdout.write("\a")
        sys.stdout.flush()
    except OSError:
        pass


VPN_INTERFACE_MARKERS = (
    "vpn",
    "tun",
    "tap",
    "wintun",
    "wireguard",
    "wg",
    "nordlynx",
    "proton",
    "mullvad",
    "openvpn",
    "surfshark",
    "expressvpn",
    "cyberghost",
    "windscribe",
    "tailscale",
    "zerotier",
    "private internet access",
    "hotspot shield",
    "hide.me",
)

PROXY_ENV_KEYS = (
    "HTTPS_PROXY",
    "HTTP_PROXY",
    "ALL_PROXY",
    "https_proxy",
    "http_proxy",
    "all_proxy",
)


def _run_probe(command: list[str], timeout: float = 3.5) -> str:
    """Run a local, read-only network probe without opening a shell."""
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            check=False,
            creationflags=(
                subprocess.CREATE_NO_WINDOW
                if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW")
                else 0
            ),
        )
        return (completed.stdout or "") + "\n" + (completed.stderr or "")
    except (OSError, subprocess.SubprocessError):
        return ""


def _active_interface_names() -> list[str]:
    names: set[str] = set()

    if os.name == "nt":
        output = _run_probe(["ipconfig", "/all"])
        for block in re.split(r"\r?\n\s*\r?\n", output):
            if not block.strip() or "media disconnected" in block.lower():
                continue
            first = block.strip().splitlines()[0].strip().rstrip(":")
            if "adapter" in first.lower() and re.search(
                r"IPv4 Address|IPv6 Address|Autoconfiguration IPv4", block, re.I
            ):
                names.add(first)
    else:
        output = _run_probe(["ip", "-o", "link", "show", "up"])
        for line in output.splitlines():
            match = re.match(r"\d+:\s+([^:@]+)", line)
            if match:
                names.add(match.group(1).strip())

        if not names and Path("/sys/class/net").exists():
            for interface_path in Path("/sys/class/net").iterdir():
                try:
                    if (interface_path / "operstate").read_text(encoding="utf-8").strip() == "up":
                        names.add(interface_path.name)
                except OSError:
                    continue

        if not names and platform.system() == "Darwin":
            output = _run_probe(["ifconfig"])
            current = ""
            for line in output.splitlines():
                if line and not line[0].isspace() and ":" in line:
                    current = line.split(":", 1)[0].strip()
                if current and "status: active" in line.lower():
                    names.add(current)

    if not names:
        try:
            for _index, name in socket.if_nameindex():
                if name:
                    names.add(name.strip())
        except (OSError, AttributeError):
            pass

    return sorted(names, key=str.lower)


def _windows_ras_connections() -> list[str]:
    if os.name != "nt":
        return []
    output = _run_probe(["rasdial"])
    lowered = output.lower()
    if not output.strip() or "no connections" in lowered or "keine verbindungen" in lowered:
        return []
    ignored = {
        "command completed successfully.",
        "der befehl wurde erfolgreich ausgeführt.",
        "remote access connections",
    }
    connections = []
    for line in output.splitlines():
        text = line.strip()
        if text and not set(text) <= {"-"} and text.lower() not in ignored:
            connections.append(text)
    return connections[:6]


def _public_network_probe() -> tuple[bool, str, list[str], str]:
    """Return connectivity, public IP, remote privacy signals, and any error."""
    signals: list[str] = []
    try:
        response = SESSION.get("https://ipwho.is/", timeout=6)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or payload.get("success") is False:
            raise ValueError(str(payload.get("message", "unexpected response")))

        public_ip = str(payload.get("ip", "UNKNOWN"))
        security = payload.get("security")
        if isinstance(security, dict):
            for key in ("vpn", "proxy", "tor", "anonymous"):
                if security.get(key) is True:
                    signals.append(f"remote security flag: {key}")

        connection = payload.get("connection")
        if isinstance(connection, dict):
            connection_type = str(connection.get("type", "")).lower()
            if any(marker in connection_type for marker in ("vpn", "proxy", "relay")):
                signals.append(f"remote connection type: {connection_type}")

        return True, public_ip, signals, ""
    except (requests.RequestException, ValueError, json.JSONDecodeError) as primary_error:
        try:
            response = SESSION.get("https://api.ipify.org?format=json", timeout=5)
            response.raise_for_status()
            payload = response.json()
            return True, str(payload.get("ip", "UNKNOWN")), [], f"privacy metadata unavailable: {primary_error}"
        except (requests.RequestException, ValueError, json.JSONDecodeError) as fallback_error:
            return False, "UNRESOLVED", [], str(fallback_error)


def check_privacy_tunnel() -> dict[str, Any]:
    """Detect visible VPN/secure-proxy indicators and fail closed when none exist."""
    global PRIVACY_CHECK_MONOTONIC
    interface_names = _active_interface_names()
    matching_interfaces = [
        name
        for name in interface_names
        if any(marker in name.lower() for marker in VPN_INTERFACE_MARKERS)
    ]
    ras_connections = _windows_ras_connections()
    proxy_variables = [key for key in PROXY_ENV_KEYS if os.getenv(key, "").strip()]
    connected, public_ip, remote_signals, probe_error = _public_network_probe()

    signals: list[str] = []
    signals.extend(f"active interface: {name}" for name in matching_interfaces)
    signals.extend(f"Windows RAS: {name}" for name in ras_connections)
    if connected:
        signals.extend(f"active proxy route: {key}" for key in proxy_variables)
    signals.extend(remote_signals)

    detected = bool(signals)
    if detected:
        verdict = "VERIFIED"
        message = "A VPN, tunnel, or secure-proxy indicator is active."
    elif not connected:
        verdict = "UNVERIFIED"
        message = "Internet access or public network state could not be verified."
    else:
        verdict = "BLOCKED"
        message = "No active VPN, tunnel, or secure-proxy indicator was detected."

    PRIVACY_CHECK_MONOTONIC = time.monotonic()
    return {
        "detected": detected,
        "verdict": verdict,
        "message": message,
        "internet": connected,
        "public_ip": public_ip,
        "signals": signals,
        "interfaces_checked": interface_names,
        "probe_error": probe_error,
        "checked_at": utc_now(),
    }


def _animated_injection(label: str, *, duration: float = 0.34) -> None:
    frames = ("░░░░░░░░░░", "██░░░░░░░░", "████░░░░░░", "██████░░░░", "████████░░", "██████████")
    for index, frame in enumerate(frames):
        percent = index * 20
        console.print(
            f"\r[{CYAN}]INJECTING[/] [{NEON}]{frame}[/] [{WHITE}]{percent:>3}%[/]  [{MUTED}]{label}[/]",
            end="",
        )
        time.sleep(duration / len(frames))
    console.print(
        f"\r[bold {NEON}]INJECTED[/]  [{NEON}]██████████[/] [{WHITE}]100%[/]  [{CYAN}]{label}[/]"
    )
    sound("success")


def _show_privacy_gate_failure(report: dict[str, Any]) -> None:
    sound("error")
    details = [
        f"[{DANGER}]STARTUP DENIED[/]",
        "",
        report.get("message", "Privacy tunnel verification failed."),
        "",
        f"Public IP: {report.get('public_ip', 'UNRESOLVED')}",
        f"Internet probe: {'ONLINE' if report.get('internet') else 'FAILED'}",
        "",
        "Connect a VPN or configure an intentional secure proxy, then launch OGclaim again.",
        "Detection is best-effort and can miss custom tunnel configurations.",
    ]
    if report.get("probe_error"):
        details.append(f"Probe note: {str(report['probe_error'])[:180]}")
    console.print(
        Panel(
            "\n".join(details),
            border_style=DANGER,
            title=f"[bold {DANGER}]PRIVACY GATE // {report.get('verdict', 'BLOCKED')}[/]",
            box=box.DOUBLE_EDGE,
        )
    )

    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(
                0,
                "OGclaim did not start because no active VPN, tunnel, or secure proxy was detected.\n\n"
                "Connect your privacy layer and start OGclaim again.",
                "OGclaim Privacy Gate",
                0x10,
            )
        except (AttributeError, OSError):
            pass


def runtime_privacy_gate(max_age_seconds: float = 30.0) -> bool:
    """Recheck the privacy layer periodically while the console is running."""
    global PRIVACY_REPORT
    age = time.monotonic() - PRIVACY_CHECK_MONOTONIC
    if PRIVACY_REPORT.get("detected") and age <= max_age_seconds:
        return True

    with Status(f"[{CYAN}]Verifying that the privacy tunnel is still injected...[/]", spinner="dots", console=console):
        PRIVACY_REPORT = check_privacy_tunnel()

    if PRIVACY_REPORT.get("detected"):
        log_event("PRIVACY runtime gate verified")
        return True

    log_event("PRIVACY runtime gate lost")
    notify(
        "privacy_gate_lost",
        "runtime",
        "warning",
        {
            "verdict": PRIVACY_REPORT.get("verdict", "BLOCKED"),
            "public_ip": (
                PRIVACY_REPORT.get("public_ip", "UNRESOLVED")
                if CONFIG.get("webhook_include_targets")
                else "REDACTED"
            ),
            "message": PRIVACY_REPORT.get("message", "Privacy signal lost"),
        },
    )
    _show_privacy_gate_failure(PRIVACY_REPORT)
    return False


def privacy_check_screen() -> None:
    global PRIVACY_REPORT
    header("PRIVACY TUNNEL VERIFICATION")
    with Status(f"[{CYAN}]Rechecking local and public network indicators...[/]", spinner="dots", console=console):
        PRIVACY_REPORT = check_privacy_tunnel()

    rows = [
        ("Gate verdict", PRIVACY_REPORT.get("verdict", "UNKNOWN")),
        ("Internet", "ONLINE" if PRIVACY_REPORT.get("internet") else "FAILED"),
        ("Public IP", PRIVACY_REPORT.get("public_ip", "UNRESOLVED")),
        ("Detected signals", len(PRIVACY_REPORT.get("signals", []))),
        ("Checked at", PRIVACY_REPORT.get("checked_at", "—")),
    ]
    render_table("PRIVACY GATE", rows)
    signals = PRIVACY_REPORT.get("signals", [])
    if signals:
        console.print(Panel("\n".join(f"• {item}" for item in signals), border_style=NEON, title="[bold]ACTIVE SIGNALS[/]"))
    else:
        console.print(Panel(PRIVACY_REPORT.get("message", "No signal detected."), border_style=DANGER, title="[bold]NO PRIVACY SIGNAL[/]"))


def mask_secret(value: str) -> str:
    if not value:
        return "NOT CONFIGURED"
    if len(value) <= 18:
        return "•" * len(value)
    return f"{value[:12]}...{value[-6:]}"


def webhook_is_discord(url: str) -> bool:
    host = urlparse(url).netloc.lower()
    return "discord.com" in host or "discordapp.com" in host


def validate_webhook_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def sanitize_details(details: dict[str, Any] | None) -> dict[str, str]:
    if not details:
        return {}
    clean: dict[str, str] = {}
    for key, value in details.items():
        text = str(value).replace("\n", " ").strip()
        clean[str(key)[:64]] = text[:500]
    return clean


def build_webhook_payload(
    event: str,
    command: str,
    status: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    clean = sanitize_details(details)
    base = {
        "app": APP_NAME,
        "version": VERSION,
        "session_id": SESSION_ID,
        "event": event,
        "command": command,
        "status": status,
        "timestamp": utc_now(),
        "host": socket.gethostname(),
        "details": clean,
    }

    url = str(CONFIG.get("webhook_url", ""))
    if not webhook_is_discord(url):
        return base

    colors = {"started": 0x00FFFF, "success": 0x00FF66, "warning": 0xFFD000, "error": 0xFF2244}
    fields = [
        {"name": "Command", "value": command or "system", "inline": True},
        {"name": "Status", "value": status.upper(), "inline": True},
        {"name": "Session", "value": SESSION_ID, "inline": True},
    ]
    for key, value in clean.items():
        fields.append({"name": key.replace("_", " ").title(), "value": value or "—", "inline": False})

    return {
        "username": APP_NAME,
        "allowed_mentions": {"parse": []},
        "embeds": [
            {
                "title": f"{APP_NAME} // {event}",
                "description": "Authorized public-data research event.",
                "color": colors.get(status, 0x00FFFF),
                "fields": fields[:25],
                "timestamp": base["timestamp"],
                "footer": {"text": f"{APP_NAME} v{VERSION} • by {AUTHOR} • {COMMUNITY}"},
            }
        ],
    }


def send_webhook(
    event: str,
    command: str,
    status: str,
    details: dict[str, Any] | None = None,
    *,
    force: bool = False,
) -> tuple[bool, str]:
    url = str(CONFIG.get("webhook_url", "")).strip()
    if not url or (not force and not CONFIG.get("webhook_enabled", False)):
        return False, "Webhook disabled"
    if not validate_webhook_url(url):
        return False, "Invalid webhook URL"

    try:
        response = SESSION.post(
            url,
            json=build_webhook_payload(event, command, status, details),
            timeout=WEBHOOK_TIMEOUT,
        )
        if 200 <= response.status_code < 300:
            return True, f"HTTP {response.status_code}"
        return False, f"HTTP {response.status_code}: {response.text[:160]}"
    except requests.RequestException as exc:
        return False, str(exc)


def notify(
    event: str,
    command: str,
    status: str,
    details: dict[str, Any] | None = None,
) -> None:
    ok, message = send_webhook(event, command, status, details)
    if CONFIG.get("webhook_enabled") and not ok and message != "Webhook disabled":
        log_event(f"WEBHOOK failed: {message[:60]}")


def header(subtitle: str = "CYBER INTELLIGENCE OPERATIONS CONSOLE") -> None:
    clear()
    webhook_state = "LINKED" if CONFIG.get("webhook_enabled") and CONFIG.get("webhook_url") else "OFFLINE"
    webhook_style = NEON if webhook_state == "LINKED" else MUTED
    sound_state = "ARMED" if CONFIG.get("sound_enabled") else "MUTED"
    sound_style = CYAN if CONFIG.get("sound_enabled") else MUTED

    title = Text(BANNER, style=NEON)
    title.append(f"\n  v{VERSION}  //  {subtitle}\n", style=f"bold {CYAN}")
    title.append(f"  {SIGNATURE}\n", style=f"bold {MAGENTA}")
    title.append("  AUTHORIZED PUBLIC-DATA RESEARCH ONLY", style=f"bold {WARN}")
    console.print(Panel(Align.center(title), border_style=CYAN, box=box.DOUBLE_EDGE))

    privacy_state = PRIVACY_REPORT.get("verdict", "PENDING")
    privacy_style = NEON if privacy_state == "VERIFIED" else DANGER if privacy_state in {"BLOCKED", "UNVERIFIED"} else WARN

    status_grid = Table.grid(expand=True)
    status_grid.add_column(justify="left")
    status_grid.add_column(justify="center")
    status_grid.add_column(justify="center")
    status_grid.add_column(justify="center")
    status_grid.add_column(justify="right")
    status_grid.add_row(
        f"[{MAGENTA}]SESSION[/] [{WHITE}]{SESSION_ID}[/]",
        f"[{CYAN}]SOUND[/] [{sound_style}]{sound_state}[/]",
        f"[{CYAN}]WEBHOOK[/] [{webhook_style}]{webhook_state}[/]",
        f"[{CYAN}]VPN GATE[/] [{privacy_style}]{privacy_state}[/]",
        f"[{MAGENTA}]HOST[/] [{WHITE}]{socket.gethostname()}[/]",
    )
    console.print(Panel(status_grid, border_style=MAGENTA, box=box.SQUARE))


def boot_sequence() -> bool:
    global PRIVACY_REPORT
    clear()
    sound("startup")
    boot_title = Text()
    boot_title.append("OGclaim // SECURE INJECTION LOADER\n", style=f"bold {NEON}")
    boot_title.append(SIGNATURE, style=f"bold {MAGENTA}")
    console.print(Panel(Align.center(boot_title), border_style=CYAN, box=box.DOUBLE_EDGE))

    _animated_injection("operator identity matrix")
    _animated_injection("public intelligence modules")
    _animated_injection("command audio event bus")
    _animated_injection("webhook notification channel")

    console.print(f"\n[bold {CYAN}]SCANNING[/]  privacy tunnel and public network edge...")
    with Status(f"[{CYAN}]Inspecting VPN adapters, RAS links, proxy routes, and network metadata...[/]", spinner="aesthetic", console=console):
        PRIVACY_REPORT = check_privacy_tunnel()

    if not PRIVACY_REPORT.get("detected", False):
        log_event(f"PRIVACY GATE {PRIVACY_REPORT.get('verdict', 'BLOCKED')}")
        notify(
            "privacy_gate_blocked",
            "startup",
            "warning",
            {
                "verdict": PRIVACY_REPORT.get("verdict", "BLOCKED"),
                "internet": PRIVACY_REPORT.get("internet", False),
                "public_ip": (
                    PRIVACY_REPORT.get("public_ip", "UNRESOLVED")
                    if CONFIG.get("webhook_include_targets")
                    else "REDACTED"
                ),
                "message": PRIVACY_REPORT.get("message", "No privacy signal detected"),
            },
        )
        _show_privacy_gate_failure(PRIVACY_REPORT)
        return False

    signals = PRIVACY_REPORT.get("signals", [])
    console.print(
        f"[bold {NEON}]VPN/PROXY INJECTED[/]  "
        f"[{WHITE}]{len(signals)} active signal(s)[/]  "
        f"[{MUTED}]public edge {PRIVACY_REPORT.get('public_ip', 'UNKNOWN')}[/]"
    )
    for signal in signals[:4]:
        console.print(f"  [{NEON}]✓[/] [{CYAN}]{signal}[/]")

    _animated_injection("secured operator session", duration=0.28)
    log_event("SYSTEM boot completed with privacy gate verified")
    time.sleep(0.2)
    return True


def pause() -> None:
    try:
        Prompt.ask(f"\n[{MUTED}]Press ENTER to return to the command deck[/]")
    except EOFError:
        pass


def show_error(message: str, *, command: str = "system", notify: bool = True) -> None:
    sound("error")
    console.print(Panel(f"[bold {DANGER}]FAULT[/]\n{message}", border_style=DANGER, title="[bold]ERROR[/]"))
    log_event(f"ERROR {command}: {message[:55]}")
    if notify:
        globals()["notify"]("command_error", command, "error", {"message": message})


def show_notice(message: str, title: str = "SYSTEM") -> None:
    console.print(Panel(message, border_style=CYAN, title=f"[bold]{title}[/]"))


def show_success(message: str, *, command: str = "system") -> None:
    sound("success")
    console.print(Panel(message, border_style=NEON, title="[bold bright_green]COMPLETE[/]"))
    log_event(f"SUCCESS {command}")


def nested(data: dict[str, Any], *keys: str, default: Any = "—") -> Any:
    current: Any = data
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current if current not in (None, "") else default


def render_table(title: str, rows: list[tuple[str, Any]]) -> None:
    table = Table(
        title=f"[bold {NEON}]{title}[/]",
        box=box.HEAVY_EDGE,
        border_style=CYAN,
        header_style=f"bold {MAGENTA}",
        expand=True,
        row_styles=["", "on grey7"],
    )
    table.add_column("DATA NODE", style=f"bold {CYAN}", width=25)
    table.add_column("INTELLIGENCE", style=WHITE)
    for label, value in rows:
        table.add_row(label.upper(), str(value))
    console.print(table)


def export_result(kind: str, data: Any) -> str | None:
    if not Confirm.ask(f"[{CYAN}]Write this result to a local JSON file?[/]", default=False):
        return None
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = EXPORT_DIR / f"{kind}_{stamp}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    console.print(f"[{NEON}]FILE WRITTEN[/]  {path.resolve()}")
    log_event(f"EXPORT {path.name}")
    return str(path.resolve())


def fetch_json(url: str) -> dict[str, Any]:
    response = SESSION.get(url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("The remote service returned an unexpected data format.")
    return payload


def target_detail(value: str) -> dict[str, str]:
    if CONFIG.get("webhook_include_targets", False):
        return {"target": value}
    return {}


def ip_lookup() -> None:
    command = "scan-ip"
    header("IP INTELLIGENCE MODULE")
    target = Prompt.ask(f"[{CYAN}]TARGET IP OR HOST[/]").strip()
    if not target:
        show_error("No target was entered.", command=command)
        return

    log_event(f"RUN {command}")
    notify("command_started", command, "started", target_detail(target))
    try:
        with Status(f"[{CYAN}]Querying public network intelligence...[/]", spinner="dots12", console=console):
            payload = fetch_json(f"https://ipwho.is/{quote(target, safe='.:')}")
        if payload.get("success") is False:
            raise ValueError(str(payload.get("message", "The IP target could not be resolved.")))

        lat = payload.get("latitude")
        lon = payload.get("longitude")
        maps = f"https://www.google.com/maps?q={lat},{lon}" if lat is not None and lon is not None else "—"

        rows = [
            ("Query", payload.get("ip", target)),
            ("IP type", payload.get("type", "—")),
            ("Country", payload.get("country", "—")),
            ("Country code", payload.get("country_code", "—")),
            ("Region", payload.get("region", "—")),
            ("City", payload.get("city", "—")),
            ("Postal code", payload.get("postal", "—")),
            ("Continent", payload.get("continent", "—")),
            ("Coordinates", f"{lat}, {lon}" if lat is not None and lon is not None else "—"),
            ("Map", maps),
            ("EU", payload.get("is_eu", "—")),
            ("Calling code", payload.get("calling_code", "—")),
            ("ASN", nested(payload, "connection", "asn")),
            ("Organization", nested(payload, "connection", "org")),
            ("ISP", nested(payload, "connection", "isp")),
            ("Domain", nested(payload, "connection", "domain")),
            ("Timezone", nested(payload, "timezone", "id")),
            ("UTC", nested(payload, "timezone", "utc")),
            ("Local time", nested(payload, "timezone", "current_time")),
        ]
        render_table("IP PROFILE ACQUIRED", rows)
        console.print(f"[{WARN}]ACCURACY NOTICE:[/] IP geolocation is approximate and is not a precise device location.")
        export_result("ip", payload)
        details = {
            **target_detail(target),
            "country": payload.get("country", "—"),
            "city": payload.get("city", "—"),
            "isp": nested(payload, "connection", "isp"),
        }
        notify("command_completed", command, "success", details)
        show_success("Public IP intelligence profile completed.", command=command)
    except (requests.RequestException, ValueError, json.JSONDecodeError) as exc:
        show_error(f"IP intelligence request failed: {exc}", command=command)


def own_ip() -> None:
    command = "my-ip"
    header("NETWORK IDENTITY MODULE")
    log_event(f"RUN {command}")
    notify("command_started", command, "started")
    try:
        with Status(f"[{CYAN}]Resolving public network edge...[/]", spinner="aesthetic", console=console):
            payload = fetch_json("https://api.ipify.org?format=json")
        public_ip = payload.get("ip", "—")
        rows = [
            ("Public IP", public_ip),
            ("Hostname", socket.gethostname()),
            ("Operating system", platform.system()),
            ("OS release", platform.release()),
            ("Architecture", platform.machine()),
            ("Python", platform.python_version()),
        ]
        render_table("LOCAL CLIENT / PUBLIC EDGE", rows)
        export_result("own_ip", {"public_ip": public_ip, "hostname": socket.gethostname()})
        details = {"host": socket.gethostname(), "platform": platform.system()}
        if CONFIG.get("webhook_include_targets", False):
            details["public_ip"] = public_ip
        notify("command_completed", command, "success", details)
        show_success("Network identity snapshot completed.", command=command)
    except (requests.RequestException, ValueError, json.JSONDecodeError) as exc:
        show_error(f"The public IP could not be retrieved: {exc}", command=command)


def phone_type_name(number_type: int) -> str:
    labels = {
        phonenumbers.PhoneNumberType.FIXED_LINE: "Fixed line",
        phonenumbers.PhoneNumberType.MOBILE: "Mobile",
        phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "Fixed line or mobile",
        phonenumbers.PhoneNumberType.TOLL_FREE: "Toll free",
        phonenumbers.PhoneNumberType.PREMIUM_RATE: "Premium rate",
        phonenumbers.PhoneNumberType.SHARED_COST: "Shared cost",
        phonenumbers.PhoneNumberType.VOIP: "VoIP",
        phonenumbers.PhoneNumberType.PERSONAL_NUMBER: "Personal number",
        phonenumbers.PhoneNumberType.PAGER: "Pager",
        phonenumbers.PhoneNumberType.UAN: "UAN",
        phonenumbers.PhoneNumberType.VOICEMAIL: "Voicemail",
        phonenumbers.PhoneNumberType.UNKNOWN: "Unknown",
    }
    return labels.get(number_type, "Unknown")


def phone_lookup() -> None:
    command = "scan-phone"
    header("PHONE METADATA MODULE")
    raw_number = Prompt.ask(f"[{CYAN}]PHONE NUMBER[/] [grey62](example: +49...)[/]").strip()
    region = Prompt.ask(f"[{CYAN}]DEFAULT REGION FOR LOCAL NUMBERS[/]", default="US").strip().upper()
    if not raw_number:
        show_error("No phone number was entered.", command=command)
        return

    log_event(f"RUN {command}")
    notify("command_started", command, "started", target_detail(raw_number))
    try:
        parsed = phonenumbers.parse(raw_number, region or "US")
        timezones = ", ".join(timezone.time_zones_for_number(parsed)) or "—"
        result = {
            "input": raw_number,
            "region_code": phonenumbers.region_code_for_number(parsed) or "—",
            "location": geocoder.description_for_number(parsed, "en") or "—",
            "carrier": carrier.name_for_number(parsed, "en") or "—",
            "timezones": list(timezone.time_zones_for_number(parsed)),
            "valid": phonenumbers.is_valid_number(parsed),
            "possible": phonenumbers.is_possible_number(parsed),
            "number_type": phone_type_name(phonenumbers.number_type(parsed)),
            "international": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
            "e164": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164),
            "national": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL),
            "country_code": parsed.country_code,
            "national_number": parsed.national_number,
        }
        rows = [
            ("Location / numbering area", result["location"]),
            ("Region code", result["region_code"]),
            ("Timezone", timezones),
            ("Carrier hint", result["carrier"]),
            ("Number type", result["number_type"]),
            ("Valid", result["valid"]),
            ("Possible", result["possible"]),
            ("International", result["international"]),
            ("E.164", result["e164"]),
            ("National", result["national"]),
            ("Country calling code", result["country_code"]),
            ("National number", result["national_number"]),
        ]
        render_table("PHONE PROFILE ACQUIRED", rows)
        console.print(
            f"[{WARN}]REALITY CHECK:[/] This module does not locate a device and cannot reveal a subscriber name or live position."
        )
        export_result("phone", result)
        details = {
            **target_detail(raw_number),
            "region": result["region_code"],
            "type": result["number_type"],
            "valid": result["valid"],
        }
        notify("command_completed", command, "success", details)
        show_success("Phone metadata profile completed.", command=command)
    except phonenumbers.NumberParseException as exc:
        show_error(f"The phone number could not be parsed: {exc}", command=command)


def check_username_site(site: tuple[str, str], username: str) -> dict[str, Any]:
    name, template = site
    url = template.format(username)
    try:
        response = SESSION.get(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)
        if response.status_code == 404:
            status = "NOT FOUND"
            style = MUTED
        elif response.status_code in (401, 403, 429):
            status = "BLOCKED / UNKNOWN"
            style = WARN
        elif 200 <= response.status_code < 300:
            status = "POSSIBLE MATCH"
            style = NEON
        else:
            status = f"UNKNOWN ({response.status_code})"
            style = WARN
        return {"site": name, "url": url, "status": status, "style": style, "http": response.status_code}
    except requests.RequestException as exc:
        return {"site": name, "url": url, "status": "NETWORK ERROR", "style": DANGER, "error": str(exc)}


def username_lookup() -> None:
    command = "scan-user"
    header("USERNAME RECON MODULE")
    username = Prompt.ask(f"[{CYAN}]PUBLIC USERNAME[/]").strip().lstrip("@")
    if not username or any(char.isspace() for char in username):
        show_error("Enter one username without spaces.", command=command)
        return

    log_event(f"RUN {command}")
    notify("command_started", command, "started", target_detail(username))
    console.print(f"\n[{MUTED}]Sweeping {len(SOCIAL_SITES)} public profile endpoints...[/]")
    results: list[dict[str, Any]] = []
    with Status(f"[{CYAN}]Executing parallel profile probes...[/]", spinner="point", console=console):
        with ThreadPoolExecutor(max_workers=7) as executor:
            futures = [executor.submit(check_username_site, site, username) for site in SOCIAL_SITES]
            for future in as_completed(futures):
                results.append(future.result())

    order = {name: index for index, (name, _) in enumerate(SOCIAL_SITES)}
    results.sort(key=lambda item: order.get(item["site"], 999))

    table = Table(
        title=f"[bold {NEON}]USERNAME MATRIX // @{username}[/]",
        box=box.HEAVY_EDGE,
        border_style=CYAN,
        expand=True,
        row_styles=["", "on grey7"],
    )
    table.add_column("PLATFORM", style=f"bold {CYAN}", width=18)
    table.add_column("SIGNAL", width=22)
    table.add_column("PUBLIC URL", style=WHITE)
    for item in results:
        table.add_row(item["site"], f"[{item['style']}]{item['status']}[/]", item["url"])
    console.print(table)

    possible = sum(item["status"] == "POSSIBLE MATCH" for item in results)
    unknown = sum(item["status"] in {"BLOCKED / UNKNOWN", "NETWORK ERROR"} or item["status"].startswith("UNKNOWN") for item in results)
    console.print(
        f"[{WARN}]VALIDATION NOTICE:[/] HTTP responses are only signals. Login walls, redirects, rate limits, and bot protection can create false results. Verify every match manually."
    )
    export_result("username", {"username": username, "results": results})
    details = {
        **target_detail(username),
        "possible_matches": possible,
        "unknown_results": unknown,
        "platforms_checked": len(results),
    }
    notify("command_completed", command, "success", details)
    show_success(f"Username sweep completed: {possible} possible match(es), {unknown} unknown signal(s).", command=command)


def about() -> None:
    header("CAPABILITY DATABASE")
    capabilities = [
        ("scan-ip", "Public IP / hostname intelligence: country, region, city, ASN, ISP, timezone and approximate coordinates."),
        ("my-ip", "Current public IP plus basic local host and operating-system information."),
        ("scan-phone", "Phone-number parsing, region, carrier hint, number type, timezone, validity and formatting."),
        ("scan-user", "Parallel checks of public profile URLs across multiple platforms."),
        ("export", "Optional local JSON evidence files inside ogclaim_results/."),
        ("sound", "Windows-native event sounds for commands, success, warning and failure; terminal-bell fallback elsewhere."),
        ("webhook", "Optional Discord-compatible or generic JSON notifications for command events."),
        ("privacy-gate", "Startup and periodic VPN/tunnel/proxy verification with fail-closed session blocking."),
    ]
    table = Table(box=box.HEAVY_EDGE, border_style=CYAN, expand=True, row_styles=["", "on grey7"])
    table.add_column("MODULE", style=f"bold {MAGENTA}", width=20)
    table.add_column("CAPABILITY", style=WHITE)
    for module, description in capabilities:
        table.add_row(module.upper(), description)
    console.print(table)
    console.print(
        Panel(
            "[bold]Operational limits[/]\n"
            "• No live GPS or precise home address discovery\n"
            "• No private account data, passwords, or access bypass\n"
            "• No guarantee that a username belongs to the same person\n"
            "• Results rely on public data and third-party responses\n"
            "• Webhook delivery is opt-in and visible in Settings\n"
            "• VPN detection is best-effort and may miss custom tunnel configurations",
            border_style=WARN,
            title="[bold yellow]REALITY CHECK[/]",
        )
    )
    console.print(
        f"[{MUTED}]{SIGNATURE} • Based on GhostTrack by HunxByts; original attribution retained.[/]"
    )


def status_screen() -> None:
    header("SYSTEM TELEMETRY")
    webhook_url = str(CONFIG.get("webhook_url", ""))
    rows = [
        ("Application", f"{APP_NAME} v{VERSION}"),
        ("Creator", f"{AUTHOR} • {COMMUNITY}"),
        ("Session ID", SESSION_ID),
        ("Host", socket.gethostname()),
        ("Operating system", f"{platform.system()} {platform.release()}"),
        ("Python", platform.python_version()),
        ("Sound engine", "ARMED" if CONFIG.get("sound_enabled") else "MUTED"),
        ("Webhook link", "ENABLED" if CONFIG.get("webhook_enabled") else "DISABLED"),
        ("Webhook endpoint", mask_secret(webhook_url)),
        ("Target details in webhook", "YES" if CONFIG.get("webhook_include_targets") else "NO"),
        ("Privacy gate", PRIVACY_REPORT.get("verdict", "PENDING")),
        ("Public network edge", PRIVACY_REPORT.get("public_ip", "UNRESOLVED")),
        ("Privacy signals", len(PRIVACY_REPORT.get("signals", []))),
        ("Export directory", str(EXPORT_DIR.resolve())),
    ]
    render_table("SYSTEM STATUS", rows)

    if EVENT_LOG:
        console.print(
            Panel("\n".join(EVENT_LOG), border_style=MAGENTA, title=f"[bold {MAGENTA}]RECENT EVENT BUFFER[/]")
        )


def webhook_setup() -> None:
    header("WEBHOOK LINK CONFIGURATION")
    current = str(CONFIG.get("webhook_url", ""))
    console.print(
        Panel(
            "OGclaim supports Discord webhooks and generic HTTP endpoints that accept JSON.\n"
            "The webhook is disabled by default. The URL is stored locally in ogclaim_config.json unless supplied through OGCLAIM_WEBHOOK_URL.\n"
            "Target values are excluded by default.",
            border_style=WARN,
            title="[bold yellow]PRIVACY CONTROL[/]",
        )
    )
    console.print(f"[{CYAN}]CURRENT ENDPOINT[/]  {mask_secret(current)}")

    entered = Prompt.ask(
        f"[{CYAN}]NEW WEBHOOK URL[/] [grey62](leave blank to keep current, type CLEAR to remove)[/]",
        password=True,
        default="",
        show_default=False,
    ).strip()

    if entered.upper() == "CLEAR":
        CONFIG["webhook_url"] = ""
        CONFIG["webhook_enabled"] = False
        save_config()
        show_success("Webhook endpoint removed.", command="settings")
        return
    if entered:
        if not validate_webhook_url(entered):
            show_error("Webhook URL must begin with http:// or https:// and contain a valid host.", command="settings", notify=False)
            return
        CONFIG["webhook_url"] = entered

    if not CONFIG.get("webhook_url"):
        show_notice("No webhook endpoint is configured.", title="WEBHOOK")
        return

    CONFIG["webhook_enabled"] = Confirm.ask(
        f"[{CYAN}]Enable webhook notifications?[/]", default=bool(CONFIG.get("webhook_enabled"))
    )
    CONFIG["webhook_include_targets"] = Confirm.ask(
        f"[{CYAN}]Include entered IPs, usernames, and phone numbers in webhook events?[/]",
        default=bool(CONFIG.get("webhook_include_targets")),
    )
    save_config()

    if Confirm.ask(f"[{CYAN}]Send a test notification now?[/]", default=True):
        with Status(f"[{CYAN}]Transmitting webhook test...[/]", spinner="dots", console=console):
            ok, message = send_webhook(
                "webhook_test",
                "settings",
                "success" if CONFIG.get("webhook_enabled") else "warning",
                {"message": "OGclaim webhook link established"},
                force=True,
            )
        if ok:
            show_success(f"Webhook test delivered ({message}).", command="settings")
            log_event("WEBHOOK test delivered")
        else:
            show_error(f"Webhook test failed: {message}", command="settings", notify=False)


def settings() -> None:
    while True:
        header("CONTROL CENTER")
        rows = [
            ("[01] SOUND ENGINE", "ARMED" if CONFIG.get("sound_enabled") else "MUTED"),
            ("[02] WEBHOOK LINK", "ENABLED" if CONFIG.get("webhook_enabled") else "DISABLED"),
            ("[03] TARGET DATA", "INCLUDED" if CONFIG.get("webhook_include_targets") else "REDACTED"),
            ("[04] SEND TEST", "Transmit a test event"),
            ("[00] BACK", "Return to command deck"),
        ]
        render_table("OPERATOR SETTINGS", rows)
        choice = Prompt.ask(f"\n[bold {MAGENTA}]f68l@ogclaim[/]:[bold {CYAN}]/settings[/]$", default="0").strip().lower()
        sound("command")

        if choice in {"0", "00", "back", "exit"}:
            save_config()
            return
        if choice in {"1", "01", "sound"}:
            CONFIG["sound_enabled"] = not bool(CONFIG.get("sound_enabled"))
            save_config()
            if CONFIG["sound_enabled"]:
                sound("success")
            log_event(f"SOUND {'armed' if CONFIG['sound_enabled'] else 'muted'}")
        elif choice in {"2", "02", "webhook"}:
            webhook_setup()
            pause()
        elif choice in {"3", "03", "targets", "privacy"}:
            CONFIG["webhook_include_targets"] = not bool(CONFIG.get("webhook_include_targets"))
            save_config()
            log_event("WEBHOOK target privacy changed")
        elif choice in {"4", "04", "test"}:
            if not CONFIG.get("webhook_url"):
                show_error("Configure a webhook endpoint first.", command="settings", notify=False)
            else:
                with Status(f"[{CYAN}]Transmitting webhook test...[/]", spinner="dots", console=console):
                    ok, message = send_webhook(
                        "webhook_test",
                        "settings",
                        "success",
                        {"message": "Manual OGclaim test event"},
                        force=True,
                    )
                if ok:
                    show_success(f"Webhook test delivered ({message}).", command="settings")
                else:
                    show_error(f"Webhook test failed: {message}", command="settings", notify=False)
            pause()
        else:
            show_error("Unknown settings command.", command="settings", notify=False)
            pause()


def show_command_deck() -> None:
    commands = [
        ("scan-ip", "01", "Analyze a public IP address or hostname"),
        ("my-ip", "02", "Resolve your current public network edge"),
        ("scan-phone", "03", "Inspect public phone-number metadata"),
        ("scan-user", "04", "Sweep public profile URLs for a username"),
        ("capabilities", "05", "Show modules, limits, and legal boundaries"),
        ("settings", "06", "Configure sound and webhook notifications"),
        ("status", "07", "Show local system telemetry and event log"),
        ("privacy-check", "08", "Recheck VPN, tunnel, proxy, and public edge"),
        ("help", "??", "Display available commands"),
        ("clear", "--", "Redraw the command deck"),
        ("exit", "00", "Terminate the local console session"),
    ]
    table = Table(box=box.HEAVY, border_style=NEON, expand=True, show_header=False, row_styles=["", "on grey7"])
    table.add_column(width=8, justify="center")
    table.add_column(width=22)
    table.add_column()
    for command, number, description in commands:
        command_style = DANGER if command == "exit" else CYAN
        table.add_row(
            f"[{NEON}][{number}][/]",
            f"[bold {command_style}]{command}[/]",
            f"[{MUTED}]{description}[/]",
        )
    console.print(table)


def normalize_command(value: str) -> str:
    aliases = {
        "1": "scan-ip",
        "01": "scan-ip",
        "ip": "scan-ip",
        "2": "my-ip",
        "02": "my-ip",
        "me": "my-ip",
        "3": "scan-phone",
        "03": "scan-phone",
        "phone": "scan-phone",
        "4": "scan-user",
        "04": "scan-user",
        "user": "scan-user",
        "username": "scan-user",
        "5": "capabilities",
        "05": "capabilities",
        "about": "capabilities",
        "6": "settings",
        "06": "settings",
        "config": "settings",
        "7": "status",
        "07": "status",
        "8": "privacy-check",
        "08": "privacy-check",
        "vpn": "privacy-check",
        "proxy": "privacy-check",
        "privacy": "privacy-check",
        "00": "exit",
        "0": "exit",
        "quit": "exit",
        "q": "exit",
        "?": "help",
    }
    lowered = value.strip().lower()
    return aliases.get(lowered, lowered)


def main() -> None:
    global CONFIG
    CONFIG = load_config()
    if not boot_sequence():
        raise SystemExit(3)

    actions: dict[str, Callable[[], None]] = {
        "scan-ip": ip_lookup,
        "my-ip": own_ip,
        "scan-phone": phone_lookup,
        "scan-user": username_lookup,
        "capabilities": about,
        "settings": settings,
        "status": status_screen,
        "privacy-check": privacy_check_screen,
    }

    notify("session_started", "system", "success", {"session_id": SESSION_ID})

    while True:
        header()
        show_command_deck()
        try:
            raw = Prompt.ask(f"\n[bold {MAGENTA}]f68l@ogclaim[/]:[bold {CYAN}]/ops[/]$", default="help")
        except (EOFError, KeyboardInterrupt):
            raw = "exit"

        command = normalize_command(raw)
        sound("command")

        if command == "exit":
            log_event("SYSTEM session closed")
            notify("session_closed", "system", "success", {"session_id": SESSION_ID})
            sound("exit")
            console.print(f"\n[{NEON}]SESSION TERMINATED[/]  Evidence stays local. Operate legally.")
            break
        if command in {"clear", "cls"}:
            continue
        if command == "help":
            log_event("HELP command deck displayed")
            continue

        action = actions.get(command)
        if action is None:
            show_error(f"Unknown command: {raw!r}. Type 'help' to view the command deck.", command=command, notify=False)
            pause()
            continue

        if command != "privacy-check" and not runtime_privacy_gate():
            console.print(f"\n[bold {DANGER}]SESSION KILLED[/]  Privacy tunnel verification was lost.")
            sound("exit")
            break

        try:
            action()
        except KeyboardInterrupt:
            sound("warning")
            console.print(f"\n[{WARN}]COMMAND ABORTED BY OPERATOR[/]")
            log_event(f"ABORT {command}")
            notify("command_aborted", command, "warning")
        except Exception as exc:  # Last-resort boundary so one module cannot kill the console.
            show_error(f"Unexpected module failure: {exc}", command=command)
        pause()


if __name__ == "__main__":
    main()
