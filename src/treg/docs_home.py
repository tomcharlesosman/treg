"""The docs home at /docs and its Markdown twin at /docs.md, rendered from one set of blocks."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from urllib.parse import quote

_GH = "https://github.com/superdesigndev/treg"
EDIT_URL = f"{_GH}/blob/main/src/treg/docs_home.py"


@dataclass(frozen=True)
class Job:
    job: str
    tool_id: str
    compare_href: str | None
    providers: int


@dataclass(frozen=True)
class Context:
    base: str
    hosted: bool
    routed: bool
    agents: tuple[tuple[str, str], ...] = ()   # (slug, name) of each /agents/<slug> page
    jobs: tuple[Job, ...] = ()
    endpoints: str = ""                          # the live headline count, e.g. "4,300+"
    platforms: str = ""


@dataclass
class Section:
    id: str
    nav: str
    heading: str
    blocks: list[tuple] = field(default_factory=list)


# ---------------------------------------------------------------- content

JOBS = (
    ("Read a web page as clean text", "treg.web.extract"),
    ("Search the web", "treg.web.search"),
    ("Google results for a query", "treg.google.serp.organic"),
    ("What ChatGPT answers, and the pages it cites", "treg.ai-search.chatgpt.scrape"),
    ("Search volume for keywords", "treg.google.keywords.volume"),
    ("A company's profile from its domain", "treg.companies.enrich"),
    ("Someone's work email", "treg.people.email.find"),
    ("Whether an email address will deliver", "treg.people.email.verify"),
    ("A LinkedIn profile", "treg.linkedin.user.profile"),
)


def setup_prompt(base: str) -> str:
    return f"set up treg — {base}/llms.txt"


def sections(ctx: Context) -> list[Section]:
    b = ctx.base
    out: list[Section] = []

    out.append(Section("call", "How a call works", "How does a call work?", [
        ("p", "You make the **real request** the provider documents: its own path, its own "
              "parameters, its own response. treg adds the credential on the server and relays the "
              "answer as it came back. It does not rewrite a provider's API, so the provider's own "
              "docs stay the reference for what each endpoint takes and returns."),
        ("code", "sh",
         f'curl -X POST "{b}/call/moz.web.url.metrics" \\\n'
         '  -H "X-Treg-Token: $TREG_TOKEN" -H "content-type: application/json" \\\n'
         """  -d '{"targets":["moz.com"]}'"""),
        ("p", "Put `/call/` in front of any endpoint id in the catalog. Search the catalog by what "
              "you want done, not by vendor: `GET /catalog/search?q=backlinks`, the MCP tool "
              "`catalog_search`, or `treg catalog search backlinks`."),
    ]))

    if ctx.routed:
        rows = [[j.job, f"`{j.tool_id}`",
                 f"[{j.providers} providers]({j.compare_href})" if j.compare_href else "—"]
                for j in ctx.jobs]
        blocks: list[tuple] = [
            ("p", "For a common job, call its **routed tool**, named `treg.<job>`. You send what "
                  "you know about the subject; treg tries providers in order, your team's own key "
                  "first and then the cheapest per answer, and returns the first answer."),
        ]
        if rows:
            blocks.append(("table", ["Job", "Routed tool", "Compared"], rows))
        blocks += [
            ("p", "Name a provider's own endpoint instead when you need fields or options only "
                  "that provider has. The comparison pages show each provider's price, measured "
                  "success rate and speed side by side."),
        ]
        out.append(Section("which", "Which tool to use", "Which tool should I use?", blocks))

    fail = [
        ("p", "A provider's own endpoint, such as `moz.web.url.metrics`, calls that provider and no "
              "other. If it fails, you get its answer, error included, and you decide what to try "
              "next."),
    ]
    if ctx.routed:
        fail += [
            ("p", "A routed `treg.<job>` tool moves on by itself: an error or a miss falls through "
                  "to the next provider. Every answer says which provider served it "
                  "(`_treg.served_by`, and the `X-Treg-Served-By` header) and what each attempt "
                  "cost (`_treg.tried`). A miss can be billed, so cap a run with "
                  "`X-Treg-Route-Max-Cost` ($1 per call by default)."),
        ]
    out.append(Section("fail", "When a provider fails", "What happens when a provider fails?", fail))

    out.append(Section("price", "Pricing", "How does pricing work?", [
        ("ul", [
            "Calls on treg's keys are metered from your team's prepaid balance at the provider's "
            "own rate, with no markup. There is no subscription and no seat fee.",
            "Your first team starts with **$1.00 of calls**.",
            "The price is known before you call: `treg catalog get <id>`, the MCP tool "
            "`catalog_get`, or the tool's catalog page.",
            "What a call cost comes back with it: the `X-Treg-Cost-Micro` header in integer "
            "micro-USD, or `cost_usd` over MCP.",
        ]),
        ("p", f"Rates by platform, with recorded runs: [pricing]({b}/pricing)."),
    ]))

    out.append(Section("keys", "Your own keys", "Can I use my own API keys?", [
        ("p", "Yes. Register your team's key for a provider and treg uses it for that provider's "
              "calls. A team's own key always comes before treg's, and calls on it are never "
              "metered. Your teammates and agents call through a treg token you can revoke, "
              "so the provider key is not copied onto their machines."),
        ("p", "If the provider refuses your key (a 401, 402, 403 or 429, or an out-of-credit "
              "answer), treg sends that call once more on treg's key, as an ordinary metered "
              "call, and marks the answer `X-Treg-Served-Via: own-key-fallback`. A team can turn "
              "this off in its settings."),
    ]))

    guides: list[str] = []
    if ctx.hosted:
        guides += [
            f"[The GTM engineering playbook]({b}/gtm-engineering): from defining an ICP to "
            "outreach, each chapter with a prompt to run in your agent, the rule to keep, and what "
            "happened when we ran it.",
            f"[Workflows]({b}/workflows): multi-step jobs run end to end, with every call, its "
            "provider and its cost.",
            f"[Use cases]({b}/use-cases): one job per page, with the calls that do it.",
        ]
    guides += [
        f"[Tutorial]({b}/tutorial): a team, a shared key and a revoked token, on one machine.",
        f"[API reference]({b}/docs/reference): every route, rendered from the OpenAPI schema.",
    ]
    out.append(Section("guides", "Guides", "Where do I go next?", [("ul", guides)]))

    agents_md = [
        f"[`{b}/llms.txt`]({b}/llms.txt): where to point an agent. It sets the agent up and "
        "links everything below.",
        f"[`{b}/skill.md`]({b}/skill.md): the guide to calls, prices, errors and retries that "
        "the installer puts in your agent.",
        f"`{b}/mcp/`: the MCP server, with a bearer token or OAuth.",
        f"[`{b}/openapi.json`]({b}/openapi.json): the OpenAPI schema for every route.",
        f"[`{b}/docs.md`]({b}/docs.md): this page as Markdown.",
    ]
    if ctx.hosted:
        agents_md.append("Workflow, use-case and agent setup pages also answer at their URL plus "
                         "`.md`.")
    out.append(Section("agents", "For agents", "What can my agent read?", [("ul", agents_md)]))
    return out


# ---------------------------------------------------------------- inline markup

_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_CODE = re.compile(r"`([^`]+)`")
_BOLD = re.compile(r"\*\*([^*]+)\*\*")


def inline_html(text: str) -> str:
    out = []
    pos = 0
    for m in _LINK.finditer(text):
        out.append(_spans_html(text[pos:m.start()]))
        out.append(f'<a href="{html.escape(m.group(2))}">{_spans_html(m.group(1))}</a>')
        pos = m.end()
    out.append(_spans_html(text[pos:]))
    return "".join(out)


def _spans_html(text: str) -> str:
    parts = _CODE.split(text)
    return "".join(f"<code>{html.escape(p)}</code>" if i % 2
                   else _BOLD.sub(r"<b>\1</b>", html.escape(p, quote=False))
                   for i, p in enumerate(parts))


# ---------------------------------------------------------------- Markdown

def render_markdown(ctx: Context) -> str:
    b = ctx.base
    lines = [
        "# treg docs",
        "",
        f"treg gives your agent ready-to-call APIs across {ctx.platforms or 'many'} platforms "
        "through one token: search results, AI answers, web pages, people and company data, "
        "social, ads and more. Calls on treg's keys are metered at the provider's own rate, with "
        "no markup.",
        "",
        "## Set up with your coding agent",
        "",
        "Send this to Claude Code, Codex, Cursor or any agent that can run a shell:",
        "",
        "```",
        setup_prompt(b),
        "```",
        "",
        f"The agent reads [`{b}/llms.txt`]({b}/llms.txt), installs the treg CLI and its skill with "
        f"[`{b}/install.sh`]({b}/install.sh), and opens a browser for you to sign in.",
        "",
        "By hand:",
        "",
        "```sh",
        f"curl -fsSL {b}/install.sh | sh",
        "treg login",
        """treg call treg.google.serp.organic --data '{"q":"best crm for startups"}'"""
        if ctx.routed else "treg catalog search \"google results\"",
        "```",
        "",
    ]
    if ctx.agents:
        lines += ["Setup pages: " + ", ".join(f"[{n}]({b}/agents/{s})" for s, n in ctx.agents) + ".",
                  ""]
    for sec in sections(ctx):
        lines += [f"## {sec.heading}", ""]
        for blk in sec.blocks:
            lines += _block_md(blk) + [""]
    return "\n".join(lines).rstrip() + "\n"


def _block_md(blk: tuple) -> list[str]:
    kind = blk[0]
    if kind == "p":
        return [blk[1]]
    if kind == "code":
        return [f"```{blk[1]}", blk[2], "```"]
    if kind == "ul":
        return [f"- {item}" for item in blk[1]]
    if kind == "table":
        head, rows = blk[1], blk[2]
        return (["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                + ["| " + " | ".join(r) + " |" for r in rows])
    raise ValueError(kind)


# ---------------------------------------------------------------- HTML

def _block_html(blk: tuple) -> str:
    kind = blk[0]
    if kind == "p":
        return f"<p>{inline_html(blk[1])}</p>"
    if kind == "code":
        return f'<div class="dh-code"><button class="dh-copy" type="button" aria-label="Copy">' \
               f'copy</button><pre><code>{html.escape(blk[2])}</code></pre></div>'
    if kind == "ul":
        return "<ul>" + "".join(f"<li>{inline_html(i)}</li>" for i in blk[1]) + "</ul>"
    if kind == "table":
        head = "".join(f"<th>{html.escape(h)}</th>" for h in blk[1])
        body = "".join("<tr>" + "".join(f"<td>{inline_html(c)}</td>" for c in r) + "</tr>"
                       for r in blk[2])
        return f'<div class="dh-table"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    raise ValueError(kind)


def render_html(ctx: Context) -> str:
    b = html.escape(ctx.base)
    secs = sections(ctx)
    prompt = html.escape(setup_prompt(ctx.base))
    routed_call = ("""treg call treg.google.serp.organic --data '{"q":"best crm for startups"}'"""
                   if ctx.routed else 'treg catalog search "google results"')
    http_call = (f'curl -X POST "{ctx.base}/call/treg.google.serp.organic" \\\n'
                 '  -H "X-Treg-Token: $TREG_TOKEN" \\\n'
                 """  -d '{"q":"best crm for startups"}'""" if ctx.routed else
                 f'curl "{ctx.base}/catalog/search?q=google+results"')
    mcp_cfg = ('{\n  "mcpServers": {\n    "treg": {\n'
               f'      "url": "{ctx.base}/mcp/",\n'
               '      "headers": { "Authorization": "Bearer <your team token>" }\n    }\n  }\n}')
    tabs = [
        ("cli", "CLI", f"curl -fsSL {ctx.base}/install.sh | sh\ntreg login\n{routed_call}"),
        ("http", "HTTP", http_call),
        ("mcp", "MCP", mcp_cfg),
    ]
    tab_buttons = "".join(
        f'<button type="button" role="tab" id="t-{k}" aria-controls="p-{k}" '
        f'aria-selected="{"true" if i == 0 else "false"}"{"" if i == 0 else " tabindex=-1"}>{lab}</button>'
        for i, (k, lab, _) in enumerate(tabs))
    tab_panels = "".join(
        f'<div class="dh-code" role="tabpanel" id="p-{k}" aria-labelledby="t-{k}"{"" if i == 0 else " hidden"}>'
        f'<button class="dh-copy" type="button" aria-label="Copy">copy</button>'
        f'<pre><code>{html.escape(code)}</code></pre></div>'
        for i, (k, _, code) in enumerate(tabs))

    paths = [
        ("Give my agent tools", "Set it up in Claude Code, Codex, Cursor and others, then ask in "
         "plain words.", f"{b}/agents" if ctx.hosted else "#setup", "Agents"),
    ]
    if ctx.hosted:
        paths += [
            ("Run a proven workflow", "Lead lists, AI search visibility, ad research: every call, "
             "provider and cost from a real run.", f"{b}/workflows", "Workflows"),
            ("Learn GTM engineering", "A playbook from ICP to outreach, with prompts and the rule "
             "to keep at each step.", f"{b}/gtm-engineering", "Playbook"),
        ]
    paths += [
        ("Call the HTTP API", "One base URL and one token. Every route, from the OpenAPI schema.",
         f"{b}/docs/reference", "Reference"),
    ]
    cards = "".join(
        f'<a class="dh-card" href="{href}"><span class="dh-k">{html.escape(k)}</span>'
        f'<b>{html.escape(t)}</b><span>{html.escape(d)}</span><i aria-hidden="true">→</i></a>'
        for t, d, href, k in paths)

    agent_links = "".join(f'<a href="{b}/agents/{html.escape(s)}">{html.escape(n)}</a>'
                          for s, n in ctx.agents)
    body_secs = "".join(
        f'<section id="{s.id}" class="dh-sec"><h2><a class="dh-anchor" href="#{s.id}">'
        f"{html.escape(s.heading)}</a></h2>" + "".join(_block_html(x) for x in s.blocks) + "</section>"
        for s in secs)

    side_guides = "".join(
        f'<a href="{b}{p}">{lab}</a>' for p, lab in (
            (("/gtm-engineering", "GTM playbook"), ("/workflows", "Workflows"),
             ("/use-cases", "Use cases")) if ctx.hosted else ())
        + (("/tutorial", "Tutorial"),))
    side_agents = (f'<div class="dh-side-lab">Agent setup</div>{agent_links}' if agent_links else "")
    outline = "".join(f'<a href="#{s.id}">{html.escape(s.nav)}</a>' for s in secs)
    md_url = f"{ctx.base}/docs.md"
    ask_q = quote(f"Read {md_url} and answer my questions about treg.")

    page = f"""<main class="dh">
