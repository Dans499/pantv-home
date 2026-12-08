#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每天抓取 TMDB 的奈飞榜单，生成投影仪首页用的 home_data.json。

只使用 Python 标准库，GitHub Actions 不需要 pip install。
需要的环境变量（二选一）：
  TMDB_API_KEY        TMDB v3 API Key
  TMDB_BEARER_TOKEN   TMDB v4 Read Access Token
"""

from __future__ import annotations

import base64
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

API = "https://api.themoviedb.org/3"
IMAGE = "https://image.tmdb.org/t/p"
OUTPUT = Path(__file__).resolve().parent / "home_data.json"
SECTION_LIMIT = 14

API_KEY = os.environ.get("TMDB_API_KEY", "").strip() or "b0a3e44d50821f9ec2706ace8022ad06"
BEARER = os.environ.get("TMDB_BEARER_TOKEN", "").strip()


def api_get(path: str, **params) -> dict:
    params["language"] = "zh-CN"
    if BEARER:
        url = f"{API}{path}?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {BEARER}",
                "Accept": "application/json",
                "User-Agent": "pantv-home/1.0",
            },
        )
    elif API_KEY:
        params["api_key"] = API_KEY
        url = f"{API}{path}?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "User-Agent": "pantv-home/1.0"},
        )
    else:
        raise RuntimeError(
            "缺少 TMDB 密钥：请在 GitHub 仓库 Settings → Secrets 里添加 "
            "TMDB_API_KEY（v3 Key）或 TMDB_BEARER_TOKEN（v4 Read Token）"
        )

    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def discover(path: str, **params) -> list[dict]:
    data = api_get(path, **params)
    return data.get("results", []) or []


def first_year(value: str | None) -> int | None:
    if not value or len(value) < 4:
        return None
    try:
        return int(value[:4])
    except ValueError:
        return None


def to_show(item: dict) -> dict | None:
    title = (
        item.get("name")
        or item.get("title")
        or item.get("original_name")
        or item.get("original_title")
        or ""
    ).strip()
    if not title:
        return None
    poster_path = (item.get("poster_path") or "").strip()
    backdrop_path = (item.get("backdrop_path") or "").strip()
    poster = f"{IMAGE}/w500{poster_path}" if poster_path else ""
    backdrop = f"{IMAGE}/w1280{backdrop_path}" if backdrop_path else poster
    rating = item.get("vote_average")
    return {
        "title": title,
        "searchTitle": title,
        "year": first_year(item.get("first_air_date") or item.get("release_date")),
        "rating": round(float(rating), 1) if isinstance(rating, (int, float)) else None,
        "overview": (item.get("overview") or "").strip(),
        "posterUrl": poster,
        "imageUrl": backdrop,
    }


def build_sections() -> list[dict]:
    recent = (date.today() - timedelta(days=120)).isoformat()
    # Netflix 在 TMDB 的 provider id = 8；地区用 US（奈飞片库最全的公开区）
    netflix = {
        "with_watch_providers": "8",
        "watch_region": "US",
    }
    definitions = [
        (
            "netflix",
            "奈飞热剧",
            "/discover/tv",
            {**netflix, "sort_by": "popularity.desc", "vote_count.gte": "20"},
        ),
        (
            "netflix_new",
            "奈飞新剧",
            "/discover/tv",
            {
                **netflix,
                "sort_by": "first_air_date.desc",
                "first_air_date.gte": recent,
                "vote_count.gte": "5",
            },
        ),
        (
            "netflix_top",
            "高分神剧",
            "/discover/tv",
            {
                **netflix,
                "sort_by": "vote_average.desc",
                "vote_count.gte": "300",
                "vote_average.gte": "7.5",
            },
        ),
        (
            "us",
            "美剧",
            "/discover/tv",
            {
                "with_origin_country": "US",
                "sort_by": "popularity.desc",
                "vote_count.gte": "50",
            },
        ),
        (
            "gb",
            "英剧",
            "/discover/tv",
            {
                "with_origin_country": "GB",
                "sort_by": "popularity.desc",
                "vote_count.gte": "20",
            },
        ),
        (
            "kr",
            "韩剧",
            "/discover/tv",
            {
                "with_origin_country": "KR",
                "sort_by": "popularity.desc",
                "vote_count.gte": "20",
            },
        ),
        (
            "jp",
            "日剧",
            "/discover/tv",
            {
                "with_origin_country": "JP",
                "sort_by": "popularity.desc",
                "vote_count.gte": "20",
            },
        ),
        (
            "cn",
            "华语剧",
            "/discover/tv",
            {
                "with_origin_country": "CN|TW|HK",
                "sort_by": "popularity.desc",
                "vote_count.gte": "20",
            },
        ),
        (
            "anime",
            "动漫",
            "/discover/tv",
            {
                "with_genres": "16",
                "sort_by": "popularity.desc",
                "vote_count.gte": "20",
            },
        ),
        (
            "doc",
            "纪录片",
            "/discover/tv",
            {
                "with_genres": "99",
                "sort_by": "popularity.desc",
                "vote_count.gte": "10",
            },
        ),
        (
            "crime",
            "悬疑犯罪",
            "/discover/tv",
            {
                "with_genres": "9648|80",
                "sort_by": "popularity.desc",
                "vote_count.gte": "30",
            },
        ),
        (
            "movie",
            "奈飞电影",
            "/discover/movie",
            {**netflix, "sort_by": "popularity.desc", "vote_count.gte": "50"},
        ),
    ]

    sections: list[dict] = []
    for key, label, path, params in definitions:
        try:
            results = discover(path, **params)
        except Exception as exc:  # 单个分类失败不影响其它分类
            print(f"[warn] {label} 拉取失败: {exc}", file=sys.stderr)
            continue

        shows: list[dict] = []
        local_seen: set[str] = set()
        for item in results:
            tmdb_id = str(item.get("id") or "")
            if not tmdb_id or tmdb_id in local_seen:
                continue
            show = to_show(item)
            if not show:
                continue
            local_seen.add(tmdb_id)
            shows.append(show)
            if len(shows) >= SECTION_LIMIT:
                break

        if shows:
            sections.append({"key": key, "label": label, "shows": shows})
            print(f"[ok] {label}: {len(shows)} 部")

    return sections


def upload_to_alist(payload: bytes) -> None:
    """可选：把 home_data.json PUT 到 Alist/WebDAV 的完整文件地址。"""
    url = os.environ.get("ALIST_WEBDAV_FILE_URL", "").strip()
    user = os.environ.get("ALIST_USERNAME", "").strip()
    password = os.environ.get("ALIST_PASSWORD", "").strip()
    if not url:
        return
    request = urllib.request.Request(
        url,
        data=payload,
        method="PUT",
        headers={"Content-Type": "application/json"},
    )
    if user:
        token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
        request.add_header("Authorization", f"Basic {token}")
    with urllib.request.urlopen(request, timeout=25) as response:
        print(f"[ok] Alist 上传 HTTP {response.status}")


def main() -> int:
    sections = build_sections()
    if not sections:
        print("所有分类都没有数据，保留旧文件不覆盖", file=sys.stderr)
        return 1

    payload = {
        "version": 1,
        # 每次运行都变化，保证 GitHub 每天都有一次 commit，定时任务不会被 60 天规则暂停
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "sections": sections,
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"[ok] 写入 {OUTPUT} ({len(text)} bytes)")

    try:
        upload_to_alist(text.encode("utf-8"))
    except Exception as exc:
        print(f"[warn] Alist 上传失败（不影响仓库提交）: {exc}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
