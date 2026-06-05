# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

import scrapy


class HockeyProjectItem(scrapy.Item):
    team = scrapy.Field()
    year = scrapy.Field()
    wins = scrapy.Field()
    losses = scrapy.Field()
    ot_losses = scrapy.Field()
    win_pct = scrapy.Field()
    gf = scrapy.Field()
    ga = scrapy.Field()
    diff = scrapy.Field()


class OscarFilmItem(scrapy.Item):
    title = scrapy.Field()
    year = scrapy.Field()
    awards = scrapy.Field()
    nominations = scrapy.Field()
    best_picture = scrapy.Field()
