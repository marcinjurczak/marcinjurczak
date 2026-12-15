#!/usr/bin/env python3
"""Generate dark and light adaptive terminal/neofetch SVGs for marcinjurczak's GitHub profile.

Uses only the Python 3 standard library so it runs fast with zero dependencies in GitHub Actions.
Queries public GitHub GraphQL stats (contributions, streaks, account uptime, recent public PR)
and renders crisp, GitHub-safe pure SVGs (no scripts, no foreignObject, no external fonts).
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USERNAME = "marcinjurczak"
GRAPHQL_URL = "https://api.github.com/graphql"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    location
    createdAt
    repositories(
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
      orderBy: {field: PUSHED_AT, direction: DESC}
      first: 50
    ) {
      totalCount
      nodes {
        name
        pushedAt
        stargazerCount
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
    pullRequests(
      first: 15
      orderBy: {field: CREATED_AT, direction: DESC}
      states: [MERGED, OPEN]
    ) {
      nodes {
        title
        state
        createdAt
        repository {
          name
          nameWithOwner
          isPrivate
        }
      }
    }
  }
}
"""

THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "bg": "#0d1117",
        "surface": "#161b22",
        "panel": "#12171e",
        "titlebar": "#161b22",
        "border": "#30363d",
        "divider": "#21262d",
        "text": "#e6edf3",
        "text_dim": "#8b949e",
        "text_subtle": "#6e7681",
        "prompt": "#3fb950",
        "key": "#58a6ff",
        "accent": "#39c5cf",
        "accent_alt": "#bc8cff",
        "warn": "#d29922",
        "dot_red": "#ff5f56",
        "dot_yellow": "#ffbd2e",
        "dot_green": "#27c93f",
        "hex_stroke": "#39c5cf",
        "hex_inner": "#58a6ff",
        "hex_fill": "#16202c",
        "accent_fill": "#13233a",
        "node_fill": "#0d1117",
        "tmux_bg": "#161b22",
        "tmux_badge_bg": "#238636",
        "tmux_badge_fg": "#ffffff",
        "tmux_active_bg": "#21262d",
        "tmux_active_fg": "#e6edf3",
        "heat": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
        "heat_stroke": "#21262d",
        "ansi": [
            "#484f58", "#ff7b72", "#3fb950", "#d29922",
            "#58a6ff", "#bc8cff", "#39c5cf", "#b1bac4",
        ],
    },
    "light": {
        "bg": "#ffffff",
        "surface": "#f6f8fa",
        "panel": "#f6f8fa",
        "titlebar": "#f6f8fa",
        "border": "#d0d7de",
        "divider": "#e5e9ee",
        "text": "#1f2328",
        "text_dim": "#57606a",
        "text_subtle": "#6e7781",
        "prompt": "#1a7f37",
        "key": "#0969da",
        "accent": "#0e7490",
        "accent_alt": "#8250df",
        "warn": "#9a6700",
        "dot_red": "#ff5f56",
        "dot_yellow": "#ffbd2e",
        "dot_green": "#27c93f",
        "hex_stroke": "#0969da",
        "hex_inner": "#0e7490",
        "hex_fill": "#eaf3ff",
        "accent_fill": "#ddf4ff",
        "node_fill": "#ffffff",
        "tmux_bg": "#f6f8fa",
        "tmux_badge_bg": "#1a7f37",
        "tmux_badge_fg": "#ffffff",
        "tmux_active_bg": "#e6edf3",
        "tmux_active_fg": "#1f2328",
        "heat": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
        "heat_stroke": "#dde2e7",
        "ansi": [
            "#24292f", "#cf222e", "#1a7f37", "#9a6700",
            "#0969da", "#8250df", "#1b7c83", "#6e7781",
        ],
    },
}


