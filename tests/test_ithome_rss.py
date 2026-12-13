"""使用离线 RSS 样本测试 IT 之家订阅源."""

from unittest.mock import Mock

import requests

from hot_news_daily.fetchers import ithome


def mock_response(monkeypatch, xml, status=200):
    response = requests.Response()
    response.status_code = status
    response.url = ithome.IT_HOME_RSS
    response._content = xml.encode("utf-8")
    get = Mock(return_value=response)
    monkeypatch.setattr(ithome.requests, "get", get)
    return get


def test_rss_returns_titles_in_order_and_applies_filters(monkeypatch):
    extra = "".join(
        f"<item><title>第 {i} 条足够长的科技新闻样本标题</title><link>/{i}</link></item>"
        for i in range(12)
    )
    get = mock_response(
        monkeypatch,
        """<rss version="2.0"><channel>
        <item><title><![CDATA[新品 A & B 公开发布了更新消息]]></title><link>/1/041/276.htm</link></item>
        <item><title>故意重复链接的超长科技新闻标题</title><link>/1/041/276.htm</link></item>
        <item><title>这里是一个应该排除的壁纸下载标题</title><link>/blocked</link></item>
        <item><title>过短</title></item>
        <item><link>/untitled</link></item>
        """ + extra + "</channel></rss>",
    )

    assert ithome.fetch_ithome() == ["• 新品 A & B 公开发布了更新消息"] + [
        f"• 第 {i} 条足够长的科技新闻样本标题" for i in range(9)
    ]
    get.assert_called_once_with("https://www.ithome.com/rss/", timeout=15)


def test_empty_rss_reports_no_items(monkeypatch):
    mock_response(monkeypatch, "<rss><channel /></rss>")
    assert ithome.fetch_ithome() == ["暂无内容"]


def test_http_error_is_not_reported_as_empty_feed(monkeypatch):
    mock_response(monkeypatch, "<rss><channel /></rss>", status=503)
    assert ithome.fetch_ithome()[0].startswith("抓取失败: 503")


def test_malformed_rss_reports_parse_error(monkeypatch):
    mock_response(monkeypatch, "<rss>")
    assert ithome.fetch_ithome() == ["IT之家订阅源格式异常，请检查日志"]