<aside class="dh-side" aria-label="Docs">
  <details class="dh-side-in" open>
    <summary>Docs menu</summary>
    <div class="dh-side-lab">Start</div>
    <a href="/docs" aria-current="page">Overview</a>
    <a href="#setup">Set up your agent</a>
    <a href="{b}/pricing">Pricing</a>
    <div class="dh-side-lab">Guides</div>
    {side_guides}
    {side_agents}
    <div class="dh-side-lab">Reference</div>
    <a href="{b}/docs/reference">API reference</a>
    <a href="{b}/openapi.json">openapi.json</a>
    <a href="{b}/catalog">Catalog</a>
    <a href="{b}/llms.txt">llms.txt</a>
  </details>
</aside>
<article class="dh-main">
  <div class="dh-head">
    <div class="crumbs"><a href="/">treg</a> / docs</div>
    <div class="dh-actions">
      <div class="dh-menu">
        <button type="button" class="dh-btn" data-copy-page>Copy page</button><button type="button"
          class="dh-btn dh-caret" aria-haspopup="true" aria-expanded="false" aria-label="More ways to read this page">▾</button>
        <div class="dh-pop" role="menu" hidden>
          <button type="button" role="menuitem" data-copy-page><b>Copy page</b><span>As Markdown, for an LLM</span></button>
          <a role="menuitem" href="{b}/docs.md"><b>View as Markdown</b><span>The same page, plain text</span></a>
          <a role="menuitem" href="{b}/llms.txt"><b>llms.txt</b><span>The index agents start from</span></a>
          <a role="menuitem" href="https://claude.ai/new?q={ask_q}" target="_blank" rel="noopener"><b>Open in Claude ↗</b><span>Ask questions about this page</span></a>
          <a role="menuitem" href="https://chatgpt.com/?q={ask_q}" target="_blank" rel="noopener"><b>Open in ChatGPT ↗</b><span>Ask questions about this page</span></a>
        </div>
      </div>
    </div>
  </div>
  <h1>treg docs</h1>
  <p class="lede">Give your agent {html.escape(ctx.endpoints or "ready-to-call")} APIs across
  {html.escape(ctx.platforms or "many")} platforms through one token. Start with the prompt below;
  the rest of this page is how it works.</p>

  <section id="setup" class="dh-setup">
    <div class="dh-setup-lab">Set up with your coding agent</div>
    <div class="dh-prompt"><code>{prompt}</code><button class="dh-copy dh-copy-inv" type="button"
      data-text="{prompt}" aria-label="Copy the setup prompt">copy</button></div>
    <p class="dh-setup-note">Works in Claude Code, Codex, Cursor and any agent that can run a shell.
    It installs the treg CLI and skill and opens a browser for you to sign in. See exactly what it
    tells your agent: <a href="{b}/llms.txt">llms.txt</a> · <a href="{b}/install.sh">install.sh</a>.</p>
  </section>

  <div class="dh-hand">
    <div class="dh-tabs" role="tablist" aria-label="Set up by hand">{tab_buttons}</div>
    {tab_panels}
  </div>

  <h2 class="dh-paths-h">Choose your path</h2>
  <div class="dh-cards">{cards}</div>

  {body_secs}

  <footer class="dh-foot">
    <a href="{EDIT_URL}" target="_blank" rel="noopener">Edit this page on GitHub ↗</a>
    <a href="{_GH}/issues/new?title=docs%3A%20" target="_blank" rel="noopener">Report a problem ↗</a>
  </footer>
