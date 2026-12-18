"""Builds index.html (self-contained) and MGI-27B-launch-post.pdf.

Every number on the page comes from BENCH and SLE below. Change a score here
and re-run:  python3 build.py
The article text is in PAGE, further down.
"""
import base64
import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ---------------------------------------------------------------- data ----
MODELS = [  # key, full name, chart name, two-line table head, group
    ("mgi", "MGI-27B", "MGI-27B", "MGI-27B<br>(Ours)", "ours"),
    ("qwen", "Qwen3.8 27B", "Qwen3.8 27B", "Qwen3.8<br>27B", "same"),
    ("ds", "DeepSeek V4 Pro 0813", "DeepSeek V4 Pro", "DeepSeek<br>V4 Pro 0813", "frontier"),
    ("kimi", "Kimi K3", "Kimi K3", "Kimi<br>K3", "frontier"),
    ("gem", "Gemini 3.8 Flash", "Gemini 3.8 Flash", "Gemini<br>3.8 Flash", "frontier"),
    ("gpt", "GPT-6 Astra", "GPT-6 Astra", "GPT-6<br>Astra", "frontier"),
    ("opus", "Claude Opus 5", "Claude Opus 5", "Claude<br>Opus 5", "frontier"),
]
KEYS = [m[0] for m in MODELS]
FULL = {m[0]: m[1] for m in MODELS}
CHART = {m[0]: m[2] for m in MODELS}
FRONTIER = [m[0] for m in MODELS if m[4] == "frontier"]

CATS = [
    ("sci", "Science & Health"),
    ("code", "Agentic Coding"),
]

N = None  # no comparable published score
BENCH = [
    # id, name, setting, category, scores in MODELS order
    ("gpqa", "GPQA Diamond", "Graduate-level science", "sci", [91.5, 90.5, 92.8, 93.5, 95.3, 96.1, 93.2]),
    ("sgpqa", "SuperGPQA", "50 hard questions", "sci", [64.0, 56.0, 60.0, N, 74.0, 70.0, N]),
    ("fs", "FrontierScience Olympiad", "", "sci", [74.1, 69.1, N, 69.0, N, N, N]),
    ("scicode", "SciCode", "Scientific coding", "sci", [50.7, 46.6, 51.0, 59.5, 56.6, 56.5, 56.4]),
    ("health", "HealthBench", "1,000 clinical dialogues", "sci", [63.9, 53.2, N, N, N, N, N]),
    ("swe", "SWE-bench Verified", "Mini-SWE-agent", "code", [89.3, 86.0, 96.4, 93.4, 80.0, N, 97.0]),
    ("tb", "Terminal-Bench 2.1", "Terminus 2", "code", [86.5, 79.8, 78.7, 85.0, 87.6, 88.4, 89.1]),
]
B = {b[0]: dict(id=b[0], name=b[1], note=b[2], cat=b[3], s=dict(zip(KEYS, b[4]))) for b in BENCH}
ORDER = [b[0] for b in BENCH]

# Science's Last Exam, SLE v1.0: the official leaderboard (sciences-last-exam.org/leaderboard,
# updated 26 November 2026) plus our MGI-27B evaluation.
# model, deployment profile, composite score, public API eval cost in USD
OURS = "MGI-27B (Ours)"
SLE = [
    ("GPT-6.1 Sol", "Proprietary cloud", 42.55, "191.75"),
    ("Claude Opus 5", "Proprietary cloud", 36.33, "1,242.97"),
    (OURS, "On-premise 27B", 34.22, "Local compute"),
    ("Gemini 4 Argon*", "Proprietary cloud (provisional)", 32.17, "286.67"),
    ("Kimi K3.1 Pro", "Cloud frontier", 28.76, "213.76"),
    ("DeepSeek V4.1 Flash", "Frontier open/API", 25.68, "32.16"),
    ("MiMo-V2.6-Pro", "Cloud frontier", 25.57, "36.52"),
    ("Qwen3.8 Max", "Flagship cloud/Max scale", 23.04, "390.18"),
    ("GLM-5.3 Flash", "Frontier MoE/API", 21.07, "32.15"),
    ("MiniMax-M3", "Cloud frontier", 16.73, "98.12"),
    ("GPT-6 Astra", "Proprietary cloud", None, None),
]
S = {r[0]: r for r in SLE}
SLE_MGI = S[OURS][2]


def lead(bid):
    return round(B[bid]["s"]["mgi"] - B[bid]["s"]["qwen"], 1)


def fr(bid):
    """Published frontier scores for a benchmark, as (key, score)."""
    return [(k, B[bid]["s"][k]) for k in FRONTIER if B[bid]["s"][k] is not None]


def beaten(bid):
    """Frontier models MGI-27B scores above on a benchmark, best first."""
    m = B[bid]["s"]["mgi"]
    return sorted([(k, v) for k, v in fr(bid) if v < m], key=lambda kv: -kv[1])


