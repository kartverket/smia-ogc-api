# Administrative inndelinger OGC API

OGC API for Administrative inndelinger bygd med [pygeoapi](https://pygeoapi.io/). Tjenesten deler
data fra Kartverket som OGC API Features og tilbyr en OGC API Process for bopliktsjekk som sjekker
om en eiendom ligger innenfor et bopliktområde.

## Oppsett

### Forutsetninger

- [uv](https://docs.astral.sh/uv/) (Python 3.12, styres av `.python-version`)
- Docker med Compose
- Bruker til dockerhub (for å hente Docker Hardened Image i prod-bygget)

### Virtuelt miljø (venv)

For å sette opp et lokalt virtuelt miljø for bruk i f.eks. Neovim eller VS Code:

```bash
uv sync
```

Dette oppretter en `.venv`-mappe og installerer alle avhengigheter.

#### Manuell aktivering

Hvis du ønsker å aktivere miljøet manuelt i terminalen:

```bash
source .venv/bin/activate
```

## Lokal kjøring

Appen kjøres med samme image som i prod (`deploy/Dockerfile`), mot en PostGIS-database som fylles
med mockdata fra `dev/init-db.sql`. Alt er definert i `compose.yaml`:

```bash
docker compose up --build
```

Dette starter to tjenester:

| Tjeneste | Adresse                 | Beskrivelse                   |
| -------- | ----------------------- | ----------------------------- |
| `api`    | <http://localhost:5000> | OGC API (pygeoapi + gunicorn) |
| `db`     | `localhost:5432`        | PostGIS med mockdata          |

Prometheus-metrikker er tilgjengelig på <http://localhost:8181>.

Som på SKIP kjører `api` med skrivebeskyttet rotfilsystem, og bare `/tmp` er skrivbar. Skriver
appen til andre steder, feiler det derfor lokalt og ikke først i prod.

Databasen og API-et er forhåndskonfigurert med brukeren `inndelinger`. API-nøkkel er deaktivert
lokalt, slik at endepunktene kan åpnes direkte i nettleseren.

### Live reload under utvikling

Bruk `--watch` for å bygge api-tjenesten om automatisk når du endrer kode. Compose ser etter
endringer i `processes/`, `providers/`, `templates/`, `pygeoapi-config.yml`, `deploy/`,
`pyproject.toml` og `uv.lock`:

```bash
docker compose up --build --watch
```

## Konfigurasjon

All konfigurasjon ligger i `pygeoapi-config.yml`. Her defineres:

- Databasetilkobling (PostgreSQL/PostGIS)
- Hvilke collections som serveres
- Koordinatsystem (EPSG:25833 / UTM33)

Data lagres og serveres i EPSG:25833 (EUREF89 UTM sone 33) uten transformasjon.

`DB_CONNECT_TIMEOUT` styrer tidsgrensen for å opprette en databasetilkobling (sekunder per adresse,
standard 5).

### Versjonering

Versjonen av APIet settes i `server.api_rules.api_version` i `pygeoapi-config.yml`. Den havner i
generert OpenAPI som `info.version` og vises i Swagger. Vi bruker SemVer:

- **PATCH/MINOR:** bakoverkompatible endringer, som nye endepunkter, nye felt i responsen eller nye
  valgfrie parametere.
- **MAJOR:** brekkende endringer, som å fjerne eller endre endepunkter, felt eller parametere.

URL-prefikset er fast `/v1` (`url_prefix: "v1"`) og følger ikke `api_version`. Ikke gjør det
dynamisk: en ny MAJOR skal ikke endre URL-en. Vi har ikke planer om en `/v2`.

Brekkende endringer går slik:

1. Marker endepunktet eller feltet som utfaset (deprecated) og varsle på status.kartverket.no med
   minst 3 måneder forvarsel.
2. Fjern det etter varslingsperioden, og øk `api_version` til neste MAJOR i samme PR.
3. Oppdater [ekstern dokumentasjon](https://github.com/kartverket/api-dokumentasjon) ved lansering.

### Stiler

Samlingen `bopliktomraade` publiserer en standardstil etter OGC API - Styles:

- `GET /v1/collections/bopliktomraade/styles` lister tilgjengelige stiler og angir standardstil.
- `GET /v1/collections/bopliktomraade/styles/bopliktomraade-default?f=mbs` returnerer stilen som Mapbox Style JSON.

Endepunktene krever API-nøkkel på samme måte som samlingens øvrige endepunkter. Stilen bruker
GeoJSON fra samlingens `/items`-endepunkt og er derfor begrenset av `server.limits.max_items`.

## Matrikkel token-auth

Vi bruker enkel token autentisering mot Matrikkelen, der token hentes med brukernavn og passord.
Flyten er:

- Hent token_endpoint fra well-known URL
- Hent access token med brukernavn og passord
- Send SOAP-kall med Authorization: Bearer access_token
- Når access token utløper: prøv refresh token
- Hvis refresh feiler/er utløpt: nytt password grant
- Ved 401: invalider token og prøv samme kall én gang på nytt

Miljøvariabler:

- `MATRIKKELEN_USERNAME`
- `MATRIKKELEN_PASSWORD`
- `MATRIKKELEN_WELLKNOWN_URL`
- `MATRIKKEL_WSDL_URL`

Passord roteres årlig. Når passord byttes i Matrikkelen må secret oppdateres og pods restartes
raskt, ellers vil bopliktsjekk-kall mot Matrikkel feile midlertidig.

## Bygg og deploy

Produksjonsimagen bygges fra `deploy/Dockerfile` med et uv multi-steg-bygg, slik at **både lokalt og
deploy bruker samme `uv.lock` som kilde**.

Runtime-imagen er ett [Docker Hardened Image](https://docs.docker.com/dhi/)

```bash
docker build -f deploy/Dockerfile -t smia-ogc-api:test .
```

Ved oppstart genererer `deploy/start.py` OpenAPI-spesifikasjonen mot databasen (krever at databasen
er tilgjengelig) og starter gunicorn.

## Testing

Prosjektet bruker [pytest](https://docs.pytest.org/). Testene ligger i `tests/`. Enhetstester i
`tests/unit/` og integrasjonstester i `tests/integration/`.

```bash
uv run pytest -m "not integration"                                    # kun enhetstester
uv run pytest                                                         # alle tester
uv run pytest --cov=processes --cov=deploy --cov-report=term-missing  # med coverage
```

Integrasjonstestene starter en `postgis`-container med
[testcontainers](https://testcontainers-python.readthedocs.io/).

Testene kjøres i CI på hver pull request og ved merge til `main`, se `.github/workflows/test.yml`.
Coverage rapporteres i CI-loggen, men ingen terskel feiler bygget.

## Linting og formatering

Prosjektet bruker [Ruff](https://docs.astral.sh/ruff/) for linting og formatering.

```bash
uv run ruff check     # lint
uv run ruff format    # formater
```

For VS Code-brukere finnes det ferdig oppsett i `.vscode/settings.json` som formaterer og fikser
imports ved lagring. Bruker du en annen editor, se
[Ruff editor-integrasjoner](https://docs.astral.sh/ruff/editors/).

## Monitorering

Prometheus eksponerer `matrikkel_request_duration_seconds` for SOAP-kall per `outcome`
(`ok`, `not_found`, `fault`, `error`), `matrikkel_token_requests_total` per `grant`
(`password`, `refresh_token`) og `outcome` (`ok`, `error`), og
`bopliktsjekk_result_total` per fullført resultat (`JA`, `NEI`, `DELVIS`).
Klientoppsett som feiler telles som `error` i kallmetrikken; en matrikkelenhet
som ikke finnes telles som `not_found`, ikke som feil hos Matrikkelen.
Alle seriene finnes fra oppstart med verdien 0.

JSON-loggene har feltene `level` og `logger`. Access-loggen bruker `ERROR`
for HTTP 5xx og `INFO` ellers. En 5xx kan også gi en egen ERROR-linje fra
applikasjonen; filtrer på `logger` når du teller feillinjer.

Det finnes et dashboard i Grafana for dette APIet. Gå til
[Smia: Matrikkeltjenester](https://monitoring.kartverket.cloud/d/ad6ed173-cb04-48ee-add2-6b3d5538fdec/smia3a-matrikkeltjenester?orgId=1&from=now-1h&to=now&timezone=browser&var-prometheus=P3C08CCCD0A204B5D&var-tjeneste=smia-ogc-api&var-loki=PC49BB3D5AB252A94&var-loglevel=INFO&var-loglevel=WARN&var-loglevel=ERROR&var-namespace=smia-tjenester-main)
i Grafana, og velg smia-ogc-api under "tjeneste". Husk å justere om du skal se prod eller dev
aktivitet.

Det finnes også er dashboard for databasene denne applikasjonen bruker i de forskjellige miljøene.
Gå til
[denne lenken](https://rin-ap1450.statkart.no/d/kommuneinfoapi_pg_details/postgresql-details?orgId=1)
for å se dashboardet. Logg in med Microsoft-bruker.

Det er satt opp syntetisk overvåking for API-et. Se
[dashboardet her](https://monitoring.kartverket.cloud/d/olb644d/oppetid-syntetisk-overvaking?var-interval=$__auto&orgId=1&from=now-30d&to=now&timezone=browser&var-metrics=P0A5FFD43F759AAC7&var-deployment_environment_name=prod&var-team=smia&var-env=$__all&var-job=http_2xx_get_10s&var-instance=https:%2F%2Finndelinger.api.kartverket.no%2Fhealth&var-_instances_all=$__all&var-slo=0.99).
