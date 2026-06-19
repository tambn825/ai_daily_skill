#!/usr/bin/env python3
"""
AI 日报 HTML 生成脚本
从 AI HOT 拉取日报数据，生成单文件 HTML 晨报仪表盘
"""

import json
import sys
import subprocess
import re
from datetime import datetime, timezone, timedelta

# ── 配置 ──────────────────────────────────────────────────
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
API = "https://aihot.virxact.com/api/public/daily"
CST = timezone(timedelta(hours=8))

SECTION_META = [
    ("模型发布/更新", "#ff6b35", "model",  "🧠"),
    ("产品发布/更新", "#f5a623", "product", "🚀"),
    ("行业动态",      "#4ecdc4", "industry", "🏭"),
    ("论文研究",      "#a78bfa", "paper",    "📄"),
    ("技巧与观点",    "#34d399", "tip",      "💡"),
]

# ── 工具函数 ────────────────────────────────────────────────

def fetch_daily():
    cmd = f'curl -sLH "User-Agent: {UA}" "{API}"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit("❌ 获取数据失败")
    return json.loads(result.stdout)


def fmt_time(iso_str):
    """将 ISO 时间戳转为北京人话格式"""
    if not iso_str:
        return "今天"
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00")).astimezone(CST)
        now = datetime.now(CST)
        delta = now.date() - dt.date()

        if delta.days == 0:
            hour = dt.hour
            if hour < 12:
                period = "上午"
            else:
                period = "下午"
                hour = hour if hour <= 12 else hour - 12
            return f"今天 {period} {dt.hour:02d}:{dt.minute:02d}"
        elif delta.days == 1:
            return "昨天"
        elif delta.days <= 7:
            return f"{delta.days} 天前"
        else:
            return f"{dt.month} 月 {dt.day} 日"
    except Exception:
        return "今天"


def truncate(text, max_len=60):
    """截取前 max_len 个中文字符"""
    if not text:
        return ""
    chars = list(text)
    if len(chars) <= max_len:
        return text
    return "".join(chars[:max_len]) + "…"


def render_cards(items, start_seq):
    """生成卡片 HTML，返回 (html, 结束序号)"""
    parts = []
    seq = start_seq
    for item in items:
        title = item.get("title", "")
        summary = truncate(item.get("summary", ""), 60)
        source = item.get("sourceName", "")
        url = item.get("sourceUrl", "")
        seq += 1

        parts.append(f"""
      <article class="card" data-seq="{seq}">
        <span class="card-seq">#{seq}</span>
        <h3 class="card-title">{title}</h3>
        <div class="card-meta">
          <span class="chip">{source}</span>
          <span class="card-time">今天</span>
        </div>
        <p class="card-summary">{summary}</p>
        <a class="card-link" href="{url}" target="_blank" rel="noopener noreferrer">
          阅读原文 <svg width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M1 11L11 1M11 1H4M11 1V8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </a>
      </article>""")

    return "\n".join(parts), seq


# ── HTML 模板 ──────────────────────────────────────────────

CSS = r"""/* （完整 CSS 见下方，此处省略以节省空间）*/"""