def resolve_token() -> str:
    """Resolve GitHub API token from environment or gh CLI."""
    for env_key in ("GITHUB_TOKEN", "GH_TOKEN"):
        val = os.environ.get(env_key, "").strip()
        if val:
            return val
    try:
        out = subprocess.check_output(
            ["gh", "auth", "token"], text=True, stderr=subprocess.DEVNULL
        ).strip()
        if out:
            return out
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass
    raise RuntimeError(
        "No GitHub token found. Set GITHUB_TOKEN or GH_TOKEN, or authenticate with gh."
    )


def fetch_github_data(username: str, token: str) -> dict[str, Any]:
    """Fetch public profile telemetry via GitHub GraphQL API."""
    payload = json.dumps(
        {"query": GRAPHQL_QUERY, "variables": {"login": username}}
    ).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{username}-profile-generator",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {detail}") from exc

    if body.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors: {body['errors']}")
    user = (body.get("data") or {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user '{username}' not found in GraphQL response")
    return user


def compute_uptime(created_at_iso: str, now: dt.datetime) -> str:
    """Format GitHub account age as 'Xy Xm (since Mon YYYY)'."""
    created = dt.datetime.fromisoformat(created_at_iso.replace("Z", "+00:00"))
    months_total = (now.year - created.year) * 12 + (now.month - created.month)
    if now.day < created.day:
        months_total -= 1
    years, months = divmod(max(months_total, 0), 12)
    since = created.strftime("%b %Y")
    return f"{years}y {months}m (since {since})"


def compute_streaks(weeks: list[dict[str, Any]]) -> tuple[int, int]:
    """Compute (current_streak, longest_streak) in days from the contribution calendar."""
    days: list[tuple[str, int]] = []
    for week in weeks:
        for d in week.get("contributionDays", []):
            days.append((d["date"], int(d["contributionCount"])))
    days.sort(key=lambda item: item[0])

    longest = 0
    run = 0
    for _, count in days:
        if count > 0:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0

    # Current streak: allow today to have 0 contributions if yesterday was active.
    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx][1] == 0:
        idx -= 1
    while idx >= 0 and days[idx][1] > 0:
        current += 1
        idx -= 1

    return current, longest


def pick_latest_public_pr(user: dict[str, Any]) -> str:
    """Pick the most informative recent public PR title, strictly excluding private repos."""
    nodes = (user.get("pullRequests") or {}).get("nodes") or []
    public_prs = [
        pr
        for pr in nodes
        if pr
        and pr.get("repository")
        and not pr["repository"].get("isPrivate", True)
        and pr["repository"].get("name") != USERNAME
    ]
    if not public_prs:
        return "homelab · continuous gitops reconciliation"

    # Prefer human-authored feature/docs/fix PRs over automated dependency bumps if available.
    non_dep = [
        pr
        for pr in public_prs
        if not (pr.get("title") or "").lower().startswith("chore(deps)")
    ]
    chosen = non_dep[0] if non_dep else public_prs[0]
    repo_name = chosen["repository"]["name"]
    title = (chosen.get("title") or "").strip()
    return f"{repo_name} · {title}"


def truncate(text: str, max_len: int) -> str:
    """Truncate text cleanly at a word boundary when possible."""
    if len(text) <= max_len:
        return text
    cut = text[: max_len - 1]
    if " " in cut and cut.rfind(" ") >= max_len // 2:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,;:-·") + "…"


def heat_level(count: int, max_count: int) -> int:
    """Map contribution count to intensity bucket 0..4."""
    if count <= 0:
        return 0
    if max_count <= 4:
        return min(count, 4)
    ratio = count / max_count
    if ratio <= 0.18:
        return 1
    if ratio <= 0.42:
        return 2
    if ratio <= 0.72:
        return 3
    return 4


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def render_svg(user: dict[str, Any], theme_name: str, now: dt.datetime) -> str:
    """Render the complete terminal/neofetch + heatmap SVG for the given theme."""
    t = THEMES[theme_name]

    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]
    weeks = cal["weeks"]
    total_contribs = int(cal["totalContributions"])
    commits = int(contrib["totalCommitContributions"])
    prs = int(contrib["totalPullRequestContributions"])
    current_streak, longest_streak = compute_streaks(weeks)

    location = user.get("location") or "Gdańsk, Poland"
    uptime = compute_uptime(user["createdAt"], now)
    latest_pr = truncate(pick_latest_public_pr(user), 54)
    synced_str = now.strftime("%Y-%m-%d")

    # Build 53-week contribution heatmap cells
    max_day = max(
        (int(d["contributionCount"]) for w in weeks for d in w.get("contributionDays", [])),
        default=1,
    )
    visible_weeks = weeks[-53:]
    grid_x0 = 28
    grid_y0 = 356
    cell_size = 11.5
    cell_step = 15.5
    heat_rects: list[str] = []
    for w_idx, week in enumerate(visible_weeks):
        x = grid_x0 + w_idx * cell_step
        for day in week.get("contributionDays", []):
            dow = int(day["weekday"])
            y = grid_y0 + dow * 14.5
            lvl = heat_level(int(day["contributionCount"]), max_day)
            fill = t["heat"][lvl]
            stroke_attr = f' stroke="{t["heat_stroke"]}" stroke-width="0.6"' if lvl == 0 else ""
            heat_rects.append(
                f'    <rect x="{x:.1f}" y="{y:.1f}" width="{cell_size}" height="{cell_size}" '
                f'rx="2.5" fill="{fill}"{stroke_attr}/>'
            )

    # Legend cells for heatmap ("Less [][][][][] More")
    legend_rects: list[str] = []
    for idx, color in enumerate(t["heat"]):
        lx = 740 + idx * 14
        stroke_attr = f' stroke="{t["heat_stroke"]}" stroke-width="0.6"' if idx == 0 else ""
        legend_rects.append(
            f'    <rect x="{lx}" y="336" width="10.5" height="10.5" rx="2" fill="{color}"{stroke_attr}/>'
        )

    # Classic neofetch ANSI palette swatches (8 blocks centered in the 260px left panel)
    swatch_rects: list[str] = []
    for idx, color in enumerate(t["ansi"]):
        sx = 47 + idx * 28.5
        swatch_rects.append(
            f'    <rect x="{sx:.1f}" y="274" width="22.5" height="12" rx="2.5" fill="{color}"/>'
        )

    # Right column neofetch rows
    rows = [
        ("host", location),
        ("uptime", uptime),
        ("cluster", "k3s · FluxCD · Longhorn · Traefik"),
        ("platform", "Ansible · SOPS/Age · Tailscale · Authentik"),
        ("observe", "Prometheus · Grafana · Loki · Alloy · Gatus"),
        ("pipeline", "GitHub Actions · ARC · Renovate · Trivy"),
        ("stack", "Shell · Python · YAML"),
    ]

    info_lines: list[str] = []
    y_cursor = 104
    for key, val in rows:
        info_lines.append(
            f'    <text x="314" y="{y_cursor}" class="mono key">{esc(key)}</text>'
            f'<text x="394" y="{y_cursor}" class="mono dim">:</text>'
            f'<text x="408" y="{y_cursor}" class="mono val">{esc(val)}</text>'
        )
        y_cursor += 20

    # Live telemetry rows below subtle hairline
    telem_y0 = 258
    telemetry_rows = [
        ("contribs", f"{total_contribs:,} (12m) · {commits:,} commits · {prs:,} PRs"),
        ("streak", f"{current_streak}d current · {longest_streak}d best"),
        ("latest", latest_pr),
    ]
    telemetry_lines: list[str] = []
    ty = telem_y0
    for key, val in telemetry_rows:
        telemetry_lines.append(
            f'    <text x="314" y="{ty}" class="mono accent">{esc(key)}</text>'
            f'<text x="394" y="{ty}" class="mono dim">:</text>'
            f'<text x="408" y="{ty}" class="mono val">{esc(val)}</text>'
        )
        ty += 20

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="506" viewBox="0 0 880 506" role="img" aria-label="marcinjurczak GitHub profile terminal">
  <title>marcin@gdansk — GitHub Profile &amp; Homelab Telemetry</title>
  <defs>
    <clipPath id="window-clip">
      <rect x="0.5" y="0.5" width="879" height="505" rx="12"/>
    </clipPath>
    <linearGradient id="hex-grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['hex_stroke']}"/>
      <stop offset="100%" stop-color="{t['accent_alt']}"/>
    </linearGradient>
    <style>
      .mono {{
        font-family: 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        font-size: 12.5px;
      }}
      .title {{
        font-family: 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        font-size: 12px;
        fill: {t['text_dim']};
      }}
      .prompt {{ fill: {t['prompt']}; font-weight: 700; }}
      .user {{ fill: {t['accent']}; font-weight: 700; }}
      .host {{ fill: {t['accent_alt']}; font-weight: 700; }}
      .key {{ fill: {t['key']}; font-weight: 700; }}
      .accent {{ fill: {t['prompt']}; font-weight: 700; }}
      .val {{ fill: {t['text']}; }}
      .dim {{ fill: {t['text_dim']}; }}
      .subtle {{ fill: {t['text_subtle']}; font-size: 11px; }}
      .node-label {{
        font-family: 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        font-size: 10.5px;
        fill: {t['text_dim']};
        font-weight: 600;
      }}
      .tmux {{
        font-family: 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        font-size: 11.5px;
      }}
    </style>
  </defs>

  <g clip-path="url(#window-clip)">
    <!-- Terminal window background -->
    <rect x="0" y="0" width="880" height="506" fill="{t['bg']}"/>

    <!-- Titlebar -->
    <rect x="0" y="0" width="880" height="36" fill="{t['titlebar']}"/>
    <line x1="0" y1="36" x2="880" y2="36" stroke="{t['divider']}" stroke-width="1"/>
    <circle cx="20" cy="18" r="5.5" fill="{t['dot_red']}"/>
    <circle cx="38" cy="18" r="5.5" fill="{t['dot_yellow']}"/>
    <circle cx="56" cy="18" r="5.5" fill="{t['dot_green']}"/>
    <text x="440" y="22" text-anchor="middle" class="title">marcin@gdansk — zsh — homelab</text>

    <!-- Left column: Homelab k3s Cluster Topology Card -->
    <rect x="28" y="54" width="260" height="248" rx="8" fill="{t['panel']}" stroke="{t['divider']}" stroke-width="1"/>

    <!-- Hexagonal k3s topology emblem -->
    <g transform="translate(158, 140)">
      <!-- Outer Kubernetes-inspired hexagon -->
      <polygon points="0,-66 57,-33 57,33 0,66 -57,33 -57,-33"
               fill="{t['hex_fill']}" stroke="url(#hex-grad)" stroke-width="1.8"/>
      <!-- Inner dashed GitOps reconciliation ring -->
      <circle cx="0" cy="0" r="39" fill="none" stroke="{t['border']}" stroke-width="1" stroke-dasharray="3 4"/>
      <!-- Mesh edges connecting 3 cluster nodes -->
      <line x1="0" y1="-34" x2="-30" y2="20" stroke="{t['hex_inner']}" stroke-width="1.4" opacity="0.85"/>
      <line x1="0" y1="-34" x2="30" y2="20" stroke="{t['hex_inner']}" stroke-width="1.4" opacity="0.85"/>
      <line x1="-30" y1="20" x2="30" y2="20" stroke="{t['hex_inner']}" stroke-width="1.4" opacity="0.85"/>
      <!-- Center Flux hub -->
      <circle cx="0" cy="2" r="11" fill="{t['node_fill']}" stroke="{t['accent_alt']}" stroke-width="1.6"/>
      <circle cx="0" cy="2" r="3.5" fill="{t['accent_alt']}"/>
      <!-- Top node: k3s control plane -->
      <circle cx="0" cy="-34" r="9.5" fill="{t['node_fill']}" stroke="{t['prompt']}" stroke-width="1.8"/>
      <circle cx="0" cy="-34" r="3.5" fill="{t['prompt']}"/>
      <!-- Bottom-left node: minipc -->
      <circle cx="-30" cy="20" r="8.5" fill="{t['node_fill']}" stroke="{t['key']}" stroke-width="1.6"/>
      <circle cx="-30" cy="20" r="3" fill="{t['key']}"/>
      <!-- Bottom-right node: rpi -->
      <circle cx="30" cy="20" r="8.5" fill="{t['node_fill']}" stroke="{t['accent']}" stroke-width="1.6"/>
      <circle cx="30" cy="20" r="3" fill="{t['accent']}"/>
    </g>

    <!-- Node annotations centered under hex emblem -->
    <circle cx="88" cy="232" r="3.5" fill="{t['prompt']}"/>
    <text x="98" y="236" class="node-label">k3s · fluxcd · gitops</text>
    <text x="158" y="255" text-anchor="middle" class="mono subtle">minipc + rpi · bare-metal</text>

    <!-- Classic neofetch 8-color ANSI palette strip -->
{chr(10).join(swatch_rects)}

    <!-- Right column: Neofetch output -->
    <text x="314" y="68" class="mono"><tspan class="prompt">❯ </tspan><tspan class="user">marcin</tspan><tspan class="dim">@</tspan><tspan class="host">github</tspan><tspan class="dim" dx="12">~/homelab</tspan></text>
    <line x1="314" y1="80" x2="850" y2="80" stroke="{t['divider']}" stroke-width="1"/>

