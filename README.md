# OGclaim

> **A cyber-styled OSINT console for lawful public-data research.**
> Single-file operation, animated secure boot, VPN/proxy verification, IP intelligence, phone metadata, username reconnaissance, JSON exports, event sounds, and optional webhook notifications.

**Created by f68l**
**Support:** [OGclaim Discord](https://discord.gg/ogclaim) · [STADION Discord](https://discord.gg/stadion)

---

## Overview

OGclaim is an interactive command-line intelligence console designed to collect and organize information that is already publicly available.

It combines several lightweight OSINT utilities inside a single Python file and presents the results through a cyberpunk-inspired terminal interface.

OGclaim is intended for:

* Authorized public-data research
* Digital-footprint reviews
* Account and username audits
* Research involving your own systems
* Educational demonstrations
* Security assessments with permission
* Investigation of information you are legally authorized to examine

OGclaim does **not** break into accounts, bypass authentication, reveal passwords, access private messages, retrieve private subscriber records, or provide a precise live location.

---

## Main Features

### Secure Injection Loader

OGclaim starts with an animated `INJECTING` and `INJECTED` loading sequence.

During startup, the tool initializes:

* Operator session information
* Public intelligence modules
* Command audio system
* Webhook notification channel
* Local configuration
* VPN and proxy verification
* Public network checks

The loading screen is visual branding. OGclaim does not inject code into other applications or systems.

---

### Privacy Gate

Before the main command console opens, OGclaim performs a best-effort check for an active privacy layer.

The Privacy Gate checks for:

* Active VPN interfaces
* TUN and TAP adapters
* Wintun adapters
* WireGuard connections
* OpenVPN connections
* Windows RAS VPN sessions
* Known commercial VPN adapter names
* HTTP proxy environment variables
* HTTPS proxy environment variables
* SOCKS or `ALL_PROXY` routes
* Public network privacy indicators

When no VPN, tunnel, or secure-proxy signal can be verified, OGclaim displays:

```text
STARTUP DENIED
```

The program then exits instead of opening the main command console.

The privacy state is also checked again while OGclaim is running. When the detected privacy connection disappears, the active session can be terminated.

Run the following command to manually repeat the check:

```text
privacy-check
```

> VPN detection is not perfect. Custom adapter names, unusual network configurations, restricted API access, or unsupported VPN software can produce false negatives.

---

### IP Intelligence

The `scan-ip` module accepts a public IP address or hostname.

It can display:

* Resolved IP address
* IPv4 or IPv6 type
* Country
* Country code
* Region
* City
* Postal area
* Continent
* Approximate latitude and longitude
* Google Maps coordinate link
* EU membership indicator
* Country calling code
* ASN
* Network organization
* ISP
* Connection domain
* Time zone
* UTC offset
* Approximate local time

Example:

```text
scan-ip
```

OGclaim then asks for an IP address or hostname.

IP geolocation is approximate. It often identifies the location of an ISP, gateway, mobile network, data center, or nearby city. It does not reveal an exact home address or precise device position.

---

### Public Network Identity

The `my-ip` command resolves the public IP address currently visible to external services.

It also displays basic local information such as:

* Public IP address
* Local hostname
* Operating system
* Operating-system release
* System architecture
* Python version
* Active OGclaim session ID

Command:

```text
my-ip
```

This shows the public network edge, not a private local address such as `192.168.x.x`.

---

### Phone Metadata

The `scan-phone` module parses and analyzes phone-number metadata.

It can display:

* Country or numbering region
* Country calling code
* Possible geographic numbering area
* Carrier hint, when available
* Number type
* Associated time zones
* Whether the number format is valid
* Whether the number is possible
* International formatting
* National formatting
* E.164 formatting
* National number component

Supported number types can include:

* Mobile
* Fixed line
* Fixed line or mobile
* Toll-free
* Premium-rate
* Shared-cost
* VoIP
* Pager
* Personal number
* UAN
* Voicemail
* Unknown

Example:

```text
scan-phone
```

For the best results, enter the number with its international prefix:

```text
+491234567890
```

This module does **not**:

* Locate the physical phone
* Track a SIM card
* Reveal a live GPS position
* Read calls or messages
* Reveal the subscriber name
* Access private carrier databases

Phone metadata is based on international numbering plans and available library information. Carrier and location hints can be missing, outdated, or unavailable.

---

### Username Reconnaissance

The `scan-user` module checks public profile URLs for a supplied username.

Supported platforms include:

* GitHub
* Instagram
* TikTok
* Twitch
* Reddit
* Pinterest
* Medium
* SoundCloud
* Telegram
* YouTube
* Behance
* Dribbble
* Product Hunt
* Flickr

Example:

```text
scan-user
```

Enter a username without spaces:

```text
exampleuser
```

OGclaim checks the supported platforms in parallel and classifies the responses as:

```text
POSSIBLE MATCH
NOT FOUND
BLOCKED / UNKNOWN
NETWORK ERROR
UNKNOWN
```

A possible match only means that the public profile URL returned a successful response. It does not prove that every matching profile belongs to the same person.

Results can be affected by:

* Login walls
* Redirects
* Rate limits
* Bot protection
* Private profiles
* Reserved usernames
* Custom error pages
* Temporary server errors
* Platform changes

Every username result should be verified manually.

---

### JSON Export

After completing a scan, OGclaim can ask whether the result should be saved locally.

Example prompt:

```text
Write this result to a local JSON file?
```

When confirmed, files are written to:

```text
ogclaim_results/
```

Possible export names include:

```text
ip_20260718_142500.json
phone_20260718_142620.json
username_20260718_142745.json
```

Exports can be used for authorized documentation, research notes, and later comparison.

Do not publish exported files without checking them for personal or sensitive information.

---

### Command Sounds

OGclaim includes an event-based sound engine.

Sounds can play during:

* Startup
* Command entry
* Successful actions
* Warnings
* Errors
* Session shutdown

On Windows, OGclaim uses native `winsound` system events.

On Linux, macOS, and Termux, OGclaim uses the terminal bell as a fallback. The result depends on whether the terminal application has audible alerts enabled.

Sounds can be enabled or disabled through:

```text
settings
```

Then select:

```text
01
```

---

### Webhook Notifications

Webhook notifications are optional and disabled by default.

OGclaim supports:

* Discord webhooks with formatted embeds
* Generic HTTP or HTTPS endpoints accepting JSON
* Session-start notifications
* Session-shutdown notifications
* Command-start notifications
* Successful command-completion notifications
* Warning notifications
* Error notifications
* Privacy Gate blocked notifications
* Privacy connection lost notifications
* Manual test notifications

By default, entered targets are redacted.

This means supplied IP addresses, usernames, and phone numbers are not included in webhook events unless the operator explicitly enables target sharing.

Discord webhook payloads include:

* Application name
* OGclaim version
* Session ID
* Command
* Event type
* Status
* Timestamp
* Local hostname
* Sanitized result details

Discord mentions are disabled in webhook payloads to prevent unwanted user or role pings.

---

## Requirements

OGclaim requires:

* Python 3.10 or newer recommended
* Internet access
* An active VPN, tunnel, or secure proxy detectable by the Privacy Gate
* Permission to research the entered target
* Access to public third-party services

Required Python packages:

```text
requests
phonenumbers
rich
```

OGclaim checks for missing dependencies during startup and can offer to install them automatically.

Manual installation:

```bash
python -m pip install requests phonenumbers rich
```

On systems where `python` is unavailable, use:

```bash
python3 -m pip install requests phonenumbers rich
```

---

## Installation

OGclaim is distributed as a single Python file:

```text
OGclaim.py
```

Place the file inside a folder, open a terminal in that folder, connect your VPN or secure proxy, and launch the program.

### Windows

```powershell
py -m pip install requests phonenumbers rich
py OGclaim.py
```

Alternatively:

```powershell
python -m pip install requests phonenumbers rich
python OGclaim.py
```

### Linux

```bash
python3 -m pip install requests phonenumbers rich
python3 OGclaim.py
```

### macOS

```bash
python3 -m pip install requests phonenumbers rich
python3 OGclaim.py
```

### Termux

```bash
pkg update
pkg install python -y
python -m pip install requests phonenumbers rich
python OGclaim.py
```

---

## Command Reference

| Command         | Aliases                         | Description                                   |
| --------------- | ------------------------------- | --------------------------------------------- |
| `scan-ip`       | `01`, `ip`                      | Analyze a public IP address or hostname       |
| `my-ip`         | `02`, `me`                      | Display the current public network edge       |
| `scan-phone`    | `03`, `phone`                   | Inspect public phone-number metadata          |
| `scan-user`     | `04`, `user`, `username`        | Check public profile URLs for a username      |
| `capabilities`  | `05`, `about`                   | Display features, limitations, and boundaries |
| `settings`      | `06`, `config`                  | Configure sounds and webhook notifications    |
| `status`        | `07`                            | Display system and session telemetry          |
| `privacy-check` | `08`, `vpn`, `proxy`, `privacy` | Repeat the VPN and proxy verification         |
| `help`          | `?`                             | Display the command deck                      |
| `clear`         | `cls`                           | Redraw the console                            |
| `exit`          | `00`, `quit`, `q`               | Close the OGclaim session                     |

---

## First Start

1. Connect an active VPN, tunnel, or intentionally configured secure proxy.
2. Open a terminal in the directory containing `OGclaim.py`.
3. Run `python OGclaim.py` or `python3 OGclaim.py`.
4. Install missing Python packages when prompted.
5. Wait for the animated injection loader.
6. Wait for the Privacy Gate verification.
7. Enter `help` to view the command deck.
8. Choose a command such as `scan-ip`, `scan-phone`, or `scan-user`.
9. Enter only information you are authorized to research.
10. Confirm the export prompt when a local JSON file is required.

When the Privacy Gate cannot verify a protected route, OGclaim displays a warning and terminates with a blocked startup state.

---

## Webhook Setup

Open the control center:

```text
settings
```

Select the webhook option:

```text
02
```

OGclaim then asks for:

1. The webhook URL
2. Whether webhook notifications should be enabled
3. Whether entered targets may be included
4. Whether a test notification should be sent

To remove the configured webhook, enter:

```text
CLEAR
```

The webhook URL can also be supplied through the `OGCLAIM_WEBHOOK_URL` environment variable.

### Windows PowerShell

```powershell
$env:OGCLAIM_WEBHOOK_URL="https://your-webhook-url"
py OGclaim.py
```

### Linux, macOS, or Termux

```bash
export OGCLAIM_WEBHOOK_URL="https://your-webhook-url"
python3 OGclaim.py
```

Only enable target sharing when the receiving endpoint is trusted and the information may legally be transmitted.

---

## Configuration and Runtime Files

Although OGclaim is distributed as one Python file, it can create additional local files while running.

### Configuration

```text
ogclaim_config.json
```

This file stores:

* Sound status
* Webhook enabled status
* Webhook URL
* Target-sharing preference

The webhook URL is masked inside the OGclaim interface but is stored as plain text in this local configuration file.

Never upload `ogclaim_config.json` to GitHub or share it publicly.

### Scan Results

```text
ogclaim_results/
```

This directory contains optional JSON exports created by the operator.

Recommended `.gitignore`:

```gitignore
ogclaim_config.json
ogclaim_results/
__pycache__/
*.pyc
```

---

## Status and Event Log

Run:

```text
status
```

The status screen can display:

* OGclaim version
* Creator information
* Session ID
* Local hostname
* Operating system
* Python version
* Sound-engine state
* Webhook state
* Masked webhook endpoint
* Target-data sharing state
* Privacy Gate verdict
* Public network edge
* Number of detected privacy signals
* Export directory
* Recent local events

The recent event buffer is stored only in memory and is cleared when OGclaim exits.

---

## Accuracy and Limitations

OGclaim organizes public signals. It does not turn those signals into certainty.

### IP Results

* IP locations are approximate
* VPNs and proxies can change the visible location
* Mobile networks can route traffic through distant cities
* Corporate networks can use centralized gateways
* A map coordinate does not identify a specific home or person

### Phone Results

* Carrier hints can be missing or outdated
* Ported numbers may no longer use the original carrier
* Geographic information can represent a numbering area
* Mobile numbers often have no useful geographic location
* No live tracking is performed

### Username Results

* A successful profile response can be a false positive
* Different people can use the same username on different platforms
* Protected platforms can return misleading status codes
* Login pages can appear as successful responses
* Profiles must be checked manually

### Privacy Gate

* Detection is best-effort
* Custom VPN adapter names can be missed
* Some proxy applications do not expose environment variables
* Remote privacy APIs may be unavailable
* A detected proxy does not automatically guarantee anonymity
* No software can promise complete anonymity

### Third-Party Services

OGclaim depends on public services and platform responses. These services can:

* Change their response format
* Block automated requests
* Introduce rate limits
* Become temporarily unavailable
* Restrict specific countries or networks
* Return incomplete information

---

## Responsible Use

Use OGclaim only for lawful and authorized purposes.

Acceptable examples include:

* Checking your own usernames
* Reviewing your own digital footprint
* Analyzing your own phone-number formatting
* Testing your own public IP information
* Authorized security assessments
* Educational demonstrations
* Public-data research with a legal purpose

Do not use OGclaim for:

* Harassment
* Stalking
* Doxxing
* Impersonation
* Credential theft
* Unauthorized account access
* Attempts to bypass authentication
* Tracking people without consent
* Publishing private information
* Obtaining confidential subscriber data
* Violating platform rules or local law

The operator is responsible for authorization, legal compliance, privacy requirements, and the handling of collected information.

---

## Support and Community

For installation help, bug reports, questions, feature discussion, or community support:

* **OGclaim Community:** https://discord.gg/ogclaim
* **STADION Community:** https://discord.gg/stadion

When requesting support, include:

* Operating system
* Python version
* OGclaim version
* Command that failed
* Complete error message
* Whether a VPN or proxy was active

Remove the following before posting screenshots or logs publicly:

* Webhook URLs
* Phone numbers
* Personal IP addresses
* Usernames belonging to private individuals
* Hostnames
* Session information
* Exported personal data

---

## Credits

OGclaim is created by **f68l**.

The project retains attribution to the original **GhostTrack** project by **HunxByts**.

```text
OGclaim // by f68l
Authorized public-data research only.
```

---

## Disclaimer

OGclaim is provided for educational, defensive, and authorized public-data research.

The developers and contributors are not responsible for misuse, unlawful activity, privacy violations, platform violations, inaccurate third-party results, or damage caused through improper operation.

By using OGclaim, the operator accepts responsibility for all entered targets, generated requests, exported data, webhook transmissions, and resulting actions.
