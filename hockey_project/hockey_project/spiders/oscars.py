from datetime import datetime, timezone
from urllib.parse import urlencode

import scrapy

from hockey_project.items import OscarFilmItem


class OscarsSpider(scrapy.Spider):
    name = "oscars"
    allowed_domains = ["www.scrapethissite.com"]
    base_url = "https://www.scrapethissite.com/pages/ajax-javascript/"

    def __init__(self, years="2010-2015", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.years = self.parse_years(years)

    async def start(self):
        for request in self.build_year_requests():
            yield request

    def start_requests(self):
        yield from self.build_year_requests()

    def build_year_requests(self):
        for year in self.years:
            params = urlencode({"ajax": "true", "year": year})
            yield scrapy.Request(
                url=f"{self.base_url}?{params}",
                callback=self.parse,
                meta={"year": year},
            )

    def parse(self, response):
        for film in response.json():
            item = OscarFilmItem()
            item["title"] = film.get("title", "").strip()
            item["year"] = film.get("year", response.meta["year"])
            item["awards"] = film.get("awards")
            item["nominations"] = film.get("nominations")
            item["best_picture"] = film.get("best_picture", False)
            item["source_url"] = response.url
            item["scraped_at"] = datetime.now(timezone.utc).isoformat()
            yield item

    @staticmethod
    def parse_years(raw_years):
        years = []
        for chunk in str(raw_years).split(","):
            chunk = chunk.strip()
            if not chunk:
                continue
            if "-" in chunk:
                start, end = chunk.split("-", 1)
                years.extend(range(int(start), int(end) + 1))
            else:
                years.append(int(chunk))
        return sorted(set(years))