</article>
<nav class="dh-toc" aria-label="On this page">
  <div class="dh-side-lab">On this page</div>
  <a href="#setup">Set up</a>
  {outline}
</nav>
</main>"""
    return page.replace(f'href="{b}/', 'href="/')


CSS = """
.dh{max-width:1240px;margin:0 auto;padding:8px 28px 64px;display:grid;
  grid-template-columns:200px minmax(0,1fr) 170px;gap:48px;align-items:start}
.dh-side,.dh-toc{position:sticky;top:84px;font-size:13.5px}
.dh-side-in>summary{display:none}
.dh-side a,.dh-toc a{display:block;color:var(--muted);padding:4px 0 4px 10px;border-left:1px solid var(--line);
  line-height:1.35}
.dh-side a:hover,.dh-toc a:hover{color:var(--ink);text-decoration:none;border-left-color:var(--line2)}
.dh-side a[aria-current],.dh-toc a.on{color:var(--ink);border-left-color:var(--ink);font-weight:500}
.dh-side-lab{font-family:var(--mono);font-size:11px;letter-spacing:.06em;text-transform:uppercase;
  color:var(--muted2);margin:18px 0 6px}
.dh-side-lab:first-of-type{margin-top:4px}
.dh-main{max-width:760px}
.dh-head{display:flex;justify-content:space-between;align-items:center;gap:12px;margin:22px 0 10px}
.dh-head .crumbs{margin:0}
.dh-main h1{margin:6px 0 0}
.dh-main .lede{margin-top:14px}
.dh-menu{position:relative;display:flex}
.dh-btn{font:500 13px var(--sans);color:var(--ink);background:var(--surface);border:1px solid var(--line2);
  padding:6px 12px;cursor:pointer;border-radius:9px 0 0 9px}
