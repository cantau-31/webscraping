import scrapy

from hockey_project.items import OscarFilmItem


class OscarsSpider(scrapy.Spider):
    name = "oscars"
    base_url = "https://www.scrapethissite.com/pages/ajax-javascript/"
    years = range(2010, 2016)

    async def start(self):
        for request in self.build_year_requests():
            yield request

    def start_requests(self):
        yield from self.build_year_requests()

    def build_year_requests(self):
        for year in self.years:
            yield scrapy.Request(
                url=f"{self.base_url}?ajax=true&year={year}",
                callback=self.parse,
                meta={"year": year},
                dont_filter=True,
            )

    def parse(self, response):
        for film in response.json():
            item = OscarFilmItem()
            item["title"] = film.get("title", "").strip()
            item["year"] = film.get("year", response.meta["year"])
            item["awards"] = film.get("awards")
            item["nominations"] = film.get("nominations")
            item["best_picture"] = film.get("best_picture", False)
            yield item
