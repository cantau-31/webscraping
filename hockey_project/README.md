# M203 - Projet final - Sujet 2

Collecte industrielle d'un palmares sportif  
IPSSI - Formation Data & IA - Module Web Scraping

Groupe : Steven, Julien, Redouane  
Cible : `scrapethissite.com/pages/forms/` (Hockey Teams NHL)  
Bonus : `scrapethissite.com/pages/ajax-javascript/` (Oscars AJAX)

## 1. Resultat de la recon

Avant de coder, on a analyse la cible avec DevTools et le code source.

Sur la page Hockey, les donnees sont directement presentes dans le HTML. Les lignes d'equipes sont dans des balises :

```html
<tr class="team">
```

On y retrouve les champs du palmares : equipe, annee, victoires, defaites, defaites en prolongation, pourcentage de victoire, buts marques, buts encaisses et difference de buts.

La pagination se fait avec un parametre GET :

```text
?page_num=1
?page_num=2
...
```

Le formulaire de recherche utilise le parametre `q`, par exemple :

```text
/pages/forms/?q=Bruins
```

## 2. Regime choisi

Pour la cible Hockey, le regime retenu est le scraping HTML statique avec Scrapy et des selecteurs CSS.

On n'utilise pas Playwright ou Selenium, car les donnees sont deja visibles dans le HTML. Un navigateur headless serait donc plus lourd et inutile ici.

Pour le bonus Oscars, le cas est different : la page charge ses donnees en AJAX. On appelle donc directement l'endpoint cache :

```text
/pages/ajax-javascript/?ajax=true&year=2015
```

## 3. Pourquoi Scrapy ?

Scrapy est adapte ici pour deux raisons principales :

- Volume : le site contient 582 lignes Hockey sur plusieurs pages.
- Production : le projet doit etre relancable sans creer de doublons.

Scrapy permet aussi de centraliser la politesse, les retries et le stockage dans une pipeline.

## 4. Architecture du projet

```text
hockey_project/
  scrapy.cfg
  requirements.txt
  README.md
  hockey.db
  hockey_project/
    spiders/
      hockey.py       -> spider principal Hockey
      oscars.py       -> bonus AJAX Oscars
    items.py          -> definition des items Scrapy
    pipelines.py      -> stockage SQLite + idempotence
    settings.py       -> User-Agent, retries, delai, pipeline activee
    middlewares.py    -> genere par Scrapy
    __init__.py
```

## 5. Spider Hockey

Le spider `hockey.py` demarre sur la page Hockey, extrait les lignes `tr.team`, puis suit les liens numeriques de pagination.

Champs recuperes :

- `team`
- `year`
- `wins`
- `losses`
- `ot_losses`
- `win_pct`
- `gf`
- `ga`
- `diff`

Options utiles :

```bash
scrapy crawl hockey -a team=Bruins
scrapy crawl hockey -a season=1995
scrapy crawl hockey -a team=Bruins -a season=1995
```

Le filtre `team` exploite le formulaire du site avec `q`. Le filtre `season` est applique cote spider, car le site ne propose pas de vrai filtre serveur par saison.

## 6. Pipeline et base de donnees

La pipeline Scrapy recoit chaque item envoye par le spider et l'enregistre dans une base SQLite.

Base utilisee :

```text
hockey.db
```

Table principale :

```text
hockey_stats
```

La table contient :

- le nom de l'equipe ;
- l'annee ;
- les victoires ;
- les defaites ;
- les defaites en prolongation ;
- le pourcentage de victoire ;
- les buts marques ;
- les buts encaisses ;
- la difference de buts.

Pour eviter les doublons, la table possede une contrainte unique sur :

```text
(team, year)
```

L'insertion utilise :

```sql
INSERT OR IGNORE
```

Donc si on relance le spider plusieurs fois, SQLite ignore les lignes deja presentes au lieu de les ajouter une deuxieme fois.

## 7. Resilience

Dans `settings.py`, on configure :

```python
ROBOTSTXT_OBEY = True
CONCURRENT_REQUESTS_PER_DOMAIN = 1
DOWNLOAD_DELAY = 1
RETRY_ENABLED = True
RETRY_TIMES = 3
USER_AGENT = "hockey-scraper/1.0 (projet M203 IPSSI)"
```

Cela permet :

- de respecter le site ;
- de ne pas envoyer trop de requetes en parallele ;
- de relancer certaines requetes en cas d'erreur temporaire ;
- d'identifier proprement le crawler.

## 8. Bonus AJAX Oscars

Le spider `oscars.py` traite la page bonus Oscars.

Contrairement a la page Hockey, les donnees Oscars ne sont pas directement visibles dans le HTML initial. Elles sont chargees par JavaScript avec une requete AJAX.

Le spider appelle donc directement l'API cachee :

```text
https://www.scrapethissite.com/pages/ajax-javascript/?ajax=true&year=2015
```

La reponse est en JSON. Le spider utilise donc :

```python
response.json()
```

Champs recuperes :

- `title`
- `year`
- `awards`
- `nominations`
- `best_picture`

Ces donnees sont stockees dans la table :

```text
oscar_films
```

## 9. Lancer le projet

Depuis le dossier du projet :

```bash
cd /Users/Julien_CANTAU/ecole/webscraping/hockey_project
. .venv/bin/activate
```

Lancer le spider Hockey :

```bash
scrapy crawl hockey
```

Avec moins de logs :

```bash
scrapy crawl hockey -s LOG_LEVEL=WARNING
```

Exporter en CSV :

```bash
scrapy crawl hockey -O hockey.csv -s LOG_LEVEL=WARNING
```

Lancer le bonus Oscars :

```bash
scrapy crawl oscars
```

Verifier la base :

```bash
sqlite3 hockey.db 'select count(*) from hockey_stats;'
sqlite3 hockey.db 'select count(*) from oscar_films;'
```

Afficher quelques lignes :

```bash
sqlite3 -header -column hockey.db \
'select team, year, wins, losses, win_pct from hockey_stats limit 10;'
```

## 10. Resultats obtenus

Hockey :

- 582 lignes collectees.
- Donnees stockees dans `hockey.db`.
- Table `hockey_stats`.
- Relance possible sans doublons grace a `UNIQUE(team, year)` et `INSERT OR IGNORE`.

Oscars :

- 87 films collectes.
- Donnees stockees dans `oscar_films`.
- Donnees recuperees via l'API AJAX cachee.

## 11. Limites et suites

Limites :

- Le spider Hockey depend des classes CSS du site, comme `td.name`, `td.year` ou `td.wins`.
- Si la structure HTML change, il faudra adapter les selecteurs.
- Le filtre saison est applique dans le spider, pas directement par le formulaire du site.
- Il n'y a pas encore de scheduler automatique.

Suites possibles :

- Ajouter un cron pour relancer la collecte chaque nuit.
- Ajouter des logs indiquant combien de lignes sont inserees ou ignorees.
- Ajouter des exports CSV automatiques.
- Ajouter des requetes SQL d'analyse, par exemple les meilleures equipes par saison.
- Ajouter une interface simple pour consulter les resultats.