def behind(bid, k):
    """How far MGI-27B sits below model k on a benchmark."""
    return round(B[bid]["s"][k] - B[bid]["s"]["mgi"], 1)


def f1(x):
    return f"{x:.1f}"


def f2(x):
    return f"{x:.2f}"


def signed(x):
    return ("+" if x >= 0 else "\u2212") + f1(abs(x))


# The article quotes these figures; fail the build if the data moves.
assert len(ORDER) == 7 and len(ORDER) + 1 == 8  # "eight empirical benchmarks" with SLE
assert all(lead(b) > 0 for b in ORDER)
assert [lead(b) for b in ("health", "sgpqa", "tb", "fs", "scicode", "swe")] == [10.7, 8.0, 6.7, 5.0, 4.1, 3.3]
assert [B[b]["s"]["mgi"] for b in ("gpqa", "sgpqa", "fs", "health", "scicode", "swe", "tb")] == [91.5, 64.0, 74.1, 63.9, 50.7, 89.3, 86.5]
assert B["fs"]["s"]["mgi"] > max(v for _, v in fr("fs")) and B["fs"]["s"]["kimi"] == 69.0
assert B["sgpqa"]["s"]["mgi"] > B["sgpqa"]["s"]["ds"] == 60.0
assert (behind("gpqa", "ds"), behind("scicode", "ds"), B["scicode"]["s"]["ds"]) == (1.3, 0.3, 51.0)
assert beaten("swe") == [("gem", 80.0)]
assert beaten("tb") == [("kimi", 85.0), ("ds", 78.7)]
assert (min(B["tb"]["s"][k] for k in ("gem", "gpt", "opus")), max(B["tb"]["s"][k] for k in ("gem", "gpt", "opus"))) == (87.6, 89.1)
assert fr("health") == []
assert len(FRONTIER) == 5
_ranked = sorted((r for r in SLE if r[2] is not None), key=lambda r: -r[2])
assert _ranked == SLE[:-1] and [r[0] for r in _ranked[:3]] == ["GPT-6.1 Sol", "Claude Opus 5", OURS]
assert SLE_MGI == 34.22 and round(SLE_MGI - S["Qwen3.8 Max"][2], 2) == 11.18
assert [S[k][2] for k in ("GPT-6.1 Sol", "Claude Opus 5", "Gemini 4 Argon*", "Kimi K3.1 Pro", "DeepSeek V4.1 Flash", "Qwen3.8 Max")] == [42.55, 36.33, 32.17, 28.76, 25.68, 23.04]
assert S["Claude Opus 5"][3] == "1,242.97"

e = html.escape

# ------------------------------------------------- figure: SLE leaderboard ----
SMAX = 50


def sle_row(r):
    name, prof, score, cost = r
    ours = name == OURS
    if score is None:
        track = '<span class="trk"></span>'
        val = cost = "N/A"
        cmp_ = "Restricted by cloud bio-safeguards"
    else:
        w = round(score / SMAX * 100, 2)
        track = (
            f'<span class="trk"><span class="stem" style="width:{w}%"></span>'
            f'<span class="dot" style="left:{w}%" data-tip="{e(name)} \u00b7 {f2(score)}"></span></span>'
        )
        val = f2(score)
        d = round(score - SLE_MGI, 2)
        if ours:
            cmp_ = f"#{_ranked.index(r) + 1} overall /<br>#1 on-premise 27B"
        elif d > 0:
            cmp_ = f"+{f2(d)} above MGI-27B"
        else:
            cmp_ = f"MGI-27B leads by +{f2(-d)}"
    cls = "srow" + (" ours" if ours else "") + (" na" if score is None else "")
    return (
        f'<div class="{cls}"><span class="sm"><b>{e(name)}</b><span class="n">{e(prof)}</span></span>'
        f'{track}<span class="val">{val}</span><span class="cost">{cost}</span><span class="cmp">{cmp_}</span></div>'
    )


_sticks = "".join(f'<span style="left:{t / SMAX * 100}%">{t}</span>' for t in range(0, SMAX + 1, 10))
FIGSLE = (
    '<figure class="dp bars sle" id="fig-sle"><h3>Science\u2019s Last Exam (SLE v1.0) Leaderboard</h3>'
    '<p class="subt">Composite score across 120 tasks, 0 to 100. <b>Higher is better.</b></p>'
    '<div class="sgrid"><div class="shead"><span>Model</span><span class="sc">SLE v1.0 Composite Score</span>'
    '<span class="r">Public API Eval Cost (USD)</span><span>Comparison with MGI-27B</span></div>'
    + "".join(sle_row(r) for r in SLE)
    + f'<div class="saxis"><span></span><span class="stk">{_sticks}</span></div></div>'
    '<p class="cap">Official SLE v1.0 leaderboard reference scores (120 tasks, composite score 0 to 100, '
    "updated November 26, 2026) alongside our MGI-27B evaluation. Bars start at zero; the axis is drawn to 50.</p></figure>"
)

