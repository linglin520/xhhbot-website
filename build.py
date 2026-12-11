"""Build the public command directory and the existing content editor."""
import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "dist"
esc = lambda value: html.escape(str(value), quote=True)


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def write(name, markup):
    (OUT / name).write_text(markup, encoding="utf-8")


def page(name, title, active, content, prefix=""):
    targets = (("help", "index.html", "指令目录"), ("logs", "changelog.html", "更新日志"))
    links = "".join(
        f'<a href="{prefix}{url}"' + (' aria-current="page"' if key == active else "") + f">{label}</a>"
        for key, url, label in targets
    )
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · {esc(name)}</title>
<meta name="description" content="鳕烩烩 QQ 机器人指令目录。搜索 DJMAX、白金档案、osu! 和猜歌等指令。">
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<script src="{prefix}assets/theme.js"></script>
<link rel="stylesheet" href="{prefix}assets/style.css">
<script defer src="{prefix}assets/site.js"></script>
</head><body>
<a class="skip-link" href="#main">跳到正文</a>
<header class="header">
  <a class="brand" href="{prefix}index.html"><img src="{prefix}assets/avatar.jpg" alt="" width="32" height="32">{esc(name)}</a>
  <nav aria-label="主导航">{links}</nav>
  <select id="theme" aria-label="外观"><option value="auto">跟随系统</option><option value="light">浅色</option><option value="dark">深色</option></select>
</header>
{content}
<div class="sr-only" id="clipboard-status" role="status"></div>
</body></html>"""


def directory(groups, notice):
    categories = [("all", "全部指令")] + [(g["id"], g["title"]) for g in groups]
    links = "".join(
        f'<a href="?category={esc(key)}#{esc(key) if key != "all" else "search"}" data-category="{esc(key)}">{esc(label)}</a>'
        for key, label in categories
    )
    sections = []
    for group in groups:
        commands = []
        for item in group["commands"]:
            title, command, description = (esc(item[key]) for key in ("title", "command", "description"))
            example = esc(item.get("example") or item["command"])
            detail = f'<p class="example">示例 <code>{example}</code></p>' if example != command else ""
            commands.append(
                f'<div class="command"><div class="command-content"><h3>{title}</h3>'
                f'<code class="syntax">{command}</code><p>{description}</p>{detail}</div>'
                f'<button type="button" data-copy="{example}" aria-label="复制{title}的用法">复制</button></div>'
            )
        sections.append(
            f'<section class="command-group" id="{esc(group["id"])}">'
            f'<h2>{esc(group["title"])}</h2><div class="command-list">{"".join(commands)}</div></section>'
        )
    return f"""<main id="main" class="layout">
<aside class="sidebar"><details id="categories" open><summary>指令分类</summary>
<nav aria-label="指令分类">{links}</nav></details></aside>
<div class="content">
  <h1>指令目录</h1>
  <label class="sr-only" for="search">搜索指令</label>
  <input type="search" id="search" placeholder="搜索指令、功能或示例" autocomplete="off">
  <p class="guide">{esc(notice)}</p>
  <p class="sr-only" id="result-count" role="status"></p>
  {"".join(sections)}
  <p class="empty" id="empty" hidden>没有找到相关指令。试试曲名、功能或斜杠指令。</p>
</div>
</main>"""


def build():
    site = read("content/site.json")
    groups = read("content/help.json")["groups"]
    entries = sorted(read("content/changelog.json")["entries"], key=lambda x: x["date"], reverse=True)
    config = read("deploy.json")
    ids = [g["id"] for g in groups]
    if len(set(ids)) != len(ids) or any(not re.fullmatch(r"[a-z0-9-]+", x) for x in ids):
        raise ValueError("分类标识必须是唯一的小写英文、数字或横线")
    for entry in entries:
        date.fromisoformat(entry["date"])
    OUT.mkdir(exist_ok=True)
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    (OUT / ".nojekyll").touch()
    domain = config.get("domain", "")
    if domain:
        if not re.fullmatch(r"[A-Za-z0-9.-]+", domain):
            raise ValueError("域名不能包含协议、路径或空格")
        write("CNAME", domain + "\n")
    else:
        (OUT / "CNAME").unlink(missing_ok=True)

    help_page = page(site["name"], "指令目录", "help", directory(groups, site["notice"]))
    write("index.html", help_page)
    write("help.html", help_page)

    releases = "".join(
        f'<article class="release"><time datetime="{esc(e["date"])}">{esc(e["date"])}</time>'
        f'<h2>{esc(e["title"])}</h2><p>{esc(e["body"])}</p></article>' for e in entries
    )
    write("changelog.html", page(site["name"], "更新日志", "logs",
          f'<main id="main" class="content changelog"><h1>更新日志</h1>{releases or "<p>暂无更新记录。</p>"}</main>'))

    (OUT / "admin").mkdir(exist_ok=True)
    ready = bool(config.get("repository") and config.get("oauth_base_url"))
    if ready:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", config["repository"]):
            raise ValueError("仓库格式应为 owner/repo")
        if not config["oauth_base_url"].startswith("https://"):
            raise ValueError("OAuth 服务必须使用 HTTPS")
        shutil.copy(ROOT / "admin/index.html", OUT / "admin/index.html")
        cms = read("admin/config.json")
        cms["backend"] = {"name": "github", "repo": config["repository"], "branch": config["branch"],
                          "base_url": config["oauth_base_url"], "auth_endpoint": "auth"}
        write("admin/config.yml", json.dumps(cms, ensure_ascii=False, indent=2))
    else:
        write("admin/index.html", page(site["name"], "管理后台", "admin",
              '<main id="main" class="content"><h1>管理后台</h1><p>内容编辑服务尚未配置。</p></main>', "../"))
        (OUT / "admin/config.yml").unlink(missing_ok=True)
    print(f"Built {OUT}")


if __name__ == "__main__":
    build()