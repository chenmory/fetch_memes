#!/usr/bin/env python3
"""
从互联网拉取梗图（meme）。

数据源：
  - source=reddit（默认）：meme-api.com（Reddit 等版块）
  - source=cn：B 站公开搜索，中文标题 + 视频封面图（偏中文互联网语境）

用法示例：
  python fetch_memes.py --count 8
  python fetch_memes.py --source cn --count 8 --download
  python fetch_memes.py --preset general --download --out ./memes
  python fetch_memes.py --preset programmer --count 5
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

# general：大众梗图（生活/情绪类模板多，不依赖编程知识）
# programmer：技术梗，偏圈内笑话
PRESETS = {
    "general": "wholesomememes+memes+MadeMeSmile",
    "story": "wholesomememes+memes+MadeMeSmile",  # 与 general 相同，兼容旧参数
    "programmer": "ProgrammerHumor",
}

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)


def _request_json(url: str, timeout: float = 30.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    return json.loads(raw.decode("utf-8"))


def _safe_filename(title: str, index: int, url: str) -> str:
    base = re.sub(r'[^\w\u4e00-\u9fff\-]+', "_", title)[:80].strip("_") or "meme"
    ext = Path(urllib.parse.urlparse(url).path).suffix or ".jpg"
    if ext.lower() not in {".jpg", ".jpeg", ".png", ".gif", ".webp"}:
        ext = ".jpg"
    return f"{index:02d}_{base}{ext}"


def fetch_memes(subreddits: str, count: int) -> list[dict]:
    """GET /gimme/{subreddits}/{count} — 返回 meme 列表。"""
    path = urllib.parse.quote(subreddits, safe="+")
    url = f"https://meme-api.com/gimme/{path}/{count}"
    data = _request_json(url)
    memes = data.get("memes")
    if not memes:
        single = data.get("url")
        if single:
            return [data]
        raise ValueError(f"接口未返回 memes: {data!r}")
    return memes


def download_file(url: str, dest: Path) -> None:
    headers = {"User-Agent": USER_AGENT}
    if "hdslb.com" in url or "bilibili.com" in url:
        headers["Referer"] = "https://www.bilibili.com/"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())


def main() -> int:
    parser = argparse.ArgumentParser(description="拉取梗图链接，并可下载到本地")
    parser.add_argument(
        "--source",
        choices=("reddit", "cn"),
        default="reddit",
        help="reddit：英文社区梗图；cn：中文（B站搜索封面，见 fetch_memes_cn）",
    )
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS.keys()),
        default="general",
        help="预设版块：general/story 为大众向；programmer 为程序员梗（仅 source=reddit）",
    )
    parser.add_argument(
        "--subreddits",
        help="自定义版块，用 + 连接，例如 wholesomememes+memes（覆盖 preset）",
    )
    parser.add_argument("--count", type=int, default=6, help="获取条数（默认 6）")
    parser.add_argument(
        "--download",
        action="store_true",
        help="把图片下载到 --out 目录",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="下载目录（默认 ./memes；--source cn 时默认 ./memes_cn）",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="只输出 JSON，便于脚本处理",
    )
    args = parser.parse_args()
    out_dir = (
        args.out
        if args.out is not None
        else (Path("memes_cn") if args.source == "cn" else Path("memes"))
    )

    try:
        if args.source == "cn":
            from fetch_memes_cn import fetch_cn_memes

            memes = fetch_cn_memes(max(1, min(args.count, 50)))
        else:
            subs = args.subreddits or PRESETS[args.preset]
            memes = fetch_memes(subs, max(1, min(args.count, 50)))
    except (urllib.error.URLError, urllib.error.HTTPError, ValueError, json.JSONDecodeError) as e:
        print(f"请求失败: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"请求失败: {e}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(memes, ensure_ascii=False, indent=2))
        return 0

    if args.download:
        out_dir.mkdir(parents=True, exist_ok=True)

    for i, m in enumerate(memes, start=1):
        title = m.get("title") or "untitled"
        url = m.get("url") or ""
        sub = m.get("subreddit", "")
        post = m.get("postLink", "")
        nsfw = m.get("nsfw", False)
        src_label = "视频" if args.source == "cn" else "帖子"
        line = f"[{i}] {title}\n    版块: {sub}  NSFW: {nsfw}\n    图片: {url}\n    {src_label}: {post}"
        print(line)
        if args.download and url:
            name = _safe_filename(title, i, url)
            path = out_dir / name
            try:
                download_file(url, path)
                print(f"    已保存: {path}")
            except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
                print(f"    下载失败: {e}", file=sys.stderr)

    if not args.download:
        print(
            "\n提示: 加上 --download 可把图片保存到本地。"
            "英文梗用默认即可；中文梗图用 --source cn；技术梗用 --preset programmer。",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