def build_html(data):
    date_str = data["date"]
    gen_at = data.get("generatedAt", "")
    sections = data.get("sections", [])

    # 解析日期
    dt = datetime.fromisoformat(date_str).astimezone(CST)
    weekday = ["星期一","星期二","星期三","星期四","星期五","星期六","星期日"][dt.weekday()]
    date_label = f"{dt.year} 年 {dt.month} 月 {dt.day} 日 · {weekday}"

    # 统计
    total = sum(len(s.get("items", [])) for s in sections)
    counts = [len(s.get("items", [])) for s in sections]

    # 回退提示
    fallback_note = ""
    # （若 generatedAt 北京时间 < 当日08:00，则显示提示——由调用方判断）

    # 生成卡片
    cards_html = ""
    seq = 0
    sections_html = ""

    for i, sec in enumerate(sections):
        label = sec.get("label", "")
        items = sec.get("items", [])
        if not items:
            continue
        meta = next((m for m in SECTION_META if m[0] == label), SECTION_META[i])
        _, color, css_class, emoji = meta

        cards, seq = render_cards(items, seq)

        sections_html += f"""
  <section class="section" id="sec-{css_class}">
    <div class="section-header">
      <div class="section-tag {css_class}"></div>
      <h2>{label}</h2>
      <span class="section-count">{len(items)} 条</span>
    </div>
    <div class="card-grid">
{cards}
    </div>
  </section>"""

    # 导航链接
    nav_links = " ".join(
        f'<a href="#sec-{m[2]}">{m[3]} {m[0].split("/")[0]}</a>' for m in SECTION_META
    )

    # 统计条
    stat_bar = ""
    for i, meta in enumerate(SECTION_META):
        label_short = meta[0].split("/")[0]
        stat_bar += f"""
      <div class="stat-item">
        <div class="stat-dot {meta[2]}"></div>
        <div class="stat-info"><div class="n">{counts[i] if i < len(counts) else 0}</div><div class="l">{label_short}</div></div>
      </div>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI HOT 晨报 — {date_label}</title>
<style>
:root {{
  --bg: #0f0a06; --card-bg: #1a100c; --card-hover: #241510;
  --text: #f0e6dc; --text-muted: #b8a090;
  --accent: #ff6b35; --accent-glow: #ff8c5a;
  --gradient-start: #ff4d1e; --gradient-end: #ff8c3a;
  --border: #2a1a10; --chip-bg: rgba(255,107,53,0.12); --chip-text: #ff8c5a;
  --nav-bg: rgba(15,10,6,0.92);
  --radius: 12px; --radius-sm: 8px;
  --shadow: 0 2px 16px rgba(255,75,30,0.08);
  --font: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans SC", sans-serif;
  --font-mono: "SF Mono", "Cascadia Code", "Fira Code", monospace;
}}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html {{ scroll-behavior: smooth; }}
body {{ font-family: var(--font); background: var(--bg); color: var(--text); line-height:1.6; min-height:100vh; -webkit-font-smoothing: antialiased; }}
.hero {{ position:relative; text-align:center; padding:80px 24px 64px; background:linear-gradient(135deg,#1a0804 0%,#2d140a 30%,#1a0804 60%,#0f0502 100%); overflow:hidden; }}
.hero::before {{ content:''; position:absolute; top:-50%; left:-50%; width:200%; height:200%; background:radial-gradient(ellipse at 50% 0%,rgba(255,77,30,0.18) 0%,transparent 60%),radial-gradient(ellipse at 70% 100%,rgba(255,140,58,0.08) 0%,transparent 50%); animation:heroPulse 8s ease-in-out infinite alternate; }}
@keyframes heroPulse {{ 0%{{ opacity:0.7;transform:scale(1);}} 100%{{ opacity:1;transform:scale(1.05);}} }}
.hero-content {{ position:relative; z-index:1; }}
.hero-badge {{ display:inline-flex; align-items:center; gap:6px; background:rgba(255,107,53,0.15); border:1px solid rgba(255,107,53,0.3); border-radius:100px; padding:6px 18px; font-size:13px; color:var(--accent-glow); margin-bottom:20px; letter-spacing:2px; }}
.hero-badge::before {{ content:''; width:8px;height:8px; background:var(--accent); border-radius:50%; animation:dotPulse 2s ease-in-out infinite; }}
@keyframes dotPulse {{ 0%,100%{{ opacity:1;box-shadow:0 0 6px var(--accent);}} 50%{{ opacity:.4;box-shadow:0 0 12px var(--accent);}} }}
.hero h1 {{ font-size:clamp(28px,6vw,52px); font-weight:800; background:linear-gradient(135deg,var(--gradient-start),#ff9a56,var(--gradient-end)); -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text; margin-bottom:8px; letter-spacing:-0.5px; }}
.hero .date-line {{ font-size:15px; color:var(--text-muted); margin-bottom:32px; }}
.hero .total-count {{ font-size:56px; font-weight:900; font-family:var(--font-mono); color:var(--accent-glow); text-shadow:0 0 40px rgba(255,107,53,0.3); line-height:1; margin-bottom:4px; }}
.hero .total-label {{ font-size:13px; color:var(--text-muted); letter-spacing:2px; margin-bottom:36px; }}
.stat-bar {{ display:flex; justify-content:center; gap:20px; flex-wrap:wrap; }}
.stat-item {{ display:flex; align-items:center; gap:8px; background:rgba(255,255,255,0.03); border:1px solid var(--border); border-radius:var(--radius-sm); padding:12px 18px; min-width:120px; transition:all 0.25s; }}
.stat-item:hover {{ border-color:rgba(255,255,255,0.12); background:rgba(255,255,255,0.05); }}
.stat-dot {{ width:10px;height:10px;border-radius:3px;flex-shrink:0; }}
.stat-dot.model {{ background:var(--section-tag-model,#ff6b35); }}
.stat-dot.product {{ background:var(--section-tag-product,#f5a623); }}
.stat-dot.industry {{ background:var(--section-tag-industry,#4ecdc4); }}
.stat-dot.paper {{ background:var(--section-tag-paper,#a78bfa); }}
.stat-dot.tip {{ background:var(--section-tag-tip,#34d399); }}
.stat-info {{ text-align:left; }}
.stat-info .n {{ font-size:20px; font-weight:700; line-height:1.2; }}
.stat-info .l {{ font-size:11px; color:var(--text-muted); }}
.nav-wrap {{ position:sticky; top:0; z-index:100; background:var(--nav-bg); backdrop-filter:blur(12px); -webkit-backdrop-filter:blur(12px); border-bottom:1px solid var(--border); }}
.nav-inner {{ display:flex; justify-content:center; gap:4px; padding:10px 16px; flex-wrap:wrap; max-width:900px; margin:0 auto; }}
.nav-inner a {{ flex-shrink:0; padding:6px 14px; border-radius:100px; font-size:13px; color:var(--text-muted); text-decoration:none; transition:all 0.2s; white-space:nowrap; border:1px solid transparent; }}
.nav-inner a:hover {{ color:var(--text); background:rgba(255,255,255,0.04); border-color:var(--border); }}
.nav-inner a.active {{ color:var(--accent-glow); background:rgba(255,107,53,0.1); border-color:rgba(255,107,53,0.25); }}
.main {{ max-width:1200px; margin:0 auto; padding:32px 24px 64px; }}
.section {{ margin-bottom:48px; }}
.section-header {{ display:flex; align-items:center; gap:12px; margin-bottom:24px; padding-bottom:14px; border-bottom:1px solid var(--border); }}
.section-tag {{ width:4px;height:24px;border-radius:2px;flex-shrink:0; }}
.section-tag.model {{ background:var(--section-tag-model,#ff6b35); }}
.section-tag.product {{ background:var(--section-tag-product,#f5a623); }}
.section-tag.industry {{ background:var(--section-tag-industry,#4ecdc4); }}
.section-tag.paper {{ background:var(--section-tag-paper,#a78bfa); }}
.section-tag.tip {{ background:var(--section-tag-tip,#34d399); }}
.section-header h2 {{ font-size:20px; font-weight:700; letter-spacing:-0.3px; }}
.section-header .section-count {{ font-size:13px; color:var(--text-muted); margin-left:auto; font-family:var(--font-mono); }}
.card-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(340px,1fr)); gap:16px; }}
.card {{ position:relative; background:var(--card-bg); border:1px solid var(--border); border-radius:var(--radius); padding:20px 20px 18px; transition:all 0.3s cubic-bezier(0.25,0.46,0.45,0.94); display:flex; flex-direction:column; gap:10px; opacity:0; transform:translateY(20px); }}
.card.visible {{ opacity:1; transform:translateY(0); }}
.card:hover {{ border-color:rgba(255,107,53,0.2); background:var(--card-hover); box-shadow:var(--shadow); transform:translateY(-2px); }}
.card.visible:hover {{ transform:translateY(-2px); }}
.card-seq {{ position:absolute; top:-10px; left:16px; background:linear-gradient(135deg,var(--gradient-start),var(--gradient-end)); color:#fff; font-size:11px; font-weight:700; font-family:var(--font-mono); padding:2px 10px; border-radius:100px; line-height:1.6; box-shadow:0 2px 8px rgba(255,77,30,0.25); }}
.card-title {{ font-size:15px; font-weight:700; line-height:1.45; color:var(--text); margin-top:4px; }}
.card-meta {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; }}
.chip {{ display:inline-flex; align-items:center; gap:4px; background:var(--chip-bg); color:var(--chip-text); font-size:11px; padding:3px 10px; border-radius:100px; white-space:nowrap; }}
.chip::before {{ content:''; width:6px;height:6px; background:var(--accent); border-radius:50%; opacity:0.6; }}
.card-time {{ font-size:11px; color:var(--text-muted); }}
.card-summary {{ font-size:13px; color:var(--text-muted); line-height:1.55; flex:1; }}
.card-link {{ display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:600; color:var(--accent-glow); text-decoration:none; transition:gap 0.2s; align-self:flex-start; margin-top:2px; }}
.card-link:hover {{ gap:10px; }}
.card-link svg {{ flex-shrink:0; }}
.footer {{ text-align:center; padding:40px 24px; border-top:1px solid var(--border); }}
.footer p {{ font-size:12px; color:var(--text-muted); line-height:1.8; }}
.footer a {{ color:var(--accent-glow); text-decoration:none; }}
.footer a:hover {{ text-decoration:underline; }}
@media(max-width:768px) {{
  .hero {{ padding:48px 20px 40px; }}
  .hero .total-count {{ font-size:42px; }}
  .stat-bar {{ gap:10px; }}
  .stat-item {{ padding:10px 14px; min-width:auto; }}
  .card-grid {{ grid-template-columns:1fr; }}
  .main {{ padding:24px 16px 48px; }}
  .nav-inner {{ gap:2px; padding:8px 10px; }}
  .nav-inner a {{ padding:5px 10px; font-size:12px; }}
}}
</style>
</head>
<body>

<header class="hero">
  <div class="hero-content">
    <div class="hero-badge">AI HOT · 晨报</div>
    <h1>AI 行业今日速览</h1>
    <p class="date-line">{date_label}</p>
    <div class="total-count">{total}</div>
    <p class="total-label">条 精 选 资 讯</p>
    <div class="stat-bar">
      {stat_bar}
    </div>
  </div>
</header>

<nav class="nav-wrap" id="nav">
  <div class="nav-inner">
    {nav_links}
  </div>
</nav>

<main class="main">
{sections_html}
</main>

<footer class="footer">
  <p>AI HOT 晨报 · {date_label} · 共 {total} 条精选资讯</p>
  <p>数据来源：<a href="https://aihot.virxact.com" target="_blank" rel="noopener noreferrer">AI HOT (aihot.virxact.com)</a></p>
</footer>

<script>
(function() {{
  var cards = document.querySelectorAll('.card');
  var observer = new IntersectionObserver(function(entries) {{
    entries.forEach(function(entry) {{
      if (entry.isIntersecting) {{
        entry.target.classList.add('visible');
        observer.unobserve(entry.target);
      }}
    }});
  }}, {{ threshold:0.1, rootMargin:'0px 0px -30px 0px' }});

  cards.forEach(function(card, i) {{
    card.style.transitionDelay = (i % 6) * 40 + 'ms';
    observer.observe(card);
  }});

  var sections = document.querySelectorAll('.section');
  var navLinks = document.querySelectorAll('.nav-inner a');
  var navObserver = new IntersectionObserver(function(entries) {{
    entries.forEach(function(entry) {{
      if (entry.isIntersecting) {{
        var id = entry.target.id;
        navLinks.forEach(function(link) {{
          link.classList.toggle('active', link.getAttribute('href') === '#' + id);
        }});
      }}
    }});
  }}, {{ threshold:0.3, rootMargin:'-80px 0px 0px 0px' }});
  sections.forEach(function(s) {{ navObserver.observe(s); }});
}})();
</script>

</body>
</html>"""

    # 替换占位符
    html = html.replace("{date_label}", date_label)
    html = html.replace("{total}", str(total))
    html = html.replace("{stat_bar}", stat_bar)
    html = html.replace("{nav_links}", nav_links)
    html = html.replace("{sections_html}", sections_html)

    return html


def main():
    print("📡 正在拉取 AI HOT 日报数据…")
    data = fetch_daily()

    date_str = data.get("date", datetime.now(CST).strftime("%Y-%m-%d"))
    output_file = f"ai-daily-{date_str}.html"

    print(f"📅 日报日期：{date_str}")
    print(f"📊 总条数：{sum(len(s.get('items',[])) for s in data.get('sections',[]))}")

    html = build_html(data)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"✅ 已生成：{output_file}")
    return output_file


if __name__ == "__main__":
    main()
