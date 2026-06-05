# Collecte industrielle d'un palmares sportif

Projet Scrapy pour collecter le palmares Hockey Teams de Scrape This Site et le bonus AJAX Oscars.

## Installation

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

## Lancer la collecte principale

```bash
scrapy crawl hockey
```

La collecte suit la pagination HTML de `https://www.scrapethissite.com/pages/forms/`, avec `per_page=100` par defaut. Les donnees sont stockees dans `data/palmares.sqlite`.

Options utiles :

```bash
scrapy crawl hockey -a team=Bruins
scrapy crawl hockey -a season=1995
scrapy crawl hockey -a team=Bruins -a season=1995
scrapy crawl hockey -a per_page=25
```

Le formulaire public filtre les equipes via le parametre GET `q`. La saison n'est pas exposee par ce formulaire ; l'option `season` applique donc un filtrage spider apres collecte des pages.

## Bonus AJAX Oscars

```bash
scrapy crawl oscars
scrapy crawl oscars -a years=2012-2015
scrapy crawl oscars -a years=2010,2012,2015
```

Le spider appelle directement l'API cachee observee par le JavaScript :

```text
/pages/ajax-javascript/?ajax=true&year=2015
```

## Robustesse production

- Politesse : `ROBOTSTXT_OBEY`, `DOWNLOAD_DELAY`, `CONCURRENT_REQUESTS_PER_DOMAIN=1`, AutoThrottle.
- Resilience : retries sur 408, 429, 5xx et timeout configure.
- Idempotence : SQLite `UPSERT` avec cle stable `record_key`, relancable chaque nuit sans doublon.
- Normalisation : typage des nombres, slug equipe, categorie de victoire, statut du differentiel de buts.

## Verifier la base

```bash
sqlite3 data/palmares.sqlite 'select count(*) from hockey_standings;'
sqlite3 data/palmares.sqlite 'select count(*) from oscar_films;'
```
