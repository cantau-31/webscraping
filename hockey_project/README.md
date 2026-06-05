# M203 - Projet final - Sujet 2

Collecte industrielle d'un palmares sportif  
IPSSI - Formation Data & IA - Module Web Scraping

```bash
git clone https://github.com/cantau-31/webscraping.git
```

Groupe : Steven, Julien, Redouane  
Cible : `scrapethissite.com/pages/forms/` (Hockey Teams NHL)  
Bonus : `scrapethissite.com/pages/ajax-javascript/` (Oscars AJAX)

## Sommaire

1. Resultat de la recon
2. Regime choisi et justification
3. Pourquoi Scrapy et pas autre chose
4. Architecture du projet
5. Resilience : politesse, retries, idempotence
6. Lecture du robots.txt
7. Remarque RGPD
8. Alternatives ecartees
9. Lancer le projet
10. Resultats obtenus
11. Limites connues et suites

## 1. Resultat de la recon

Avant d'ecrire une ligne de code, on a analyse la cible avec les outils suivants.

DevTools -> Network :

- Sur la page Hockey, aucune requete XHR ou Fetch ne contient les donnees du palmares.
- Les donnees arrivent directement dans le HTML rendu cote serveur.
- Il n'y a donc pas d'API cachee exploitable sur cette cible principale.

View-source :

- Le code source contient directement les lignes `<tr class="team">`.
- Chaque ligne contient les champs utiles : equipe, annee, victoires, defaites, defaites en prolongation, pourcentage de victoire, buts marques, buts encaisses et difference de buts.
- Aucun navigateur headless n'est necessaire pour obtenir ces donnees.

Pagination :

- La pagination fonctionne avec le parametre GET `page_num`.
- Par defaut, le site affiche environ 24 pages de 25 resultats.
- Le spider utilise `per_page=100` par defaut pour reduire le nombre de pages a parcourir : 6 pages de donnees suffisent pour recuperer les 582 lignes.

Formulaire de filtre :

- Le formulaire public filtre les equipes via le parametre GET `q`.
- Exemple : `?q=Bruins`.
- La saison n'est pas exposee comme filtre serveur sur cette page ; l'option `season` du spider applique donc un filtre cote spider apres lecture des lignes.

Bonus Oscars :

- La page Oscars est differente : les donnees sont chargees en AJAX.
- L'endpoint cache observe est de la forme :

```text
/pages/ajax-javascript/?ajax=true&year=2015
```

## 2. Regime choisi et justification

Regime retenu pour Hockey : scraping HTML statique avec Scrapy et selecteurs CSS.

Pourquoi pas l'API cachee sur Hockey ?

- Le barreau API cachee consiste a intercepter une requete XHR/Fetch et a appeler directement un endpoint JSON.
- Sur la cible Hockey, la recon n'a revele aucune requete de ce type.
- Les donnees sont deja presentes dans le HTML.
- Ce regime n'est donc pas disponible pour la cible principale.

Pourquoi pas Playwright ou Selenium ?

- Playwright et Selenium pilotent un vrai navigateur pour executer le JavaScript.
- Ici, le JavaScript n'est pas necessaire pour recuperer les donnees Hockey.
- Utiliser un navigateur headless aurait ete plus lent, plus lourd et moins pertinent pour cette cible.

Cas bonus Oscars :

- Sur la cible Oscars, le barreau API cachee est disponible.
- Le spider `oscars.py` appelle directement l'endpoint AJAX et parse la reponse JSON avec `response.json()`.

## 3. Pourquoi Scrapy et pas requests + BeautifulSoup ?

Scrapy est justifie par deux criteres vus en formation : volume et production.

Volume :

- Le jeu Hockey contient 582 lignes.
- La cible est paginee.
- Scrapy gere proprement l'enchainement des pages et la file de requetes.

Production :

- Le projet doit etre relancable sans doublon.
- Scrapy fournit un systeme de pipelines pour separer la collecte du stockage.
- Le spider extrait les donnees ; la pipeline gere la base SQLite et l'idempotence.

Politesse et robustesse :

- Les retries, le delai entre requetes, le User-Agent et AutoThrottle sont centralises dans `settings.py`.
- Cela evite d'eparpiller la logique technique dans le spider.

## 4. Architecture du projet

```text
hockey_project/
  scrapy.cfg
  requirements.txt
  README.md
  data/
    palmares.sqlite
  hockey_project/
    spiders/
      hockey.py       -> spider principal Hockey
      oscars.py       -> spider bonus AJAX Oscars
    items.py          -> definition des items Scrapy
    pipelines.py      -> stockage SQLite, normalisation, idempotence
    settings.py       -> politesse, retries, AutoThrottle, pipeline activee
    middlewares.py    -> fichier genere par Scrapy
    __init__.py
```

Spider `hockey.py` :

- Demarre sur `/pages/forms/?page_num=1&per_page=100`.
- Suit les liens numeriques de pagination.
- Extrait les donnees avec des selecteurs CSS.
- Accepte des arguments optionnels : `team`, `season`, `per_page`.

Spider `oscars.py` :

- Appelle directement l'API AJAX cachee.
- Parcourt les annees `2010-2015` par defaut.
- Parse la reponse JSON.

Pipeline `pipelines.py` :

- Cree les tables SQLite si elles n'existent pas.
- Convertit les champs numeriques.
- Ajoute des champs normalises comme `team_slug`.
- Ajoute des champs enrichis comme `win_pct_band` et `goal_diff_status`.
- Utilise un `UPSERT` pour eviter les doublons et mettre a jour les lignes existantes.

## 5. Resilience

Politesse :

