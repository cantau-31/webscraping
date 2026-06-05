import scrapy

from hockey_project.items import HockeyProjectItem


class HockeySpider(scrapy.Spider):
    name = "hockey"
    base_url = "https://www.scrapethissite.com/pages/forms/"
    seasons = range(1990, 2012)
    pages = range(1, 7)

    async def start(self):
        for request in self.build_season_requests():
            yield request

    def start_requests(self):
        yield from self.build_season_requests()

    def build_season_requests(self):
        for season in self.seasons:
            for page in self.pages:
                yield scrapy.FormRequest(
                    url=f"{self.base_url}?page_num={page}&per_page=100",
                    method="POST",
                    formdata={"season": str(season)},
                    callback=self.parse,
                    meta={"season": str(season)},
                    dont_filter=True,
                )

    def parse(self, response):
        expected_season = response.meta.get("season")
        for row in response.css("tr.team"):
            year = row.css("td.year::text").get("").strip()
            if expected_season and year != expected_season:
                continue

            item = HockeyProjectItem()
            item["team"] = row.css("td.name::text").get("").strip()
            item["year"] = year
            item["wins"] = row.css("td.wins::text").get("").strip()
            item["losses"] = row.css("td.losses::text").get("").strip()
            item["ot_losses"] = row.css("td.ot-losses::text").get("").strip()
            item["win_pct"] = row.css("td.pct::text").get("").strip()
            item["gf"] = row.css("td.gf::text").get("").strip()
            item["ga"] = row.css("td.ga::text").get("").strip()
            item["diff"] = row.css("td.diff::text").get("").strip()
            yield item
