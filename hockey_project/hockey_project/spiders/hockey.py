from datetime import datetime, timezone
from urllib.parse import urlencode

import scrapy

from hockey_project.items import HockeyStandingItem


class HockeySpider(scrapy.Spider):
    name = "hockey"
    allowed_domains = ["www.scrapethissite.com"]
    base_url = "https://www.scrapethissite.com/pages/forms/"

    def __init__(self, team=None, season=None, per_page=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.team_query = team
        self.season = self.parse_optional_int(season, "season")
        self.per_page = self.parse_optional_int(per_page, "per_page") or 100

    async def start(self):
        yield self.build_initial_request()

    def start_requests(self):
        yield self.build_initial_request()

    def build_initial_request(self):
        params = {"page_num": "1", "per_page": str(self.per_page)}
        if self.team_query:
            params["q"] = self.team_query

        return scrapy.Request(
            url=f"{self.base_url}?{urlencode(params)}",
            callback=self.parse,
        )

    def parse(self, response):
        for row in response.css("tr.team"):
            year = self.clean(row.css("td.year::text").get())
            if self.season is not None and int(year) != self.season:
                continue

            item = HockeyStandingItem()
            item["team"] = self.clean(row.css("td.name::text").get())
            item["year"] = year
            item["wins"] = self.clean(row.css("td.wins::text").get())
            item["losses"] = self.clean(row.css("td.losses::text").get())
            item["ot_losses"] = self.clean(row.css("td.ot-losses::text").get())
            item["win_pct"] = self.clean(row.css("td.pct::text").get())
            item["goals_for"] = self.clean(row.css("td.gf::text").get())
            item["goals_against"] = self.clean(row.css("td.ga::text").get())
            item["goal_diff"] = self.clean(row.css("td.diff::text").get())
            item["source_url"] = response.url
            item["scraped_at"] = datetime.now(timezone.utc).isoformat()
            yield item

        yield from self.follow_numeric_pagination(response)

    def follow_numeric_pagination(self, response):
        for link in response.css("ul.pagination a"):
            label = self.clean(" ".join(link.css("::text").getall()))
            href = link.attrib.get("href")
            if not href or not label.isdigit():
                continue
            yield response.follow(href, callback=self.parse)

    @staticmethod
    def clean(value):
        return " ".join((value or "").split())

    @staticmethod
    def parse_optional_int(value, arg_name):
        if value in (None, ""):
            return None
        try:
            return int(value)
        except ValueError as exc:
            raise ValueError(f"{arg_name} must be an integer, got {value!r}") from exc