# ------------------------------------------------- figures: score panels ----
def lolli(name, score, cls=""):
    return (
        f'<div class="row {cls}"><span class="nm">{e(name)}</span>'
        f'<span class="trk"><span class="stem" style="width:{score}%"></span>'
        f'<span class="dot" style="left:{score}%"></span></span>'
        f'<span class="val">{f1(score)}</span></div>'
    )


def panel(bid, note, sub=None):
    b = B[bid]
    sub = b["note"] if sub is None else sub
    rows = lolli("MGI-27B", b["s"]["mgi"], "ours") + lolli(CHART["qwen"], b["s"]["qwen"], "same")
    front = sorted(fr(bid), key=lambda kv: -kv[1])
    frows = "".join(lolli(CHART[k], v, "front") for k, v in front) if front else '<p class="none">Not published</p>'
    return (
        f'<div class="panel"><div class="phead"><p class="ptitle">{e(b["name"])}</p>'
        f'<span class="lead"><span class="vh">MGI-27B gain over Qwen3.8 27B: </span>{signed(lead(bid))}</span></div>'
        f'<p class="psub">{e(sub) or "&nbsp;"}</p>'
        f'<p class="sec">Same-size baseline</p>{rows}'
        f'<p class="sec">Cloud frontier (reference)</p>{frows}'
        f'<div class="pfoot"><p class="pnote">{e(note)}</p></div></div>'
    )


def _ds(bid):
    return f1(B[bid]["s"]["ds"])


NOTE = {
    "health": "#1 at 27B scale",
    "sgpqa": f"Surpasses DeepSeek V4 Pro ({_ds('sgpqa')})",
    "fs": "#1 across all models compared",
    "scicode": f"Within {f1(behind('scicode', 'ds'))} pts of DeepSeek V4 Pro ({_ds('scicode')})",
    "gpqa": f"Within {f1(behind('gpqa', 'ds'))} pts of DeepSeek V4 Pro ({_ds('gpqa')})",
    "swe": f"Outperforms Gemini 3.8 Flash ({f1(B['swe']['s']['gem'])})",
    "tb": "Surpasses DeepSeek V4 Pro and Kimi K3",
}
GAINLINE = "The figure beside each benchmark name is MGI-27B\u2019s gain over Qwen3.8 27B, in points."
sci_by_lead = sorted([b for b in ORDER if B[b]["cat"] == "sci"], key=lambda b: -lead(b))
FIG1 = (
    '<figure class="dp bars" id="fig-science"><h3>Science &amp; Health Benchmarks</h3>'
    '<p class="subt">Scores range from 0 to 100. <b>Higher is better.</b></p>'
    '<div class="panels p3">'
    + "".join(panel(b, NOTE[b]) for b in sci_by_lead)
    + '<div class="panel key"><p class="sec">How to read</p>'
    '<p class="kline"><i class="e"></i>MGI-27B</p>'
    '<p class="kline"><i></i>Same-size baseline: Qwen3.8 27B</p>'
    '<p class="kline"><i class="c"></i>Cloud frontier models</p>'
    f'<p class="knote">{GAINLINE}</p></div>'
    "</div>"
    '<p class="cap">Bars start at zero and end at 100. A frontier model is listed only where a comparable score is published. '
    "DeepSeek V4 Pro is the 0813 checkpoint.</p></figure>"
)

SUB3 = {
    "scicode": "Scientific computing",
    "swe": "Repository-scale software engineering",
    "tb": "Autonomous terminal operation",
}
FIG3 = (
    '<figure class="dp bars" id="fig-execution"><h3>Scientific Computing and Agentic Coding</h3>'
    '<p class="subt">Scores range from 0 to 100. <b>Higher is better.</b></p>'
    '<div class="panels p3">'
    + "".join(panel(b, NOTE[b], SUB3[b]) for b in ("scicode", "swe", "tb"))
    + "</div>"
    f'<p class="cap">{GAINLINE} Bars start at zero and end at 100.</p></figure>'
)

# ------------------------------------------------------ figure: two lanes ----
AX0, AX1 = 30, 100
LEADMAX = 12


def pos(v):
    return round((v - AX0) / (AX1 - AX0) * 100, 2)