{chr(10).join(info_lines)}

    <line x1="314" y1="238" x2="850" y2="238" stroke="{t['divider']}" stroke-width="1" stroke-dasharray="3 3"/>

{chr(10).join(telemetry_lines)}

    <!-- Section divider before contribution heatmap -->
    <line x1="28" y1="318" x2="852" y2="318" stroke="{t['divider']}" stroke-width="1"/>

    <!-- Heatmap header & legend -->
    <text x="28" y="344" class="mono"><tspan class="prompt">$ </tspan><tspan class="val">git log --since="1 year ago"</tspan><tspan class="dim" dx="12"># {total_contribs:,} contributions</tspan></text>
    <text x="732" y="345" text-anchor="end" class="mono subtle">Less</text>
{chr(10).join(legend_rects)}
    <text x="815" y="345" class="mono subtle">More</text>

    <!-- 53-week GitHub contribution heatmap -->
{chr(10).join(heat_rects)}

    <!-- Tmux-style status bar -->
    <rect x="0" y="474" width="880" height="32" fill="{t['tmux_bg']}"/>
    <line x1="0" y1="474" x2="880" y2="474" stroke="{t['divider']}" stroke-width="1"/>
    <rect x="12" y="480" width="54" height="20" rx="4" fill="{t['tmux_badge_bg']}"/>
    <text x="39" y="494" text-anchor="middle" class="tmux" fill="{t['tmux_badge_fg']}" font-weight="700">TMUX</text>
    <rect x="74" y="480" width="88" height="20" rx="4" fill="{t['tmux_active_bg']}"/>
    <text x="118" y="494" text-anchor="middle" class="tmux" fill="{t['tmux_active_fg']}" font-weight="600">0:homelab*</text>
    <text x="176" y="494" class="tmux dim"><tspan>1:k9s</tspan><tspan dx="16">2:nvim</tspan></text>
    <text x="866" y="494" text-anchor="end" class="tmux dim"><tspan>Gdańsk, PL</tspan><tspan dx="10">│</tspan><tspan dx="10">synced {esc(synced_str)}</tspan></text>
  </g>

  <!-- Crisp outer border -->
  <rect x="0.5" y="0.5" width="879" height="505" rx="12" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
