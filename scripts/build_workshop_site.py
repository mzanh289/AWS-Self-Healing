"""Build a dependency-free, standalone bilingual workshop website from lessons.vi-en.md.

The generated site is a local preview only; it is not an FCAJ template or publication.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "workshop" / "lessons.vi-en.md"
OUTPUT = ROOT / "workshop" / "site" / "index.html"

LABS = [
    ("Trace the proposal boundary", "Vẽ điểm dừng giữa PR proposal và production recovery.", "Diagram where the PR proposal ends and production recovery begins."),
    ("Map the trust boundaries", "Đánh dấu AWS, GitHub, Bedrock và human reviewer trên sơ đồ.", "Mark AWS, GitHub, Bedrock and the human reviewer on the diagram."),
    ("Run the approval tabletop", "Phân loại account, cost, state và data approval; không điền giá trị giả.", "Classify account, cost, state and data approvals; do not invent values."),
    ("Compare the Terraform roots", "Đọc hai root và ghi rõ backend/state nào chưa được xác minh.", "Inspect both roots and note which backend/state facts remain unverified."),
    ("Map actions to IAM", "Ghép mỗi runtime API call với resource scope trong IAM; nêu ngoại lệ.", "Map each runtime API call to its IAM resource scope; note exceptions."),
    ("Inspect package provenance", "Đối chiếu archive source paths với handler/runtime; không ghi đè ZIP.", "Compare archive source paths with handler/runtime; do not overwrite ZIPs."),
    ("Predict the failure signal", "Theo dõi typo có chủ đích → error → metric → alarm; chưa invoke AWS.", "Trace the intentional typo → error → metric → alarm; do not invoke AWS."),
    ("Separate the failure queues", "Vẽ hai đường delivery failure và xác định vì sao không được blind replay.", "Draw both failure paths and explain why blind replay is unsafe."),
    ("Explain lease states", "Mô tả lease collision, expiry và `pr_create_pending` bằng test fake.", "Explain lease collision, expiry and `pr_create_pending` using fake tests."),
    ("Test redaction limits", "Chạy offline redaction tests và liệt kê một residual risk heuristic.", "Run offline redaction tests and identify one heuristic residual risk."),
    ("Review model boundaries", "Đối chiếu prompt, response schema và exact model ARN; không gọi Bedrock.", "Compare prompt, response schema and exact model ARN; do not call Bedrock."),
    ("Challenge a patch", "Dùng fixture/tests để xác định patch bị từ chối; không sửa allowlist.", "Use fixtures/tests to identify a rejected patch; do not widen the allowlist."),
    ("Reconcile a PR outcome", "Phân biệt open/closed/merged/ambiguous qua fake lifecycle tests.", "Distinguish open/closed/merged/ambiguous outcomes in fake lifecycle tests."),
    ("Label evidence correctly", "Chọn `TESTED OFFLINE`, `EXPECTED — NOT LIVE` hoặc `NOT VERIFIED` cho ví dụ.", "Label examples as `TESTED OFFLINE`, `EXPECTED — NOT LIVE` or `NOT VERIFIED`."),
    ("Complete the knowledge check", "Trả lời câu hỏi cleanup/self-assessment; không chạy destroy hay chia sẻ dữ liệu.", "Answer cleanup/self-assessment questions; do not destroy resources or share data."),
]

CSS = r"""
:root{color-scheme:light;--ink:#14221f;--muted:#52625d;--paper:#f5f3ec;--surface:#fffefa;--line:#d8ddd4;--forest:#174d40;--lime:#c5e66b;--rust:#a6492d;--blue:#214f69;--shadow:0 18px 50px #17221b12;--serif:Georgia,'Times New Roman',serif;--sans:'Trebuchet MS',Arial,sans-serif}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 var(--sans)}a{color:var(--forest);text-underline-offset:3px}a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid var(--rust);outline-offset:3px}.top{background:var(--forest);color:#f5f3ec;padding:18px clamp(18px,5vw,76px);display:flex;justify-content:space-between;align-items:center;gap:20px}.brand{font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:.78rem}.top a{color:var(--lime)}.hero{padding:clamp(42px,8vw,100px) clamp(18px,8vw,120px) 54px;background:linear-gradient(118deg,#174d40 0 56%,#1f6551 56%);color:#f8f6ee;position:relative;overflow:hidden}.hero:after{content:'PR ≠ RECOVERY';position:absolute;right:3vw;bottom:-.1em;color:#ffffff0b;font:700 clamp(44px,10vw,150px)/1 var(--serif);white-space:nowrap}.eyebrow{color:var(--lime);letter-spacing:.16em;text-transform:uppercase;font-size:.75rem}.hero h1{font:normal clamp(2.5rem,6vw,5.2rem)/1.02 var(--serif);max-width:900px;margin:14px 0 22px;letter-spacing:-.035em}.hero p{max-width:680px;color:#e4eae2;margin:0}.warning{margin:24px 0 0;padding:12px 16px;border-left:4px solid var(--lime);background:#ffffff10;max-width:900px}.layout{display:grid;grid-template-columns:290px minmax(0,1fr);gap:38px;max-width:1440px;margin:auto;padding:44px clamp(16px,4vw,60px)}aside{align-self:start;position:sticky;top:16px;max-height:calc(100vh - 32px);overflow:auto;background:var(--surface);border:1px solid var(--line);padding:20px;border-radius:4px}.aside-title{font:1.1rem var(--serif);margin:0 0 12px}.search{width:100%;padding:10px;border:1px solid var(--line);background:#fff;border-radius:2px;margin-bottom:14px;font:inherit}.nav{list-style:none;padding:0;margin:0}.nav li{border-top:1px solid var(--line)}.nav a{display:flex;gap:10px;padding:8px 2px;text-decoration:none;color:var(--ink);font-size:.9rem}.nav a:hover,.nav a[aria-current=true]{color:var(--rust);font-weight:700}.num{font-variant-numeric:tabular-nums;color:var(--muted)}main{min-width:0}.meta{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px}.badge{font-size:.72rem;text-transform:uppercase;letter-spacing:.08em;border:1px solid var(--line);padding:4px 9px;background:#fffefa}.badge.source{border-color:#86a492;color:var(--forest)}.lesson{background:var(--surface);border:1px solid var(--line);padding:clamp(22px,4vw,48px);margin:0 0 28px;box-shadow:var(--shadow);scroll-margin-top:20px}.lesson h2{font:normal clamp(1.8rem,3vw,2.75rem)/1.12 var(--serif);letter-spacing:-.02em;margin:0 0 20px}.lesson h3{font:1.14rem var(--serif);margin:26px 0 6px;color:var(--forest)}.lesson p{margin:.65em 0}.lesson ol,.lesson ul{padding-left:1.45rem}.lesson li{padding:.16em 0}.lesson code{font: .9em ui-monospace,Consolas,monospace;background:#edf0e8;padding:.1em .3em;border-radius:2px;overflow-wrap:anywhere}.lab{border:1px solid #b7c9b9;border-left:5px solid var(--forest);background:#eff3e9;padding:18px 20px;margin:28px 0}.lab h3{margin:0 0 8px}.lab p{margin:5px 0}.foot{max-width:1440px;margin:auto;padding:0 clamp(16px,4vw,60px) 48px;color:var(--muted);font-size:.9rem}.controls{display:flex;justify-content:space-between;gap:12px;margin:18px 0}.controls button{background:var(--forest);color:#fff;border:0;padding:10px 14px;font:inherit;cursor:pointer}.controls button:disabled{opacity:.45;cursor:not-allowed}.hidden{display:none!important}@media(max-width:850px){.layout{grid-template-columns:1fr;gap:18px;padding-top:20px}aside{position:relative;top:auto;max-height:none}.nav{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 12px}.hero:after{opacity:.5}.top{align-items:flex-start;flex-direction:column}}@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;animation:none!important;transition:none!important}}
"""


def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    def link(match: re.Match[str]) -> str:
        label, href = match.group(1), match.group(2)
        if href.startswith(("https://", "http://", "mailto:", "#")):
            target = href
        elif href.startswith("../"):
            target = "../../" + href[3:]
        else:
            target = "../" + href
        return f'<a href="{html.escape(target, quote=True)}">{label}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    return text


def render_markdown(source: str) -> str:
    out: list[str] = []
    list_kind: str | None = None
    paragraph: list[str] = []

    def close_list() -> None:
        nonlocal list_kind
        if list_kind:
            out.append(f"</{list_kind}>")
            list_kind = None

    def flush() -> None:
        if paragraph:
            out.append("<p>" + " ".join(inline(x.strip()) for x in paragraph) + "</p>")
            paragraph.clear()

    for line in source.splitlines():
        s = line.strip()
        if not s:
            flush(); close_list(); continue
        if s.startswith("**") and s.endswith("**") and len(s) < 180:
            flush(); close_list(); out.append(f"<p><strong>{inline(s[2:-2])}</strong></p>"); continue
        heading = re.match(r"^(#{3,4})\s+(.+)$", s)
        if heading:
            flush(); close_list(); level = min(len(heading.group(1)), 4)
            out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>"); continue
        ol = re.match(r"^\d+\.\s+(.+)$", s)
        ul = re.match(r"^[-*]\s+(.+)$", s)
        if ol or ul:
            flush(); kind = "ol" if ol else "ul"
            if list_kind != kind:
                close_list(); out.append(f"<{kind}>"); list_kind = kind
            out.append(f"<li>{inline((ol or ul).group(1))}</li>"); continue
        flush(); close_list(); paragraph.append(s)
    flush(); close_list()
    return "\n".join(out)


def build() -> None:
    raw = SOURCE.read_text(encoding="utf-8")
    sections = re.split(r"(?=^## \d+\. )", raw, flags=re.M)
    lessons: list[tuple[str, str, str]] = []
    for section in sections:
        match = re.match(r"^## (\d+)\. (.+)$", section, re.M)
        if not match:
            continue
        number, title = match.group(1), match.group(2).strip()
        body = section[match.end():].strip()
        lessons.append((number, title, body))
    if len(lessons) != 15:
        raise SystemExit(f"Expected 15 lessons, found {len(lessons)}")

    nav = "\n".join(f'<li><a href="#lesson-{n}"><span class="num">{int(n):02d}</span><span>{html.escape(title)}</span></a></li>' for n, title, _ in lessons)
    rendered = []
    for idx, (number, title, body) in enumerate(lessons):
        vi, en = LABS[idx][1], LABS[idx][2]
        rendered.append(f'''<article class="lesson" id="lesson-{number}" data-title="{html.escape(title.lower(), quote=True)}">
<div class="meta"><span class="badge">Lesson {int(number):02d} / 15</span><span class="badge source">Offline-first lab</span><span class="badge">No live AWS actions</span></div>
<h2>{html.escape(title)}</h2>{render_markdown(body)}
<section class="lab" aria-label="Guided lab"><h3>Guided lab / Thực hành có hướng dẫn: {html.escape(LABS[idx][0])}</h3><p><strong>VI:</strong> {inline(vi)}</p><p><strong>EN:</strong> {inline(en)}</p><p><strong>Expected / Kết quả:</strong> Ghi lại kết luận dựa trên source/test hiện có; không gắn nhãn live evidence. / Record a source- or test-backed conclusion; do not label it live evidence.</p></section>
</article>''')
    script = r"""const lessons=[...document.querySelectorAll('.lesson')],links=[...document.querySelectorAll('.nav a')];let active=0;function setActive(i,scroll){active=Math.max(0,Math.min(lessons.length-1,i));if(scroll)lessons[active].scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});document.getElementById('prev').disabled=active===0;document.getElementById('next').disabled=active===lessons.length-1;links.forEach((a,n)=>n===active?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'));}links.forEach((a,i)=>a.addEventListener('click',()=>setActive(i,false)));document.getElementById('prev').onclick=()=>setActive(active-1,true);document.getElementById('next').onclick=()=>setActive(active+1,true);document.getElementById('search').addEventListener('input',e=>{const q=e.target.value.toLowerCase();lessons.forEach((x,i)=>{const show=!q||x.dataset.title.includes(q)||x.textContent.toLowerCase().includes(q);x.classList.toggle('hidden',!show);links[i].parentElement.classList.toggle('hidden',!show);});});setActive(0,false);"""
    html_page = f'''<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Bilingual source-backed workshop on a PR-based AWS self-healing proposal workflow."><title>AWS Self-Healing — Workshop</title><style>{CSS}</style></head>
<body><header class="top"><div class="brand">FIELD NOTES · SERVERLESS RELIABILITY</div><a href="../README.vi-en.md">Markdown source ↗</a></header>
<section class="hero"><div class="eyebrow">Việt / English · 15 lessons · offline-first</div><h1>When Lambda fails,<br>make the next move reviewable.</h1><p>A source-backed workshop tracing a sample Lambda failure to a human-reviewed GitHub pull request. The system proposes a change; people decide whether to deploy and verify recovery.</p><p class="warning"><strong>Scope boundary:</strong> PR proposal ≠ recovery. No AWS deployment, live account evidence, automatic merge, apply or publication is represented here. FCAJ requirements/template remain unverified.</p></section>
<div class="layout"><aside aria-label="Workshop navigation"><h2 class="aside-title">Learning path</h2><label class="sr-only" for="search" style="position:absolute;left:-10000px">Search lessons</label><input class="search" id="search" type="search" placeholder="Search lessons / Tìm bài học" aria-label="Search lessons"> <ol class="nav">{nav}</ol></aside><main><div class="meta"><span class="badge">Source: workshop/lessons.vi-en.md</span><span class="badge">Local preview · not FCAJ template</span><span class="badge">Expected ≠ observed</span></div>{''.join(rendered)}<div class="controls"><button id="prev" type="button">← Previous</button><button id="next" type="button">Next →</button></div></main></div>
<footer class="foot"><p>Built from the repository’s bilingual lesson draft. Verify statements against the checked source revision. Human bilingual parity review, official FCAJ mapping, live AWS evidence and publication approval remain outstanding.</p><p><a href="../architecture.vi-en.md">Architecture source</a> · <a href="../evidence-checklist.md">Evidence checklist</a> · <a href="../testing.md">Testing guide</a> · <a href="../cleanup.md">Cleanup guide</a></p></footer>
 <script>{script}</script></body></html>'''
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(html_page, encoding="utf-8", newline="\n")
    print(f"Built {OUTPUT.relative_to(ROOT)} from {len(lessons)} bilingual lessons")


if __name__ == "__main__":
    build()