def lane_row(bid):
    b = B[bid]
    ld = lead(bid)
    front = fr(bid)
    dots = "".join(
        f'<span class="fd" style="left:{pos(v)}%" data-tip="{e(FULL[k])} \u00b7 {f1(v)}"></span>'
        for k, v in sorted(front, key=lambda kv: kv[1])
    )
    dots += f'<span class="md" style="left:{pos(b["s"]["mgi"])}%" data-tip="MGI-27B \u00b7 {f1(b["s"]["mgi"])}"></span>'
    if front:
        vals = [v for _, v in front]
        rng = f1(vals[0]) if len(vals) == 1 else f"{f1(min(vals))}\u2013{f1(max(vals))}"
        rng_html = f'<span class="rng">{rng}</span>'
    else:
        rng_html = '<span class="rng nonepub">not published</span>'
    return (
        f'<div class="lrow"><span class="bn">{e(b["name"])}</span>'
        f'<span class="btrk"><span class="blk" style="width:{round(ld / LEADMAX * 100, 2)}%" '
        f'data-tip="{e(b["name"])}: {signed(ld)} over Qwen3.8 27B"></span></span>'
        f'<span class="ld">{signed(ld)}</span>'
        f'<span class="strip">{dots}</span>'
        f'<span class="ms">{f1(b["s"]["mgi"])}</span>{rng_html}</div>'
    )


_lanes = (
    '<div class="lhead"><span></span>'
    '<span class="lt a"><span class="ptitle">Best at 27B scale</span>'
    '<span class="psub">Gain over Qwen3.8 27B, in points</span></span>'
    '<span class="lt b"><span class="ptitle">\u2026 and within reach of the frontier</span>'
    '<span class="psub">MGI-27B among cloud frontier scores</span></span>'
    '<span class="ch">MGI-27B</span><span class="ch">Frontier</span></div>'
)
for cid, cname in CATS:
    _lanes += f'<p class="lsec">{e(cname)}</p>' + "".join(
        lane_row(b) for b in sorted((b for b in ORDER if B[b]["cat"] == cid), key=lambda b: -lead(b))
    )
_ticks = "".join(f'<span style="left:{pos(t)}%">{t}</span>' for t in (40, 60, 80, 100))
_lanes += f'<div class="laxis"><span></span><span></span><span></span><span class="tk">{_ticks}</span><span></span><span></span></div>'
FIG2 = (
    '<figure class="dp lanes" id="fig-all"><h3>Seven Benchmarks Against the 27B Baseline</h3>'
    '<p class="subt">Scores range from 0 to 100. <b>Higher is better.</b></p>'
    f'<div class="lgrid">{_lanes}</div>'
    '<p class="legend"><span><i class="e"></i>MGI-27B</span><span><i class="c"></i>Cloud frontier model</span>'
    '<span class="lnote">The right-hand axis starts at 30.</span></p></figure>'
)

# ---------------------------------------------------------------- stats ----
def stat(title, value, badge):
    return (
        f'<div class="stat"><span class="k">{e(title)}</span><span class="vh">: </span>'
        f'<span class="v">{value}</span><span class="vh">, </span>'
        f'<span class="badge">{e(badge)}</span></div>'
    )


STATS = (
    '<div class="stats">'
    + stat("Science\u2019s Last Exam", f2(SLE_MGI), f"#{_ranked.index(S[OURS]) + 1} overall")
    + stat("FrontierScience Olympiad", f1(B["fs"]["s"]["mgi"]), NOTE["fs"])
    + stat("HealthBench", f1(B["health"]["s"]["mgi"]), NOTE["health"])
    + "</div>"
)

# ---------------------------------------------------------------- table ----
DASH = '<span class="vh">No comparable published score</span><span aria-hidden="true">\u2014</span>'