"""


def render_telemetry_flow_svg(theme_name: str) -> str:
    """Render adaptive dark/light SVG for the GitOps -> Prometheus -> Kromgo badge flow."""
    t = THEMES[theme_name]
    nodes = [
        (16, 72, "Git Push", False),
        (142, 130, "Cloudflare Tunnel", False),
        (290, 62, "FluxCD", False),
        (370, 138, "k3s · minipc + rpi", False),
        (526, 86, "Prometheus", False),
        (630, 64, "Kromgo", False),
        (766, 98, "This README", True),
    ]
    edges = [
        (88, 140, "Webhook", False),
        (272, 288, None, False),
        (352, 368, None, False),
        (508, 524, None, False),
        (612, 628, None, False),
        (694, 764, "Live Badges", True),
    ]

    edge_svg: list[str] = []
    for x1, x2, label, is_accent in edges:
        stroke = t["key"] if is_accent else t["text_dim"]
        dash = ' stroke-dasharray="4 3"' if is_accent else ""
        marker = f"url(#arrow-accent-{theme_name})" if is_accent else f"url(#arrow-{theme_name})"
        edge_svg.append(
            f'  <line x1="{x1}" y1="48" x2="{x2}" y2="48" stroke="{stroke}" '
            f'stroke-width="1.4"{dash} marker-end="{marker}"/>'
        )
        if label:
            mx = (x1 + x2) / 2
            lbl_color = t["key"] if is_accent else t["text_dim"]
            edge_svg.append(
                f'  <text x="{mx:.1f}" y="39" text-anchor="middle" class="edge-label" '
                f'fill="{lbl_color}">{esc(label)}</text>'
            )

    node_svg: list[str] = []
    for x, w, label, is_accent in nodes:
        fill = t["accent_fill"] if is_accent else t["bg"]
        stroke = t["key"] if is_accent else t["border"]
        text_fill = t["key"] if is_accent else t["text"]
        weight = ' font-weight="600"' if is_accent else ""
        cx = x + w / 2
        node_svg.append(
            f'  <rect x="{x}" y="28" width="{w}" height="40" rx="6" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.4"/>\n'
            f'  <text x="{cx:.1f}" y="52" text-anchor="middle" class="node" '
            f'fill="{text_fill}"{weight}>{esc(label)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="96" viewBox="0 0 880 96" role="img" aria-label="Git Push to Cloudflare Tunnel to FluxCD to k3s to Prometheus to Kromgo to This README">
  <title>Live Homelab Telemetry Pipeline</title>
  <defs>
    <marker id="arrow-{theme_name}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto">
      <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="{t['text_dim']}"/>
    </marker>
    <marker id="arrow-accent-{theme_name}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto">
      <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="{t['key']}"/>
    </marker>
    <style>
      .node {{
        font-family: 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        font-size: 11px;
      }}
      .edge-label {{
        font-family: 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        font-size: 9.5px;
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="95" rx="10" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1"/>

{chr(10).join(edge_svg)}
{chr(10).join(node_svg)}
</svg>
"""


