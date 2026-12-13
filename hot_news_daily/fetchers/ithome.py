"""从 IT之家公开 RSS 订阅源读取科技新闻."""

import logging
from typing import List
from xml.etree import ElementTree

import requests

logger = logging.getLogger(__name__)

IT_HOME_RSS = "https://www.ithome.com/rss/"
BLOCK_WORDS = ["下载", "合集", "大全", "立即下载", "固件", "壁纸", "主题", "字体"]
REQUEST_TIMEOUT = 15
TARGET_COUNT = 10
MIN_TITLE_LENGTH = 10


def fetch_ithome() -> List[str]:
    """按订阅源顺序返回最多 10 条标题."""
    try:
        resp = requests.get(IT_HOME_RSS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        root = ElementTree.fromstring(resp.content)

        seen: set[str] = set()
        news: List[str] = []
        for item in root.findall("./channel/item"):
            title = " ".join(item.findtext("title", "").split())
            link = item.findtext("link", "").strip()
            if len(title) < MIN_TITLE_LENGTH or any(w in title for w in BLOCK_WORDS):
                continue

            key = link or title
            if key in seen:
                continue
            seen.add(key)
            news.append(f"• {title}")
            if len(news) >= TARGET_COUNT:
                break

        logger.info("IT之家 RSS 获取 %d 条", len(news))
        return news if news else ["暂无内容"]

    except requests.RequestException as e:
        logger.error("IT之家 RSS 请求失败: %s", e)
        return [f"抓取失败: {e}"]
    except ElementTree.ParseError as e:
        logger.error("IT之家 RSS 解析失败: %s", e)
        return ["IT之家订阅源格式异常，请检查日志"]