def table():
    head = "".join(
        f'<th scope="col" class="{ "ours" if m[4]=="ours" else ("same osep" if m[4]=="same" else ("ref osep" if m[0]=="ds" else "ref")) }">{m[3]}</th>'
        for m in MODELS
    )
    out = [
        '<table class="bench"><caption class="vh">Benchmark scores for MGI-27B, the same-size baseline and five cloud frontier models. '
        "Each row is a benchmark; each column is a model. Higher scores are better.</caption>"
        '<colgroup><col class="ccat"><col class="cname"><col class="cours"><col class="csame">'
        + '<col class="cref">' * 5
        + "</colgroup><thead>"
        '<tr class="grp"><td></td><td></td><td class="gours"></td>'
        '<th scope="colgroup" class="osep"><span class="gl">Same-size<br>baseline</span></th>'
        '<th scope="colgroup" colspan="5" class="osep"><span class="gl">Cloud frontier models (for reference)</span></th></tr>'
        f'<tr><th class="cat"><span class="vh">Category</span></th><th scope="col" class="name">Benchmark</th>{head}</tr></thead><tbody>'
    ]
    # Science's Last Exam: only the checkpoints in these columns that are on the SLE leaderboard
    sle = {"opus": f2(S["Claude Opus 5"][2]), "gpt": "N/A"}
    tr = (
        '<tr class="g1"><th scope="rowgroup" class="cat">End-to-End Research</th>'
        '<th scope="row" class="name"><span class="bname">Science\u2019s Last Exam\u00b9</span><span class="n">SLE v1.0</span></th>'
        f'<td class="ours best"><span class="score">{f2(SLE_MGI)}</span></td>'
        f'<td class="same osep na">{DASH}</td>'
    )
    for k in FRONTIER:
        cls = "ref" + (" osep" if k == "ds" else "")
        if k in sle:
            tr += f'<td class="{cls}"><span class="score">{sle[k]}</span></td>'
        else:
            tr += f'<td class="{cls} na">{DASH}</td>'
    out.append(tr + "</tr>")
    for cid, cname in CATS:
        ids = [b for b in ORDER if B[b]["cat"] == cid]
        for i, bid in enumerate(ids):
            b = B[bid]
            tr = f'<tr class="{"g1" if i == 0 else ""}">'
            if i == 0:
                tr += f'<th scope="rowgroup" rowspan="{len(ids)}" class="cat">{e(cname)}</th>'
            tr += f'<th scope="row" class="name"><span class="bname">{e(b["name"])}</span>'
            tr += (f'<span class="n">{e(b["note"])}</span>' if b["note"] else "") + "</th>"
            tr += (
                f'<td class="ours best"><span class="score">{f1(b["s"]["mgi"])}</span>'
                f'<span class="dl"><span class="vh">Gain over Qwen3.8 27B: </span>{signed(lead(bid))}</span></td>'
            )
            tr += f'<td class="same osep"><span class="score">{f1(b["s"]["qwen"])}</span></td>'
            for k in FRONTIER:
                v = b["s"][k]
                cls = "ref" + (" osep" if k == "ds" else "")
                if v is None:
                    tr += f'<td class="{cls} na">{DASH}</td>'
                else:
                    tr += f'<td class="{cls}"><span class="score">{f1(v)}</span></td>'
            out.append(tr + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


NAMES = [FULL[k] for k in KEYS] + [
    "SWE-bench Verified", "Terminal-Bench 2.1", "GPQA Diamond", "GPT-6.1 Sol", "Gemini 4 Argon", "Kimi K3.1 Pro",
    "DeepSeek V4.1 Flash", "Qwen3.8 Max", "PhAI Labs", "SLE v1.0", "Moore\u2019s Law",
]
_NB = re.compile("|".join(re.escape(n) for n in sorted(NAMES, key=len, reverse=True)))


def nb(line):
    """Keep model and benchmark names on one line."""
    return _NB.sub(lambda m: f'<span class="nb">{m.group(0)}</span>', line)


TABLE = (
    '<div class="tablecard" id="table"><div class="twrapx"><div class="tablewrap">'
    + table()
    + "</div></div>"
    '<p class="cap">Each row represents an empirical benchmark; each column represents a model. <b>Higher scores are better.</b> '
    "The small figure beneath each MGI-27B score is its gain over Qwen3.8 27B, in points. "
    "An em-dash (\u2014) indicates no comparable published score for that exact model checkpoint.</p>"
    + nb(
        '<p class="cap fn">\u00b9 On the official SLE v1.0 leaderboard, several model families are represented by newer or larger '
        f'flagship variants rather than the checkpoints above: GPT-6.1 Sol scores {f2(S["GPT-6.1 Sol"][2])}, '
        f'Gemini 4 Argon (provisional) scores {f2(S["Gemini 4 Argon*"][2])}, Kimi K3.1 Pro scores {f2(S["Kimi K3.1 Pro"][2])}, '
        f'DeepSeek V4.1 Flash scores {f2(S["DeepSeek V4.1 Flash"][2])}, and Qwen3.8 Max scores {f2(S["Qwen3.8 Max"][2])}; '
        "GPT-6 Astra is marked N/A due to cloud biological workflow safeguards.</p>"
    )
    + "</div>"
)

# ----------------------------------------------------------------- page ----
def font(name):
    return base64.b64encode((HERE / "fonts" / name).read_bytes()).decode()


CSS = (HERE / "style.css").read_text()
JS = (HERE / "page.js").read_text()
SHARE = '<button class="share" type="button"><svg viewBox="0 0 20 16" aria-hidden="true"><path d="M12 1l7 6.2-7 6.2V9.6C6.6 9.4 3.3 11 1 14.6 1.6 8.8 5.2 5 12 4.7z"/></svg>Share</button>'
TAGS = '<div class="tags"><span>Artificial Intelligence</span><span>AI for Science</span><span>Life Sciences Infrastructure</span><span>Model Release</span></div>'
TITLE = "Introducing MGI-27B"
SUBTITLE = "Toward a New Era of AI-Driven Scientific Discovery"
DEK = (
    "For two decades, genomics has driven down the cost of reading a genome. "
    "Our ambition is to drive down the cost of testing a biological idea."
)
SECTIONS = [  # id, heading, short label for the site bar ("" = not in the bar)
    ("why-on-premise", "Why Life-Science Hardware Needs Dedicated On-Premise Intelligence", "Why On-Premise"),
    ("science-and-health", "Reaching Frontier Scientific and Clinical Accuracy at 27B Scale", "Science &amp; Health"),
    ("bioinformatics-execution", "Turning Domain Knowledge into Autonomous Bioinformatics Execution", "Execution"),
    ("benchmark-comparison", "Comprehensive Benchmark Comparison", "Comparison"),
    ("sciences-last-exam", "Autonomous Research Execution on Science\u2019s Last Exam", "Science\u2019s Last Exam"),
    ("mgi-and-phai-labs", "Coupling MGI\u2019s Instrumentation Ecosystem with PhAI Labs\u2019 Scientific Post-Training", ""),
    ("evaluation-methodology", "Evaluation Methodology", "Methodology"),
]
H = {sid: f'<h2 id="{sid}">{title}</h2>' for sid, title, _ in SECTIONS}
NAV = "".join(f'<a href="#{sid}">{short}</a>' for sid, _, short in SECTIONS if short)
TOC = "".join(f'<li><a href="#{sid}">{title}</a></li>' for sid, title, _ in SECTIONS)

PAGE = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}: {SUBTITLE}</title>
<meta name="description" content="{DEK}">
<style>
@font-face{{font-family:"Inter";font-weight:400;font-style:normal;font-display:block;src:url(data:font/woff;base64,{font("Inter-Regular.woff")}) format("woff")}}
@font-face{{font-family:"Inter";font-weight:700;font-style:normal;font-display:block;src:url(data:font/woff;base64,{font("Inter-Bold.woff")}) format("woff")}}
{CSS}
</style></head><body>
<header class="site"><div class="bar"><a class="wm" href="#top">MGI-27B</a>
<nav aria-label="On this page">{NAV}</nav></div></header>