```python
ROBOTSTXT_OBEY = True
CONCURRENT_REQUESTS_PER_DOMAIN = 1
DOWNLOAD_DELAY = 0.75
AUTOTHROTTLE_ENABLED = True
USER_AGENT = "hockey_project/1.0 ..."
```

Retries sur erreurs transitoires :

```python
RETRY_ENABLED = True
RETRY_TIMES = 4
RETRY_HTTP_CODES = [408, 429, 500, 502, 503, 504, 522, 524]
DOWNLOAD_TIMEOUT = 30
```

Idempotence :

- La table `hockey_standings` possede une cle unique stable : `record_key`.
- Pour Hockey, cette cle est basee sur l'equipe et l'annee.
- La table garde aussi une contrainte unique sur `(team, year)`.
- En cas de relance, SQLite n'ajoute pas de doublon : il met a jour la ligne existante avec `ON CONFLICT(record_key) DO UPDATE`.

Exemple de verification :

```bash
sqlite3 data/palmares.sqlite 'select count(*), count(distinct record_key) from hockey_standings;'
```

Resultat attendu :

```text
582|582
```

## 6. Lecture du robots.txt

URL verifiee :

```text
https://www.scrapethissite.com/robots.txt
```

Analyse :

- Les sections interdites sont `/lessons/` et `/faq/`.
- La cible `/pages/` est autorisee.
- Scrapy respecte ce fichier automatiquement grace a `ROBOTSTXT_OBEY = True`.

Confirmation visible dans les logs :

```text
robotstxt/request_count: 1
robotstxt/response_status_count/200: 1
```

## 7. Remarque RGPD

Les donnees collectees sont des statistiques sportives historiques publiques.

Elles ne contiennent pas de donnees personnelles au sens du RGPD :

- pas de nom de personne physique ;
- pas d'email ;
- pas de coordonnees ;
- pas d'identifiant personnel.

Le site `scrapethissite.com` est un bac a sable pedagogique concu pour apprendre le web scraping.

Dans un contexte reel, si des donnees personnelles etaient collectees, il faudrait faire une analyse RGPD complete : base legale, duree de conservation, droit d'opposition, droit d'effacement et minimisation des donnees.

## 8. Alternatives ecartees

Playwright :

- Ecarte pour Hockey car la page est statique.
- Le HTML contient deja toutes les donnees.
- Un navigateur headless aurait ajoute de la lenteur et de la complexite.

Selenium :

- Meme raison que Playwright.
- Moins adapte ici qu'un crawler Scrapy simple et robuste.

Requests + BeautifulSoup :

- Possible pour un petit script de demonstration.
- Moins adapte pour un projet relancable avec retries, pipelines, idempotence et configuration centralisee.

Export CSV uniquement :

- Utile pour lire les resultats.
- Insuffisant comme stockage principal pour une execution nocturne relancable.
- La base SQLite permet de garantir l'unicite et de requeter les donnees.

API cachee sur Hockey :

- Non disponible sur la cible principale.
- Disponible et exploitee sur le bonus Oscars.

## 9. Lancer le projet

Installation :

```bash
cd /Users/Julien_CANTAU/ecole/webscraping/hockey_project
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

Collecte Hockey complete :

```bash
scrapy crawl hockey
```

Collecte Hockey avec moins de logs :

```bash
scrapy crawl hockey -s LOG_LEVEL=WARNING
```

Exporter en CSV :

```bash
scrapy crawl hockey -O hockey.csv -s LOG_LEVEL=WARNING
```

Filtres utiles :

```bash
scrapy crawl hockey -a team=Bruins
scrapy crawl hockey -a season=1995
scrapy crawl hockey -a team=Bruins -a season=1995
scrapy crawl hockey -a per_page=25
```

Bonus Oscars AJAX :

```bash
scrapy crawl oscars
scrapy crawl oscars -a years=2012-2015
scrapy crawl oscars -a years=2010,2012,2015
```

Verifier la base :

```bash
sqlite3 data/palmares.sqlite 'select count(*) from hockey_standings;'
sqlite3 data/palmares.sqlite 'select count(*) from oscar_films;'
```

Afficher quelques lignes :

```bash
sqlite3 -header -column data/palmares.sqlite \
'select team, year, wins, losses, win_pct from hockey_standings limit 10;'
```

## 10. Resultats obtenus

Hockey :

- Items collectes : 582
- Pages de donnees visitees avec `per_page=100` : 6
- Statuts HTTP : 200
- Base de donnees : SQLite
- Table : `hockey_standings`
- Idempotence validee : `582` lignes et `582` `record_key` distincts apres relance.

Oscars AJAX :

- Items collectes : 87
- Annees parcourues par defaut : 2010 a 2015
- Table : `oscar_films`
- Donnees recuperees via endpoint JSON cache.

## 11. Limites connues et suites

Limites actuelles :

- Le spider Hockey depend des classes CSS du site, comme `td.name`, `td.year`, `td.wins`.
- Si le site change sa structure HTML, les selecteurs devront etre adaptes.
- Le filtre saison n'est pas un filtre serveur sur le site Hockey ; il est applique cote spider.
- Il n'y a pas encore de scheduler automatique.
- Il n'y a pas encore de dashboard de visualisation.

Suites possibles :

- Ajouter un cron pour relancer le spider chaque nuit.
- Ajouter des logs metier indiquant le nombre de lignes creees et mises a jour.
- Ajouter des exports automatiques CSV.
- Ajouter des requetes SQL d'analyse : meilleures equipes par saison, plus gros ecarts de buts, evolution d'une equipe.
- Ajouter une interface simple pour consulter les donnees.
- Ajouter un monitoring avec alerte en cas d'echec de collecte.

---

Formation IPSSI - M203 - Projet Final MIA 27.3  
Groupe : Steven, Julien, Redouane