def render_flux_dag_svg(theme_name: str) -> str:
    """Render adaptive dark/light SVG for the exact FluxCD Kustomization reconciliation DAG."""
    t = THEMES[theme_name]
    # Exact nodes from marcinjurczak/homelab ARCHITECTURE.md & clusters/homelab/
    nodes = [
        (16, 86, 80, "bootstrap", None, False),
        (120, 86, 108, "infra-sources", None, False),
        (266, 24, 144, "infra-network", t["prompt"], False),
        (266, 86, 144, "infra-storage", t["prompt"], False),
        (266, 148, 144, "infra-controllers", t["prompt"], False),
        (462, 24, 158, "infra-gateway", t["accent"], False),
        (462, 86, 158, "infra-observability", t["accent"], False),
        (462, 148, 158, "infra-platform", t["accent"], False),
        (662, 86, 120, "infra-configs", t["warn"], False),
        (806, 86, 58, "apps", None, True),
    ]

    # All 15 exact dependency edges from marcinjurczak/homelab
    paths = [
        # bootstrap -> infra-sources
        "M 96 104 L 118 104",
        # infra-sources -> network, storage, controllers
        "M 228 96 C 246 96, 246 42, 264 42",
        "M 228 104 L 264 104",
        "M 228 112 C 246 112, 246 166, 264 166",
        # infra-network -> gateway, observability, platform
        "M 410 42 L 460 42",
        "M 410 46 C 436 46, 434 95, 460 95",
        "M 410 51 C 442 51, 430 156, 460 156",
        # infra-storage -> observability, platform
        "M 410 104 L 460 104",
        "M 410 110 C 436 110, 434 166, 460 166",
        # infra-controllers -> platform
        "M 410 166 C 434 166, 434 174, 460 174",
        # infra-controllers -> infra-configs (clean route beneath infra-platform)
        "M 410 175 C 434 175, 434 204, 462 204 L 620 204 C 644 204, 644 117, 660 117",
        # gateway, observability, platform -> infra-configs
        "M 620 42 C 640 42, 640 94, 660 94",
        "M 620 104 L 660 104",
        "M 620 166 C 640 166, 640 111, 660 111",
        # infra-configs -> apps
        "M 782 104 L 804 104",
    ]

    edge_svg = [
        f'  <path d="{d}" fill="none" stroke="{t["text_dim"]}" stroke-width="1.35" '
        f'opacity="0.88" marker-end="url(#dag-arrow-{theme_name})"/>'
        for d in paths
    ]

    node_svg: list[str] = []
    for x, y, w, label, dot_color, is_accent in nodes:
        fill = t["accent_fill"] if is_accent else t["bg"]
        stroke = t["key"] if is_accent else t["border"]
        text_fill = t["key"] if is_accent else t["text"]
        weight = ' font-weight="600"' if is_accent else ""
        cx = x + w / 2 + (5 if dot_color else 0)
        cy = y + 22
        dot = (
            f'\n  <circle cx="{x + 11}" cy="{y + 18}" r="2.8" fill="{dot_color}"/>'
            if dot_color
            else ""
        )
        node_svg.append(
            f'  <rect x="{x}" y="{y}" width="{w}" height="36" rx="6" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.4"/>{dot}\n'
            f'  <text x="{cx:.1f}" y="{cy}" text-anchor="middle" class="node" '
            f'fill="{text_fill}"{weight}>{esc(label)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="226" viewBox="0 0 880 226" role="img" aria-label="FluxCD parallel Kustomization reconciliation DAG">
  <title>FluxCD GitOps Reconciliation DAG</title>
  <defs>
    <marker id="dag-arrow-{theme_name}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.2" markerHeight="5.2" orient="auto">
      <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="{t['text_dim']}"/>
    </marker>
    <style>
      .node {{
        font-family: 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        font-size: 10.8px;
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="879" height="225" rx="10" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1"/>

{chr(10).join(edge_svg)}
{chr(10).join(node_svg)}
</svg>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate GitHub profile terminal SVGs.")
    parser.add_argument("--username", default=USERNAME, help="GitHub username")
    parser.add_argument("--out-dir", default="assets", help="Output directory for SVGs")
    args = parser.parse_args()

    token = resolve_token()
    user = fetch_github_data(args.username, token)
    now = dt.datetime.now(dt.timezone.utc)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for theme_name in ("dark", "light"):
        outputs = [
            (f"terminal-{theme_name}.svg", render_svg(user, theme_name, now)),
            (f"telemetry-flow-{theme_name}.svg", render_telemetry_flow_svg(theme_name)),
            (f"flux-dag-{theme_name}.svg", render_flux_dag_svg(theme_name)),
        ]
        for filename, svg in outputs:
            out_path = out_dir / filename
            out_path.write_text(svg, encoding="utf-8")
            print(f"Wrote {out_path} ({len(svg)} bytes)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
