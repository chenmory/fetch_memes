#!/usr/bin/env python3
"""
从中文互联网拉取「梗图/搞笑」相关图片：通过 B 站公开搜索 API，
按关键词检索视频，取封面图（多为中文标题、国内梗向内容）。
无需密钥；请合理控制请求频率。

下载默认保存到项目下的 memes_cn 目录（可用 --out 覆盖）。

可单独运行：python fetch_memes_cn.py --count 8 --download
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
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

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

# 轮换检索词，覆盖梗图 / 表情包 / 沙雕搞笑等（偏大众、中文语境）
DEFAULT_KEYWORDS = [
    "梗图",
    "表情包",
    "沙雕图",
    "搞笑图片",
    "网络热梗",
    "今日梗图",
    "meme合集",
    "斗图",
]


def _strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def _normalize_pic(url: str) -> str:
    u = (url or "").strip()
    if u.startswith("//"):
        return "https:" + u
    return u


def _request_bilibili_search(keyword: str, page: int, page_size: int) -> list[dict]:
    q = urllib.parse.quote(keyword)
    url = (
        "https://api.bilibili.com/x/web-interface/search/type"
        f"?keyword={q}&search_type=video&page={page}&page_size={page_size}"
    )
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Referer": "https://search.bilibili.com/all",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("code") != 0:
        raise ValueError(f"B站搜索失败: {data.get('message', data)}")
    return list(data.get("data", {}).get("result") or [])


def fetch_cn_memes(
    count: int,
    keywords: list[str] | None = None,
    page_size: int = 20,
    delay_sec: float = 0.35,
) -> list[dict]:
    """
    返回与 fetch_memes 相近的字段：title, url, subreddit, postLink, nsfw。
    图片来自视频封面，标题为中文（可能含少量英文）。
    """
    want = max(1, min(count, 50))
    kws = list(keywords) if keywords else list(DEFAULT_KEYWORDS)
    random.shuffle(kws)

    out: list[dict] = []
    seen_bvid: set[str] = set()
    page_by_kw: dict[str, int] = {k: 1 for k in kws}

    # 多关键词、多页轮询直到凑够条数
    rounds = 0
    max_rounds = max(30, want * 3)
    while len(out) < want and rounds < max_rounds:
        rounds += 1
        for kw in kws:
            if len(out) >= want:
                break
            p = page_by_kw[kw]
            try:
                items = _request_bilibili_search(kw, p, page_size)
            except (urllib.error.URLError, urllib.error.HTTPError, ValueError, json.JSONDecodeError):
                page_by_kw[kw] = p + 1
                continue

            if not items:
                page_by_kw[kw] = p + 1
                continue

            for it in items:
                if len(out) >= want:
                    break
                bvid = it.get("bvid") or ""
                if bvid and bvid in seen_bvid:
                    continue
                pic = _normalize_pic(it.get("pic") or "")
                if not pic:
                    continue
                title = _strip_html(it.get("title") or "untitled")
                arcurl = (it.get("arcurl") or "").strip()
                if not arcurl and bvid:
                    arcurl = f"https://www.bilibili.com/video/{bvid}"
                if bvid:
                    seen_bvid.add(bvid)
                out.append(
                    {
                        "title": title,
                        "url": pic,
                        "subreddit": f"B站·{kw}",
                        "postLink": arcurl,
                        "nsfw": False,
                    }
                )

            page_by_kw[kw] = p + 1
            if delay_sec > 0:
                time.sleep(delay_sec)

    if len(out) < want:
        raise ValueError(f"只凑到 {len(out)} 条，请稍后重试或减少数量")

    return out[:want]


def download_file(url: str, dest: Path) -> None:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Referer": "https://www.bilibili.com",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())


def _safe_filename(title: str, index: int, url: str) -> str:
    base = re.sub(r'[^\w\u4e00-\u9fff\-]+', "_", title)[:80].strip("_") or "meme"
    ext = Path(urllib.parse.urlparse(url).path).suffix or ".jpg"
    if ext.lower() not in {".jpg", ".jpeg", ".png", ".gif", ".webp"}:
        ext = ".jpg"
    return f"{index:02d}_{base}{ext}"


def main() -> int:
    parser = argparse.ArgumentParser(description="从 B 站搜索拉取中文语境梗图封面")
    parser.add_argument("--count", type=int, default=6, help="条数（默认 6）")
    parser.add_argument("--download", action="store_true")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("memes_cn"),
        help="下载目录（默认 ./memes_cn）",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        memes = fetch_cn_memes(args.count)
    except Exception as e:
        print(f"请求失败: {e}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(memes, ensure_ascii=False, indent=2))
        return 0

    out_dir = args.out
    if args.download:
        out_dir.mkdir(parents=True, exist_ok=True)

    for i, m in enumerate(memes, start=1):
        title = m.get("title") or "untitled"
        url = m.get("url") or ""
        sub = m.get("subreddit", "")
        post = m.get("postLink", "")
        nsfw = m.get("nsfw", False)
        print(
            f"[{i}] {title}\n"
            f"    来源: {sub}  NSFW: {nsfw}\n"
            f"    图片(封面): {url}\n"
            f"    视频: {post}"
        )
        if args.download and url:
            path = out_dir / _safe_filename(title, i, url)
            try:
                download_file(url, path)
                print(f"    已保存: {path}")
            except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
                print(f"    下载失败: {e}", file=sys.stderr)

    if not args.download:
        print(
            "\n说明: 图片来自 B 站视频封面，标题多为中文；"
            "与视频内画面不一定一致。可加 --download 保存到本地。",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
