"""The docs home at /docs, its Markdown twin, and the API reference at /docs/reference."""

from __future__ import annotations

import re

from treg import docs_home
from treg.routers import web


async def test_docs_home_leads_with_the_setup_prompt(clients):
    r = await clients.get("/docs")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert "set up treg — https://treg.to/llms.txt" in r.text
    assert 'href="/docs/reference"' in r.text
    assert 'rel="alternate" type="text/markdown"' in r.text
    assert 'href="https://treg.to/' not in r.text.split("<main", 1)[1].split("</main>", 1)[0]


async def test_html_and_markdown_ask_the_same_questions(clients):
    page = (await clients.get("/docs")).text
    md = await clients.get("/docs.md")
    assert md.status_code == 200
    assert md.headers["content-type"].startswith("text/markdown")
    for heading in re.findall(r"^## (.+\?)$", md.text, re.M):
        assert heading.replace("'", "&#x27;") in page or heading in page


async def test_every_routed_job_links_a_live_comparison(clients):
    ctx = web._docs_home_context()
    if not ctx.routed:
        assert "## Which tool should I use?" not in (await clients.get("/docs.md")).text
        return
    assert ctx.jobs, "no routed job in the table: a tool id in docs_home.JOBS was renamed"
    for job in ctx.jobs:
        assert job.compare_href, job.tool_id
        path = job.compare_href.removeprefix(ctx.base)
        assert (await clients.get(path)).status_code == 200, path
        assert job.providers > 1, job.tool_id


async def test_reference_moved_to_docs_reference(clients):
    r = await clients.get("/docs/reference")
    assert r.status_code == 200
    assert "<h1>API reference</h1>" in r.text
    assert 'href="/docs"' in r.text


async def test_nav_and_footer_point_at_the_docs_home(clients):
    r = await clients.get("/pricing")
    assert 'href="/docs" aria-current' not in r.text
    assert '<a href="/docs">Docs</a>' in r.text
    assert '<a href="/docs/reference">API</a>' in r.text


def test_inline_markup_escapes_before_it_marks_up():
    assert docs_home.inline_html("[`/llms.txt`](https://x.to/llms.txt) **b** `a**b` <i>") == (
        '<a href="https://x.to/llms.txt"><code>/llms.txt</code></a> <b>b</b> '
        "<code>a**b</code> &lt;i&gt;")


def test_self_hosted_docs_name_no_hosted_only_page():
    ctx = docs_home.Context(base="https://registry.example", hosted=False, routed=False)
    md = docs_home.render_markdown(ctx)
    page = docs_home.render_html(ctx)
    for hosted_only in ("/gtm-engineering", "/workflows", "/use-cases", "/agents/"):
        assert hosted_only not in md and hosted_only not in page, hosted_only
    assert "treg.<job>" not in md