.dh-btn.dh-caret{border-left:0;border-radius:0 9px 9px 0;padding:6px 9px}
.dh-btn:hover{background:var(--panel)}
.dh-pop{position:absolute;right:0;top:calc(100% + 6px);z-index:20;width:280px;background:var(--surface);
  border-radius:12px;box-shadow:var(--shadow-lg);border:1px solid var(--line);padding:6px}
.dh-pop a,.dh-pop button{display:block;width:100%;text-align:left;background:none;border:0;cursor:pointer;
  padding:8px 10px;border-radius:8px;color:var(--ink);font:inherit}
.dh-pop a:hover,.dh-pop button:hover{background:var(--panel);text-decoration:none}
.dh-pop b{display:block;font-weight:550;font-size:13.5px}
.dh-pop span{display:block;color:var(--muted);font-size:12px}
.dh-setup{margin:28px 0 0;background:var(--inverse);color:var(--inverse-ink);border-radius:var(--r);
  padding:20px 22px 18px;scroll-margin-top:90px}
.dh-setup-lab{font-family:var(--mono);font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;
  color:#a9a9a4}
.dh-prompt{display:flex;align-items:center;gap:12px;margin:12px 0 0;background:#ffffff12;
  border:1px solid #ffffff1f;border-radius:10px;padding:12px 12px 12px 16px}
.dh-prompt code{flex:1;font-family:var(--mono);font-size:15px;color:#fff;overflow-wrap:anywhere}
.dh-setup-note{margin:12px 0 0;font-size:13.5px;color:#c9c9c4;line-height:1.55}
.dh-setup-note a{color:#fff;text-decoration:underline;text-decoration-color:#ffffff55;text-underline-offset:3px}
.dh-hand{margin:14px 0 0}
.dh-tabs{display:flex;gap:4px;margin-bottom:-1px}
.dh-tabs button{font:500 12.5px var(--mono);background:none;border:1px solid transparent;border-bottom:0;
  color:var(--muted);padding:6px 12px;border-radius:9px 9px 0 0;cursor:pointer}
.dh-tabs button[aria-selected=true]{background:var(--surface);color:var(--ink);border-color:var(--line)}
.dh-hand .dh-code{border-top-left-radius:0}
.dh-code{position:relative;background:var(--surface);border:1px solid var(--line);border-radius:var(--rb);
  margin:12px 0 16px}
.dh-hand .dh-code{margin:0}
.dh-code pre{margin:0;padding:14px 64px 14px 16px;overflow-x:auto;font:13px/1.6 var(--mono);color:var(--ink)}
.dh-copy{position:absolute;top:8px;right:8px;font:500 11.5px var(--mono);color:var(--muted);
  background:var(--panel);border:1px solid var(--line);border-radius:7px;padding:3px 8px;cursor:pointer}
.dh-copy:hover{color:var(--ink)}
.dh-copy-inv{position:static;background:#ffffff1a;border-color:#ffffff2e;color:#fff}
.dh-copy-inv:hover{color:#fff;background:#ffffff2e}
.dh-paths-h{font-size:20px;font-weight:650;letter-spacing:-.01em;margin:44px 0 12px}
.dh-cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.dh-card{position:relative;display:flex;flex-direction:column;gap:4px;background:var(--surface);
  border:1px solid var(--line);border-radius:var(--r);padding:16px 40px 16px 16px;color:var(--ink);
  transition:box-shadow .18s var(--ease),transform .18s var(--ease)}
.dh-card:hover{text-decoration:none;box-shadow:var(--shadow-md);transform:translateY(-1px)}
.dh-card .dh-k{font-family:var(--mono);font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--green)}
.dh-card b{font-size:15.5px;font-weight:600}
.dh-card span:last-of-type{color:var(--muted);font-size:13.5px;line-height:1.45}
.dh-card i{position:absolute;right:16px;top:16px;font-style:normal;color:var(--muted2)}
.dh-sec{scroll-margin-top:90px;margin-top:40px}
.dh-sec h2{font-size:20px;font-weight:650;letter-spacing:-.01em;margin:0 0 10px}
.dh-anchor{color:inherit}
.dh-anchor:hover{text-decoration:none}
.dh-anchor:hover::after{content:" #";color:var(--muted2)}
.dh-sec p,.dh-sec li{color:var(--muted);font-size:15px;line-height:1.65}
.dh-sec p{margin:0 0 12px}
.dh-sec ul{margin:0 0 12px;padding-left:20px}
.dh-sec li{margin:4px 0}
.dh-sec b{color:var(--ink);font-weight:600}
.dh-sec code,.dh-table code{font-family:var(--mono);font-size:13px;background:var(--panel2);
  border-radius:5px;padding:1px 5px;color:var(--ink)}
.dh-sec pre code{background:none;padding:0}
.dh-table{overflow-x:auto;margin:6px 0 16px;border:1px solid var(--line);border-radius:var(--rb);background:var(--surface)}
.dh-table table{border-collapse:collapse;width:100%;font-size:14px}
.dh-table th{text-align:left;font:500 11.5px var(--mono);letter-spacing:.05em;text-transform:uppercase;
  color:var(--muted2);padding:10px 14px;border-bottom:1px solid var(--line);background:var(--panel)}
.dh-table td{padding:10px 14px;border-bottom:1px solid var(--line);vertical-align:top;color:var(--ink)}
.dh-table tr:last-child td{border-bottom:0}
.dh-table td:last-child{white-space:nowrap}
.dh-foot{display:flex;gap:20px;margin-top:48px;padding-top:18px;border-top:1px solid var(--line);font-size:13.5px}
.dh-foot a{color:var(--muted)}
@media (max-width:1100px){.dh{grid-template-columns:190px minmax(0,1fr);gap:36px}.dh-toc{display:none}}
@media (max-width:820px){
  .dh{grid-template-columns:minmax(0,1fr);gap:0;padding:4px 20px 48px}
  .dh-side{position:static;order:2;margin-top:8px}
  .dh-side-in{background:var(--surface);border:1px solid var(--line);border-radius:var(--rb);padding:4px 14px 12px}
  .dh-side-in>summary{display:block;cursor:pointer;font-weight:550;padding:8px 0}
  .dh-main{order:1}
  .dh-cards{grid-template-columns:minmax(0,1fr)}
  .dh-head{margin-top:10px}
  .dh-code pre{padding:38px 16px 14px}
}
"""

JS = """
(function(){
  function track(e,p){try{if(window.TregTracking)window.TregTracking.capture(e,p||{})}catch(x){}}
  function flash(b){var t=b.textContent;b.textContent='copied';setTimeout(function(){b.textContent=t},1400)}
  function copy(text,b){(navigator.clipboard?navigator.clipboard.writeText(text):Promise.reject())
    .then(function(){if(b)flash(b)},function(){})}
  document.querySelectorAll('.dh-copy').forEach(function(b){b.addEventListener('click',function(){
    var t=b.getAttribute('data-text');if(!t){var c=b.parentNode.querySelector('pre');t=c?c.innerText:''}
    var sec=b.closest('[id]');track('docs_copied',{what:b.getAttribute('data-text')?'setup_prompt':'code',
      section:sec?sec.id:''});copy(t,b)})});
  document.querySelectorAll('.dh-card,.dh-pop a').forEach(function(a){a.addEventListener('click',function(){
    track(a.classList.contains('dh-card')?'docs_path_clicked':'docs_read_as',{target:a.getAttribute('href')})})});
  var pop=document.querySelector('.dh-pop'),caret=document.querySelector('.dh-caret');
  function shut(){if(pop){pop.hidden=true;caret.setAttribute('aria-expanded','false')}}
  if(caret)caret.addEventListener('click',function(e){e.stopPropagation();var o=pop.hidden;pop.hidden=!o;
    caret.setAttribute('aria-expanded',String(o))});
  document.addEventListener('click',function(e){if(pop&&!pop.contains(e.target))shut()});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')shut()});
  document.querySelectorAll('[data-copy-page]').forEach(function(b){b.addEventListener('click',function(){
    track('docs_copied',{what:'page'});
    fetch('/docs.md').then(function(r){return r.text()}).then(function(t){
      copy(t,b.tagName==='BUTTON'&&b.classList.contains('dh-btn')?b:document.querySelector('.dh-btn'));shut()})})});
  var tabs=[].slice.call(document.querySelectorAll('.dh-tabs [role=tab]'));
  function pick(t){tabs.forEach(function(x){var on=x===t;x.setAttribute('aria-selected',String(on));
    x.tabIndex=on?0:-1;document.getElementById(x.getAttribute('aria-controls')).hidden=!on})}
  tabs.forEach(function(t,i){t.addEventListener('click',function(){pick(t);track('docs_tab',{tab:t.textContent})});
    t.addEventListener('keydown',function(e){var d=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;
      if(d){var n=tabs[(i+d+tabs.length)%tabs.length];pick(n);n.focus()}})});
  var links=[].slice.call(document.querySelectorAll('.dh-toc a'));
  if('IntersectionObserver' in window&&links.length){var io=new IntersectionObserver(function(es){
    es.forEach(function(e){if(e.isIntersecting){links.forEach(function(a){
      a.classList.toggle('on',a.getAttribute('href')==='#'+e.target.id)})}})},{rootMargin:'-20% 0px -70% 0px'});
    links.forEach(function(a){var s=document.querySelector(a.getAttribute('href'));if(s)io.observe(s)})}
})();
"""
