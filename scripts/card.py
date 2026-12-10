#!/usr/bin/env python3
"""
Generates an AI-coding-agent terminal session card (dark + light SVG) for the GitHub profile README.

Runs daily in GitHub Actions (see .github/workflows/card.yml). Static info lives in
PROFILE / SECTIONS below — edit those to update the card. Live GitHub stats are pulled
from the GraphQL API using GITHUB_TOKEN (or ACCESS_TOKEN if you add a PAT secret, which
also counts private contributions).
"""
import datetime as dt
import html
import json
import os
import urllib.request

USER = "Gokuljawahar"
# Career start — drives the "Uptime" line. Adjust to your actual joining date.
CAREER_START = dt.date(2023, 6, 1)



def uptime() -> str:
    today = dt.date.today()
    y = today.year - CAREER_START.year
    m = today.month - CAREER_START.month
    d = today.day - CAREER_START.day
    if d < 0:
        m -= 1
        prev_month_end = today.replace(day=1) - dt.timedelta(days=1)
        d += prev_month_end.day
    if m < 0:
        y -= 1
        m += 12
    plural = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    return f"{plural(y, 'year')}, {plural(m, 'month')}, {plural(d, 'day')}"


# ---------------------------------------------------------------- GitHub stats
def gql(query: str, variables: dict, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def github_stats() -> dict:
    token = os.environ.get("ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        return {}
    base = gql(
        """query($login:String!){ user(login:$login){
             createdAt followers{totalCount}
             repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,REPOSITORY]){totalCount}
           }}""",
        {"login": USER},
        token,
    )["user"]

    repos, stars, cursor = 0, 0, None
    while True:
        page = gql(
            """query($login:String!,$after:String){ user(login:$login){
                 repositories(ownerAffiliations:OWNER, first:100, after:$after){
                   totalCount nodes{stargazerCount} pageInfo{hasNextPage endCursor}}}}""",
            {"login": USER, "after": cursor},
            token,
        )["user"]["repositories"]
        repos = page["totalCount"]
        stars += sum(n["stargazerCount"] for n in page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    commits, this_year = 0, 0
    start_year = int(base["createdAt"][:4])
    now = dt.datetime.now(dt.timezone.utc)
    for year in range(start_year, now.year + 1):
        frm = f"{year}-01-01T00:00:00Z"
        to = now.strftime("%Y-%m-%dT%H:%M:%SZ") if year == now.year else f"{year}-12-31T23:59:59Z"
        c = gql(
            """query($login:String!,$from:DateTime!,$to:DateTime!){ user(login:$login){
                 contributionsCollection(from:$from,to:$to){
                   totalCommitContributions restrictedContributionsCount
                   contributionCalendar{totalContributions}}}}""",
            {"login": USER, "from": frm, "to": to},
            token,
        )["user"]["contributionsCollection"]
        commits += c["totalCommitContributions"] + c["restrictedContributionsCount"]
        if year == now.year:
            this_year = c["contributionCalendar"]["totalContributions"]

    return {
        "repos": repos,
        "contributed": base["repositoriesContributedTo"]["totalCount"],
        "stars": stars,
        "commits": commits,
        "followers": base["followers"]["totalCount"],
        "this_year": this_year,
    }


# ---------------------------------------------------------------- card content
THEMES = {
    "dark": dict(bg="#1a1a1a", border="#3a3a3a", text="#e6e6e6", muted="#8a8a8a", accent="#d97757",
                 ok="#6cc070", tool="#e6e6e6", hi="#f0b37e", link="#8ab4f8", box="#d97757", sel="#2a2a2a"),
    "light": dict(bg="#faf9f5", border="#d6d3cc", text="#1f1f1f", muted="#6b6b6b", accent="#c15f3c",
                  ok="#2e7d32", tool="#1f1f1f", hi="#a8521f", link="#1a5fb4", box="#c15f3c", sel="#efece4"),
}
FONT = 15
CW = 9.03          # monospace advance at 15px
LH = 22
W = 980
X0 = 24            # left text margin
IND = X0 + CW * 2  # indent after "⏺ "


def e(t: str) -> str:
    return html.escape(t, quote=False)


def body(stats: dict):
    """Each line: list of (css_class, text) spans, with optional ('x', indent_px) first."""
    s = lambda k: f"{stats[k]:,}" if k in stats else "…"
    yr = dt.date.today().year
    dot = [("dot", "⏺ ")]
    sub = lambda *spans: [("x", IND), ("m", "⎿  "), *spans]
    cont = lambda *spans: [("x", IND + CW * 3), *spans]
    return [
        [("m", "> "), ("t", "who is gokul? keep it short, they're busy")],
        [],
        dot + [("b", "Read"), ("t", "(~/gokul/profile.md)")],
        sub(("t", "Read "), ("b", "3.5 years"), ("t", " of history")),
        [],
        dot + [("t", "Gokul is an "), ("h", "AI Engineer"), ("t", " at "), ("h", "Relevantz"),
               ("t", " (AI Engineering Practice Office) — a full-stack")],
        [("x", IND), ("t", "dev turned builder of "), ("h", "agentic systems"), ("t", ", "),
         ("h", "code knowledge graphs"), ("t", " and "), ("h", "enterprise RAG"), ("t", ".")],
        [("x", IND), ("m", "• "), ("t", "Uptime:  "), ("v", uptime())],
        [("x", IND), ("m", "• "), ("t", "Shell:   "), ("v", "LangGraph + MCP · Neo4j · LlamaIndex · Bedrock")],
        [("x", IND), ("m", "• "), ("t", "Ships:   "), ("v", "PHP → NestJS modernization of a 500+ API SaaS, forward-deployed")],
        [("x", IND), ("m", "• "), ("t", "Trophy:  "), ("v", "SmartContext RAG — 3rd Prize, RDevX Build 2025")],
        [("x", IND), ("m", "• "), ("t", "Runs on: "), ("v", "Ubuntu · Kiro · Cursor · Antigravity · Python · TypeScript")],
        [],
        dot + [("b", "Bash"), ("t", f"(gh api graphql -f login={USER})")],
        sub(("t", "repos "), ("v", s("repos")), ("m", " · "), ("t", "stars "), ("v", s("stars")),
            ("m", " · "), ("t", "commits "), ("v", s("commits")), ("m", " · "),
            ("t", "followers "), ("v", s("followers")), ("m", " · "), ("t", f"{yr} contribs "), ("v", s("this_year"))),
        [],
        dot + [("b", "Update Todos"), ("m", "  hackathon season · nov–dec '26")],
        sub(("ok", "☒ "), ("done", "VibeCup × TableMatch"), ("m", "  Builder Pop-Up: Chennai")),
        cont(("ok", "☒ "), ("done", "Care Package"), ("m", "  Reddit Game of the Day (Devvit)")),
        cont(("t", "☐ "), ("h", "KnowShip"), ("m", "  Atlassian Codegeist · Forge + Rovo")),
        cont(("t", "☐ "), ("h", "legacy-alchemy"), ("m", "  Kiroween · Skeleton Crew")),
        cont(("t", "☐ "), ("h", "LivingPlus"), ("m", "  #BuildHybridAI · Build 2036")),
        cont(("t", "☐ "), ("h", "Deadline CI"), ("m", "  QNX Global Hackathon")),
        cont(("t", "☐ "), ("h", "The Booth"), ("m", "  CoinGecko × Superteam")),
        cont(("t", "☐ "), ("h", "ProofPath"), ("m", "  RDevX Build 2026")),
        cont(("t", "☐ "), ("t", "Shotcaller"), ("m", "  Cloud9 × JetBrains · Jan '27")),
        [],
        dot + [("t", "Reach him at "), ("l", "gokuljawahar@zohomail.in"), ("t", " or "),
               ("l", "linkedin.com/in/gokul-jawahar-dev"), ("t", ".")],
        [],
        ["SPINNER"],
    ]


def render(theme: str, stats: dict) -> str:
    c = THEMES[theme]
    lines = body(stats)
    head_y = 44
    box_h = 96
    y0 = head_y + box_h + 34
    end_y = y0 + len(lines) * LH
    input_y = end_y + 6
    H = input_y + 46 + 40
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'font-family="\'JetBrains Mono\', Menlo, Consolas, \'DejaVu Sans Mono\', monospace" font-size="{FONT}px">',
        f'<style>.t{{fill:{c["text"]}}}.m{{fill:{c["muted"]}}}.a{{fill:{c["accent"]}}}.b{{fill:{c["tool"]};font-weight:bold}}'
        f'.h{{fill:{c["hi"]}}}.v{{fill:{c["text"]};font-weight:bold}}.ok{{fill:{c["ok"]}}}'
        f'.done{{fill:{c["muted"]};text-decoration:line-through}}.l{{fill:{c["link"]};text-decoration:underline}}'
        f'.dot{{fill:{c["ok"]}}}</style>',
        f'<rect width="{W}" height="{H}" rx="12" fill="{c["bg"]}" stroke="{c["border"]}"/>',
        '<circle cx="22" cy="20" r="6" fill="#ff5f56"/><circle cx="42" cy="20" r="6" fill="#ffbd2e"/>'
        '<circle cx="62" cy="20" r="6" fill="#27c93f"/>',
        f'<text x="{W/2}" y="25" text-anchor="middle" class="m" font-size="13px">gokul — ~/relevantz/aipo — zsh</text>',
        # welcome box
        f'<rect x="{X0}" y="{head_y}" width="{CW*58:.0f}" height="{box_h}" rx="8" fill="none" stroke="{c["box"]}"/>',
        f'<text x="{X0+16}" y="{head_y+30}" xml:space="preserve"><tspan class="a">✻ </tspan>'
        f'<tspan class="t">Welcome to </tspan><tspan class="t" font-weight="bold">gokul.code</tspan><tspan class="t">!</tspan></text>',
        f'<text x="{X0+16+CW*2:.1f}" y="{head_y+56}" class="m" xml:space="preserve">/help for help, /hire to start a conversation</text>',
        f'<text x="{X0+16+CW*2:.1f}" y="{head_y+78}" class="m" xml:space="preserve">cwd: /home/gokul/relevantz/aipo</text>',
    ]
    y = y0
    for ln in lines:
        if ln == ["SPINNER"]:
            glyphs = "·✢✳✶✻✽"
            n = len(glyphs)
            for i, g in enumerate(glyphs):
                vals = ";".join("1" if j == i else "0" for j in range(n))
                o.append(f'<text x="{X0}" y="{y}" class="a" opacity="{1 if i == 0 else 0}">{e(g)}'
                         f'<animate attributeName="opacity" values="{vals}" dur="1.2s" calcMode="discrete" '
                         f'repeatCount="indefinite"/></text>')
            o.append(f'<text x="{X0+CW*2:.1f}" y="{y}" xml:space="preserve"><tspan class="a">Shipping the next build…</tspan>'
                     f'<tspan class="m"> (esc to interrupt · ↑ 3.5y of context)</tspan></text>')
        elif ln:
            x = X0
            spans = ln
            if spans[0][0] == "x":
                x = spans[0][1]
                spans = spans[1:]
            inner = "".join(f'<tspan class="{cl}">{e(tx)}</tspan>' for cl, tx in spans)
            o.append(f'<text x="{x:.1f}" y="{y}" xml:space="preserve">{inner}</text>')
        y += LH
    # input box
    o.append(f'<rect x="{X0}" y="{input_y}" width="{W-2*X0}" height="40" rx="8" fill="none" stroke="{c["border"]}"/>')
    prompt = "/hire gokul --role \"AI Engineer\""
    o.append(f'<text x="{X0+14}" y="{input_y+26}" xml:space="preserve"><tspan class="t">&gt; </tspan>'
             f'<tspan class="t">{e(prompt)}</tspan></text>')
    cx = X0 + 14 + CW * (2 + len(prompt)) + 2
    o.append(f'<rect x="{cx:.1f}" y="{input_y+12}" width="9" height="18" fill="{c["text"]}">'
             f'<animate attributeName="opacity" values="1;1;0;0" dur="1.1s" repeatCount="indefinite"/></rect>')
    stamp = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %H:%M IST")
    o.append(f'<text x="{X0+14}" y="{input_y+64}" class="m" font-size="13px">? for shortcuts</text>')
    o.append(f'<text x="{W-X0-14}" y="{input_y+64}" text-anchor="end" class="m" font-size="13px">'
             f'auto-updated {e(stamp)} · ✓ stats live</text>')
    o.append("</svg>")
    return "\n".join(o)

def main():
    try:
        stats = github_stats()
    except Exception as ex:  # keep the card building even if the API hiccups
        print("stats fetch failed:", ex)
        stats = {}
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for theme in THEMES:
        path = os.path.join(root, "assets", f"card-{theme}.svg")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(render(theme, stats))
        print("wrote", path)


if __name__ == "__main__":
    main()
