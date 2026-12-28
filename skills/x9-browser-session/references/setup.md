# Authenticated Edge setup

The verified recipe uses a dedicated Edge profile with local CDP on port `9223`, the
Browse extension paired with that profile as the fallback controller when Ardia is unavailable,
and `chrome-devtools` MCP on the same port for DevTools work and as the fallback.
Both controllers change over time: check `browse --version`, `browse status`, and
`chrome-devtools-mcp --help` before configuring them instead of trusting the flags
below.

## Contents

- [Start and recover the adapter](#start-and-recover-the-adapter)
- [Portable adapter contract](#portable-adapter-contract)
- [1. Create the automation profile and launcher](#1-create-the-automation-profile-and-launcher)
- [2. Configure `chrome-devtools` MCP](#2-configure-chrome-devtools-mcp)
- [3. Install Browse and pair the extension](#3-install-browse-and-pair-the-extension)
- [4. Verify without touching existing tabs](#4-verify-without-touching-existing-tabs)
- [Linux adapter](#linux-adapter)

## Start and recover the adapter

Verified adapter endpoints:

- `browse` CLI and MCP server: `~/.local/bin/browse`; relay on `127.0.0.1:19988`;
  extension `mfnicocicmmlkpjnaffgihfjhdgjkdjg` installed and paired only in the
  automation profile. Browse updates itself; when it reports a pending update, tell
  the user once.
- `chrome-devtools` MCP: CDP on `127.0.0.1:9223`.

When `http://127.0.0.1:9223/json/version` does not answer:

- **macOS:** start `~/Applications/Edge (Agent).app` in the background with
  `open -g ~/Applications/"Edge (Agent).app"` (profile:
  `~/Library/Application Support/Microsoft Edge Automation`).
- **Linux (Fedora):** start Edge in the background with the dedicated profile and CDP
  flags (see [Linux adapter](#linux-adapter); profile:
  `~/.config/microsoft-edge-agent`), or run an existing local launcher if configured.
- Wait up to 30 seconds for `http://127.0.0.1:9223/json/version`, then verify the
  listener's profile on either OS with:

```bash
python3 "<skill-directory>/scripts/agent_edge.py" --port 9223
```

  (Pass `--profile "<path>"` when using a custom `--user-data-dir`.) If CDP still does
  not answer, check whether an Edge process already holds the automation
  `--user-data-dir` without `--remote-debugging-port=9223`; report that as `BLOCKED` and
  ask the user to close that instance rather than retrying the launcher or killing the
  process. Never substitute a clean profile or another browser.

## Portable adapter contract

Choose these values for the target machine instead of copying the Edge paths blindly:

| Parameter | Requirement |
|---|---|
| Browser executable | A locally installed Chromium browser that supports remote debugging and Chrome Web Store extensions |
| User-data directory | A dedicated, continuously used agent profile, separate from the browser vendor's default profile; it may also be the user's regular working profile |
| CDP endpoint | A localhost-only port or browser WebSocket endpoint (never bound to `0.0.0.0` or forwarded over LAN/tunnels), used by `chrome-devtools` MCP and for the profile-binding check |
| Launcher | Starts that executable with the dedicated profile and remote debugging enabled in a headed (visible) window, not `--headless`, because handoffs and visible-tab checks need a window the user can see and click |
| Browse | The `browse` binary on `PATH`, its relay on localhost, and its extension installed and paired only in the dedicated profile |
| Runtime configuration | `browse` and `chrome-devtools` MCP servers in each runtime the user works in |

Since Chrome 136, `--remote-debugging-port` and `--remote-debugging-pipe` are ignored
when `--user-data-dir` is omitted or points to the browser's default profile directory,
so the browser starts without CDP; a non-default `--user-data-dir` is a technical
requirement, not only an isolation choice (verify the equivalent behavior on other
Chromium browsers). Modern Chromium's `chrome://inspect/#remote-debugging` exposes a
WebSocket-only `DevToolsActivePort` file rather than an HTTP `/json/version` endpoint on
a fixed port, and asks the user to allow debugging connections. If a browser exposes only
a WebSocket endpoint, configure a controller that accepts it directly rather than assuming
`http://127.0.0.1:9223` works for every Chromium version.

## 1. Create the automation profile and launcher

macOS: create `~/Applications/Edge (Agent).app` in Script Editor and save it as an
Application with this AppleScript:

```applescript
do shell script "open -gna \"Microsoft Edge\" --args --user-data-dir=\"$HOME/Library/Application Support/Microsoft Edge Automation\" --remote-debugging-address=127.0.0.1 --remote-debugging-port=9223 --silent-debugger-extension-api"
```

`--silent-debugger-extension-api` suppresses Chromium's "started debugging this browser"
infobar so it cannot be dismissed and detach Browse.

Linux: see [Linux adapter](#linux-adapter).

Launch it once and sign in to the services the agent may use. Use this same profile
continuously so its sessions stay current; keep it distinct from Edge's original
default profile.

On macOS, Edge may ask for Keychain access (`Microsoft Edge Safe Storage`) on first launch
or after an update. A background `open -g` launch can leave that prompt behind other
windows, so a launch that looks hung may be waiting on it; ask the user to approve it and
never answer an OS credential prompt yourself.

## 2. Configure `chrome-devtools` MCP

Check the current release (`npm view chrome-devtools-mcp version`) and pin that exact
version (for example `1.17.0`) in your runtime config so verified flags stay stable
across restarts.

Claude Code, in `~/.claude.json`:

```json
{
  "mcpServers": {
    "chrome-devtools": {
      "command": "npx",
      "args": ["-y", "chrome-devtools-mcp@1.17.0", "--browserUrl", "http://127.0.0.1:9223", "--no-usage-statistics", "--no-performance-crux", "--redactNetworkHeaders"]
    }
  }
}
```

Codex, in `~/.codex/config.toml`:

```toml
[mcp_servers.chrome-devtools]
command = "npx"
args = ["-y", "chrome-devtools-mcp@1.17.0", "--browserUrl", "http://127.0.0.1:9223", "--no-usage-statistics", "--no-performance-crux", "--redactNetworkHeaders"]
startup_timeout_sec = 120.0
```

OpenCode uses the same command and arguments in its `mcp` configuration. On Linux (or
macOS when you want per-call profile gating while Edge may start later), wrap the
controller with [the bundled MCP gate](#mcp-gate).

These flags disable the controller's usage statistics and CrUX URL lookup and redact
sensitive network headers. They reduce exposure but do not make inspected pages private
from the controller or model. Existing installations are not migrated automatically: if
a live configuration omits these flags, update it only with authority to change global
runtime configuration.

Some `chrome-devtools-mcp` tool groups are gated behind opt-in startup flags: add
`--memoryDebugging` for heap snapshots, `--categoryExtensions` for extension tools, or
`--categoryNetworkMocks` for network mocking, then restart the runtime so the live
catalog picks them up. Keep these flags optional rather than default so the tool surface
stays lean. Do not substitute `--autoConnect` against the user's default personal
profile: it exposes all open personal windows and bypasses dedicated-profile isolation.

## 3. Install Browse and pair the extension

Download and read the installer before running it; it installs the binary into
`~/.local/bin` after checking its size and SHA-256:

```bash
curl -fsSL https://opencode.ai/browse/install -o browse-install.sh
sh browse-install.sh --no-setup
browse install --agent claude --agent codex --agent opencode --no-open --no-wait
```

`browse install` has no help mode: `browse install --help` performs the install. Run
inside an agent, it also configures that agent. The binary updates itself by default
(`browse status` shows the `Updates:` line; `browse update --mode` changes it).

Codex rejects MCP calls that need approval when its approval policy is `never`. If the
user runs Codex without approval prompts, allow Browse's tools in its server entry:

```toml
[mcp_servers.browse]
command = "/Users/<user>/.local/bin/browse"
args = ["mcp"]
default_tools_approval_mode = "approve"
```

Install the extension into the automation profile, not into whichever browser the
system opens by default. Open
`https://chromewebstore.google.com/detail/mfnicocicmmlkpjnaffgihfjhdgjkdjg` there, for
example through the profile's CDP endpoint
(`curl -X PUT "http://127.0.0.1:9223/json/new?<url>"`, which opens a foreground tab
the user can act in), and ask the user to click
**Add** / **Get**: the store accepts only a real click. Edge may ask to allow
extensions from other stores.

Pair it:

```bash
browse pair --wait-seconds 600
```

The command prints a one-time code valid for 10 minutes. After the store install, the
extension opens its own page (`onboarding.html`) in the profile, and that page has a
code field with a **Pair** button. An agent may fill it through the profile's CDP
endpoint (`Runtime.evaluate` on that page's target from `/json/list`); `chrome-devtools`
MCP refuses extension pages. Otherwise ask the user to open Extensions → browse →
Options in the automation profile, enter the code, and click **Pair**. Pairing passes when
`browse pair --list` shows exactly one browser and `browse status` reports the
extension connected. Restart each configured runtime so its catalog picks up the
`browse` MCP server.

## 4. Verify without touching existing tabs

1. Confirm that `http://127.0.0.1:9223/json/version` responds and that the listener
   belongs to the automation profile:
   `python3 "<skill-directory>/scripts/agent_edge.py" --port 9223`
   (uses `KERN_PROCARGS2` on macOS and `/proc/<pid>/cmdline` on Linux). If the endpoint
   stays unreachable after starting the launcher, a running Edge process may already
   hold the automation profile without `--remote-debugging-port=9223`: Chromium hands a
   second launch on a locked profile off to the existing process and exits, dropping the
   debugging flag.
2. Open a harmless public page in a new Browse tab (`browse tabs new --group <check>`)
   and confirm on screen that the user's visible tab did not change. Browse pages report
   themselves visible even in the background, so `document.visibilityState` is not
   evidence.
3. Confirm [profile binding](edge-fallback.md#profile-binding): the tab's `targetId` in
   `browse status --json` equals a page `id` in `/json/list` on port `9223`.
4. Read a page that requires a login the profile holds and confirm a visible signed-in UI
   or identity indicator (such as an account menu, avatar, or expected workspace), not
   just HTTP 200 or the absence of a sign-in redirect.
5. Attach with `chrome-devtools`, create a page with `background: true`, read it, and
   confirm the visible tab did not change.
6. Close only pages created by the check (`browse tabs close --group <check>`,
   `close_page`).

## Linux adapter

Verified on Fedora with Microsoft Edge from `/opt/microsoft/msedge/msedge`:

| Parameter | Value |
|---|---|
| User-data directory | `~/.config/microsoft-edge-agent` (avoid spaces in Linux profile paths — see below) |
| Direct launch | `/opt/microsoft/msedge/msedge --user-data-dir="$HOME/.config/microsoft-edge-agent" --remote-debugging-address=127.0.0.1 --remote-debugging-port=9223 --silent-debugger-extension-api` |
| Profile verifier | `python3 "<skill-directory>/scripts/agent_edge.py" --port 9223` |
| `chrome-devtools` MCP | Run `npx -y chrome-devtools-mcp@1.17.0 ...` (pinned version) through `python3 <gate>/edge_mcp_gate.py` (below) |
| Browse | [Step 3](#3-install-browse-and-pair-the-extension), unchanged |

Start Edge in the background (or wrap the direct launch command in a local script or
`.desktop` entry if convenient). From a shell outside the graphical session (such as
SSH), start it as a user unit with the session's display variables, for example:

```bash
systemd-run --user --setenv=WAYLAND_DISPLAY=wayland-0 --setenv=XDG_RUNTIME_DIR=/run/user/$(id -u) \
  /opt/microsoft/msedge/msedge --user-data-dir="$HOME/.config/microsoft-edge-agent" \
  --remote-debugging-address=127.0.0.1 --remote-debugging-port=9223 --silent-debugger-extension-api
```

### MCP gate

`chrome-devtools-mcp --browserUrl` starts without a reachable browser and connects on the
first tool call that finds one. Running it behind [the bundled gate](../scripts/edge_mcp_gate.py)
handles both states (Edge already open or started later): the gate keeps the MCP server
alive and re-checks the listener's profile via [the profile verifier](../scripts/agent_edge.py)
before every `tools/call`, returning an MCP error result instead of forwarding whenever
no browser listens or port `9223` belongs to another profile.

Install both bundled scripts together (or reference them directly from `<skill-directory>/scripts/`):

```bash
mkdir -p ~/.local/share/x9-browser-session
install -m 755 "<skill-directory>/scripts/agent_edge.py" "<skill-directory>/scripts/edge_mcp_gate.py" ~/.local/share/x9-browser-session/
```

Configure `chrome-devtools` MCP to launch `edge_mcp_gate.py` with `python3` (same command
and args for Claude Code, Codex, and OpenCode; set `EDGE_AGENT_PORT` and
`EDGE_AGENT_PROFILE` if overriding defaults):

```json
{
  "mcpServers": {
    "chrome-devtools": {
      "command": "python3",
      "args": [
        "/home/<user>/.local/share/x9-browser-session/edge_mcp_gate.py",
        "npx", "-y", "chrome-devtools-mcp@1.17.0",
        "--browserUrl", "http://127.0.0.1:9223",
        "--no-usage-statistics", "--no-performance-crux", "--redactNetworkHeaders"
      ]
    }
  }
}
```

On Linux, the verifier finds the listener with `lsof -nP -tiTCP:9223 -sTCP:LISTEN` and
reads `/proc/<pid>/cmdline`. Chromium rewrites its process title, so the vector arrives
joined by spaces and is split on spaces; a Linux profile path containing spaces
therefore fails closed.