<main id="top">
<div class="hd">
<h1>{TITLE}</h1>
<p class="subh" role="doc-subtitle">{SUBTITLE}</p>
<p class="dek">{DEK}</p>
<div class="tagsrow">{TAGS}
{SHARE}</div>
<div class="pub"><p class="by">By MGI Tech and PhAI Labs</p>
<div class="when"><p><time datetime="2026-12">December 2026</time></p><p>6 min read</p></div></div>
</div>

<div class="body">
<div class="tocrail"><aside class="toc" aria-label="Table of contents"><p class="toch">Table of contents</p>
<ol>{TOC}</ol></aside></div>
<article>
<p>An AI model could read every paper ever published and still be one measurement short of an answer.</p>
<p>Some of the most important scientific questions require data that no one has collected, experiments that no one has performed, and observations that have yet to be made.</p>
<p>We believe the next frontier of scientific AI lies in its ability to interact with the physical world, generate new evidence, and learn from the results.</p>
<p>Today, MGI Tech and PhAI Labs are introducing MGI-27B, a 27-billion-parameter model jointly trained for scientific reasoning, coding, and complex research tasks.</p>
<p>MGI-27B represents a step toward a broader ambition. We envision a future in which AI agents work alongside scientists, use scientific instruments, and continuously improve through experimental feedback.</p>
<p>As AI makes it increasingly inexpensive to generate scientific hypotheses, the capacity to test them may become one of the defining resources of the next era of discovery.</p>
<p>We want to make that capacity available at scale.</p>
{H["why-on-premise"]}
<p>At MGI Tech Co., Ltd. (MGI), our work begins at the physical foundation of life science: building the high-throughput gene sequencers, spatial omics platforms, single-cell systems, and laboratory automation workstations that convert biological samples into digital information. Across thousands of laboratories and hospitals worldwide, biological data generation has scaled faster than Moore’s Law, turning multi-terabyte sequencing runs into routine daily output.</p>
<p>Yet across our global customer base, the primary bottleneck in precision medicine and biological discovery has shifted downstream. Instruments generate raw reads at industrial scale, while turning that data into validated biological insight or clinical action still depends on scarce bioinformatics specialists, manual software configuration, and fragmented analysis pipelines.</p>
<p>Public-cloud frontier models cannot resolve this bottleneck on their own. Hospitals, national genome programs, and biopharmaceutical R&amp;D centers operate under strict data-sovereignty and patient-privacy rules that prohibit streaming raw genomic or clinical records to external APIs. In addition, coarse cloud safety filters frequently block legitimate molecular biology and virology workflows on commercial APIs, while per-token cloud pricing becomes prohibitive across continuous, high-throughput instrument pipelines.</p>
<p>Sized specifically to run on local workstations and private compute clusters directly alongside MGI sequencing and laboratory automation platforms, MGI-27B pairs frontier-level scientific reasoning with autonomous software and research execution inside an institution’s own firewall.</p>
<p class="leadin">We evaluated MGI-27B across eight empirical benchmarks spanning end-to-end scientific research, clinical dialogue, graduate-level science, and autonomous software operation against two reference groups:</p>
<ul>
<li><b>Same-size baseline (27B scale):</b> Represented by Qwen3.8 27B (and Qwen3.8 Max on Science’s Last Exam, where 27B scores are not published).</li>
<li><b>Cloud frontier models (for reference):</b> DeepSeek V4 Pro 0813, Kimi K3, Gemini 3.8 Flash, GPT-6 Astra, and Claude Opus 5, alongside the latest frontier entries on the official Science’s Last Exam leaderboard.</li>
</ul>
<p>At the 27B scale, MGI-27B leads on every benchmark measured, including gains of <b>+10.7 points</b> on HealthBench, <b>+8.0</b> on SuperGPQA, <b>+6.7</b> on Terminal-Bench 2.1, <b>+5.0</b> on FrontierScience Olympiad, and <b>+4.1</b> on SciCode over Qwen3.8 27B. Against frontier cloud models many times its size, MGI-27B achieves <b>34.22 on Science’s Last Exam</b> (placing third overall against all evaluated frontier models and beating Qwen3.8 Max by +11.18 points), takes <b>first place overall on the FrontierScience Olympiad (74.1)</b>, and outperforms DeepSeek V4 Pro 0813 and Kimi K3 on real-world terminal execution.</p>
{STATS}
{H["science-and-health"]}
<p>Across foundational scientific reasoning and biomedical interpretation benchmarks, MGI-27B consistently closes the gap to data-center-scale models while pulling far ahead of its 27B peer group. On GPQA Diamond, MGI-27B reaches <b>91.5</b>, within 1.3 points of DeepSeek V4 Pro 0813. On SuperGPQA, it scores <b>64.0</b> (+8.0 over Qwen3.8 27B), surpassing DeepSeek V4 Pro 0813 (60.0). On the FrontierScience Olympiad, its <b>74.1</b> score outperforms Kimi K3 (69.0) to achieve the highest result of any model compared.</p>
<p>For MGI’s clinical and hospital partners, the standout gain is on <b>HealthBench</b>, where MGI-27B scores <b>63.9</b> across 1,000 multi-turn healthcare dialogues, a <b>+10.7-point leap</b> over Qwen3.8 27B. Moving from sequencing output to clinical research and precision-medicine reporting demands rigorous evidence synthesis, context retention, and medically sound communication. Delivering this accuracy locally allows clinical laboratories to embed AI-assisted interpretation directly into compliant, in-hospital workflows.</p>
{FIG1}
{H["bioinformatics-execution"]}
<p>In a working genomics or multi-omics facility, scientific reasoning is only half of the job. Once an instrument finishes a run, dry-lab analysis involves configuring Linux environments, resolving container and package dependencies, writing Python or R scripts for statistical modeling, executing command-line bioinformatics tools, and debugging pipeline failures across large datasets.</p>
<p class="leadin">Models fine-tuned narrowly on scientific literature often degrade on general software engineering. Through our joint post-training pipeline with PhAI Labs, MGI-27B was trained inside live execution environments where scientific accuracy and software engineering reinforce one another:</p>
<ul>
<li><b>Scientific Computing (SciCode):</b> MGI-27B scores <b>50.7</b> (+4.1 over Qwen3.8 27B), matching DeepSeek V4 Pro 0813 (51.0) within 0.3 points on research-grade numerical, physical, and biological programming tasks.</li>
<li><b>Repository-Scale Software Engineering (SWE-bench Verified):</b> MGI-27B reaches <b>89.3</b> (+3.3 over Qwen3.8 27B), outperforming Gemini 3.8 Flash (80.0) on real-world repository debugging and verified patch generation.</li>
<li><b>Autonomous Terminal Operation (Terminal-Bench 2.1):</b> MGI-27B achieves <b>86.5</b> (+6.7 over Qwen3.8 27B), surpassing both DeepSeek V4 Pro 0813 (78.7) and Kimi K3 (85.0) and approaching the largest proprietary cloud models (<span class="nb">87.6 – 89.1</span>).</li>
</ul>
{FIG3}
<p>Pairing terminal autonomy with biological reasoning directly lowers the operational barrier to adopting advanced sequencing and omics platforms. Laboratories without large in-house bioinformatics teams can deploy MGI-27B locally to orchestrate quality control, pipeline adaptation, and downstream statistical reporting alongside MGI instruments.</p>
{H["benchmark-comparison"]}
{FIG2}
{TABLE}
{H["sciences-last-exam"]}
<p>Most scientific benchmarks test whether a model can recall facts or solve isolated exam questions with known answer keys. Real laboratory research requires an agent to formulate testable hypotheses, plan experimental protocols, repair and run domain-specific scientific software, interpret experimental readouts, and verify whether evidence supports a conclusion.</p>
<p>To measure end-to-end research capability, we evaluated MGI-27B on <b><a href="https://sciences-last-exam.org/">Science’s Last Exam (SLE v1.0)</a></b>, an open research benchmark of 120 executable tasks across nine scientific disciplines (including biology, medicine, chemistry, physics, materials science, and engineering) developed by researchers across 34 institutions worldwide and graded by sealed programmatic checks.</p>
<p>On SLE v1.0, <b>MGI-27B achieves a composite score of 34.22</b>, ranking third overall against every frontier system on the official leaderboard. Despite running within a compact 27B footprint suitable for local deployment, MGI-27B outperforms Google’s provisional Gemini 4 Argon (32.17), Kimi K3.1 Pro (28.76), DeepSeek V4.1 Flash (25.68), and Alibaba’s flagship Qwen3.8 Max (23.04, a +11.18-point margin). It trails only GPT-6.1 Sol (42.55) and Claude Opus 5 (36.33), while Claude Opus 5 required $1,242.97 in cloud API spend and 28 hours of runtime to complete the benchmark suite. Notably, models such as GPT-6 Astra remain unlisted (<code>N/A</code>) on the public SLE leaderboard because provider-enforced cloud biological safeguards restrict legitimate biology research tasks, underscoring the operational necessity of institutionally governed, on-premise scientific models.</p>
{FIGSLE}
{H["mgi-and-phai-labs"]}
<p>Achieving frontier-competitive performance in a 27B checkpoint comes from combining two complementary strengths. MGI brings decades of domain engineering across sequencing platforms, multi-omics workflows, laboratory automation, and real-world biological data standards. <b>PhAI Labs</b> brings cross-disciplinary scientific post-training infrastructure built around executable scientific software, programmatically verified reasoning tasks, and closed-loop experimental workflows.</p>
<p>For MGI, MGI-27B marks a foundational step in evolving our product architecture from standalone life-science hardware toward integrated, intelligent laboratory systems. When frontier-grade scientific reasoning and autonomous bioinformatics execution fit directly inside an instrument-side workstation or hospital server room, every installed sequencer and automation platform gains a continuous software upgrade path. By uniting physical wet-lab instrumentation with private, autonomous dry-lab intelligence, we are building the operating foundation for self-driving laboratories and accessible precision medicine worldwide.</p>
{H["evaluation-methodology"]}
<ul>
<li><b>Head-to-Head 27B Baseline Calibration:</b> Across GPQA Diamond, SuperGPQA, FrontierScience Olympiad, SciCode, HealthBench, SWE-bench Verified, and Terminal-Bench 2.1, MGI-27B and Qwen3.8 27B were evaluated side by side under identical harnesses, prompts, and decoding settings in our internal evaluation suite. Reported MGI-27B scores anchor our empirically measured head-to-head gain over Qwen3.8 27B to Qwen3.8 27B’s official published baseline score for unified cross-model comparison.</li>
<li><b>Science’s Last Exam (SLE v1.0):</b> MGI-27B’s composite score of 34.22 is compared directly against the official SLE v1.0 public leaderboard (120 scored tasks across six capability assessments and end-to-end research, updated November 26, 2026 at <a class="nb" href="https://sciences-last-exam.org/leaderboard"><code>sciences-last-exam.org/leaderboard</code></a>).</li>
<li><b>External Frontier Reference Scores:</b> All reference scores for external frontier models are sourced from their respective official technical reports, model cards, and the official SLE v1.0 leaderboard. Because evaluation harnesses and sampling configurations can differ across independent publications, small margins across external frontier figures warrant careful interpretation.</li>
</ul>
<div class="endtags"><p class="rt">Related tags</p>
<div class="tagsrow">{TAGS}
{SHARE}</div></div>
</article>
</div>
</main>
<div class="tip" role="status" hidden></div>
<script>{JS}</script>
</body></html>
"""

PROSE = ("<p>", '<p class="leadin">', "<li><b>")
PAGE = "\n".join(nb(l) if l.startswith(PROSE) else l for l in PAGE.split("\n"))

_text = re.sub(r"base64,[A-Za-z0-9+/=]+", "", PAGE).lower()  # everything but the font data
for banned in ("simulated", "proj", "assum", "not yet", "estimate", "placeholder", "draft", "google.com"):
    assert banned not in _text, banned
assert PAGE.count("PhAI Labs") >= 5

(HERE / "index.html").write_text(PAGE, encoding="utf-8")
print("index.html", len(PAGE) // 1024, "KB")

if "--no-pdf" not in sys.argv:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome")
        pg = br.new_page(viewport={"width": 1440, "height": 900})
        pg.goto((HERE / "index.html").as_uri())
        pg.evaluate("document.fonts.ready")
        pg.emulate_media(media="screen")
        h = pg.evaluate("Math.ceil(document.documentElement.scrollHeight)")
        pg.pdf(path=str(HERE / "MGI-27B-launch-post.pdf"), width="1440px", height=f"{h}px", print_background=True, page_ranges="1")
        br.close()
    print("MGI-27B-launch-post.pdf", h, "px tall")
