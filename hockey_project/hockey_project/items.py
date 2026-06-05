import scrapy


class HockeyStandingItem(scrapy.Item):
    record_key = scrapy.Field()
    team = scrapy.Field()
    team_slug = scrapy.Field()
    year = scrapy.Field()
    wins = scrapy.Field()
    losses = scrapy.Field()
    ot_losses = scrapy.Field()
    win_pct = scrapy.Field()
    goals_for = scrapy.Field()
    goals_against = scrapy.Field()
    goal_diff = scrapy.Field()
    win_pct_band = scrapy.Field()
    goal_diff_status = scrapy.Field()
    source_url = scrapy.Field()
    scraped_at = scrapy.Field()


class OscarFilmItem(scrapy.Item):
    record_key = scrapy.Field()
    title = scrapy.Field()
    year = scrapy.Field()
    awards = scrapy.Field()
    nominations = scrapy.Field()
    best_picture = scrapy.Field()
    source_url = scrapy.Field()
    scraped_at = scrapy.Field()
