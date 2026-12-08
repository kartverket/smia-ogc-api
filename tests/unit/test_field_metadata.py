"""Tester for feltmetadata, skjemaendepunkt, queryables og OpenAPI."""

import copy
import importlib
from pathlib import Path

import pytest
import yaml
from pygeoapi.config import validate_config
from pygeoapi.openapi import get_oas_30, validate_openapi_document
from pygeoapi.provider.base import BaseProvider
from pygeoapi.provider.sql import PostgreSQLProvider
from pygeoapi.util import yaml_load

from deploy.openapi import add_styles_paths
from processes.utils.boplikt_db import Column
from processes.utils.boplikt_metadata import (
    BOPLIKTOMRAADE_FIELD_METADATA,
    BOPLIKTSJEKK_OUTPUT,
)
from providers.postgresql import DescribedPostgreSQLProvider

PROJECT_ROOT = Path(__file__).parents[2]

PROD_LIKE_FIELDS: dict[str, dict] = {
    "lokalId": {"type": "string", "format": None},
    "kommunenavn": {"type": "object", "format": None},
    "kommunenummer": {"type": "string", "format": None},
    "forskriftsreferanse": {"type": "string", "format": None},
    "ikrafttredelse": {"type": "string", "format": "date-time"},
    "opphevelse": {"type": "string", "format": "date-time"},
    "oppdateringsdato": {"type": "string", "format": "date-time"},
    "malemetode": {"type": "string", "format": None},
    "gjelderKunDelAvKommunen": {"type": "boolean", "format": None},
    "gjelderForBruktSomHelarsbolig": {"type": "boolean", "format": None},
    "gjelderForBoligIkkeTattIBruk": {"type": "boolean", "format": None},
    "gjelderForUbebygdBoligtomt": {"type": "boolean", "format": None},
    "harUnntakFraSlektskapsunntak": {"type": "boolean", "format": None},
    "andreLokaleAvgrensninger": {"type": "string", "format": None},
    "harUsikkerAvgrensning": {"type": "boolean", "format": None},
}


@pytest.fixture
def stub_postgres_provider(monkeypatch):
    def _apply(extra_fields: dict[str, dict] | None = None):
        def fake_pg_init(self, provider_def):
            BaseProvider.__init__(self, provider_def)
            self.table = provider_def["table"]
            self._fields = copy.deepcopy(PROD_LIKE_FIELDS)
            if extra_fields:
                self._fields.update(copy.deepcopy(extra_fields))
            self.get_fields()

        monkeypatch.setattr(PostgreSQLProvider, "__init__", fake_pg_init)
        monkeypatch.setattr(PostgreSQLProvider, "get_fields", lambda self: self._fields)

    _apply()
    return _apply


@pytest.fixture
def schema_client(monkeypatch, tmp_path, stub_postgres_provider):
    openapi_path = tmp_path / "openapi.yml"
    openapi_path.write_text("{}", encoding="utf-8")

    monkeypatch.chdir(PROJECT_ROOT)
    monkeypatch.setenv("PYGEOAPI_CONFIG", str(PROJECT_ROOT / "pygeoapi-config.yml"))
    monkeypatch.setenv("PYGEOAPI_OPENAPI", str(openapi_path))
    monkeypatch.setenv("PYGEOAPI_URL", "http://localhost:5000")
    monkeypatch.setenv("INNDELINGER_DB_HOST", "localhost")
    monkeypatch.setenv("INNDELINGER_DB_USER", "test")
    monkeypatch.setenv("INNDELINGER_DB_PASSWORD", "test")
    monkeypatch.setenv("OGC_API_KEY", "testkey")
    monkeypatch.setenv("PROMETHEUS_MULTIPROC_DIR", str(tmp_path))

    wsgi = importlib.import_module("deploy.wsgi")
    return wsgi.app.test_client()


def test_alle_konfigurerte_felter_har_tittel_og_beskrivelse():
    config = yaml.safe_load(
        (PROJECT_ROOT / "pygeoapi-config.yml").read_text(encoding="utf-8")
    )
    properties = config["resources"]["bopliktomraade"]["providers"][0]["properties"]

    for prop in properties:
        meta = BOPLIKTOMRAADE_FIELD_METADATA.get(prop)
        assert meta is not None, f"Mangler feltmetadata for {prop}"
        assert meta.get("title"), f"Mangler title for {prop}"
        assert meta.get("description"), f"Mangler description for {prop}"


def test_materielle_vilkaar_deler_beskrivelse_med_bopliktsjekk():
    prosess_felter = BOPLIKTSJEKK_OUTPUT["resultat"]["schema"]["properties"]
    delte_kolonner = [
        Column.GJELDER_FOR_BRUKT_SOM_HELARSBOLIG.value,
        Column.GJELDER_FOR_BOLIG_IKKE_TATT_I_BRUK.value,
        Column.GJELDER_FOR_UBEBYGD_BOLIGTOMT.value,
        Column.HAR_UNNTAK_FRA_SLEKTSKAPSUNNTAK.value,
        Column.ANDRE_LOKALE_AVGRENSNINGER.value,
    ]

    for kolonne in delte_kolonner:
        assert (
            prosess_felter[kolonne]["description"]
            == BOPLIKTOMRAADE_FIELD_METADATA[kolonne]["description"]
        )


def test_provider_beriker_kjente_felter_uten_aa_mutere_metadata(monkeypatch):
    reflekterte_felter = {
        "lokalId": {"type": "string", "format": None},
        "ikrafttredelse": {"type": "string", "format": "date-time"},
        "ukjentKolonne": {"type": "integer", "format": None},
    }
    original_metadata = copy.deepcopy(BOPLIKTOMRAADE_FIELD_METADATA)

    monkeypatch.setattr(
        PostgreSQLProvider, "get_fields", lambda self: reflekterte_felter
    )

    provider = DescribedPostgreSQLProvider.__new__(DescribedPostgreSQLProvider)
    provider.table = "bopliktomraade"

    felter_foerste = provider.get_fields()
    felter_andre = provider.get_fields()

    assert felter_foerste == felter_andre
    assert felter_foerste["lokalId"] == {
        "type": "string",
        "format": None,
        "title": BOPLIKTOMRAADE_FIELD_METADATA["lokalId"]["title"],
        "description": BOPLIKTOMRAADE_FIELD_METADATA["lokalId"]["description"],
    }
    assert felter_foerste["ikrafttredelse"]["format"] == "date-time"
    assert (
        felter_foerste["ikrafttredelse"]["description"]
        == BOPLIKTOMRAADE_FIELD_METADATA["ikrafttredelse"]["description"]
    )
    assert felter_foerste["ukjentKolonne"] == {"type": "integer", "format": None}
    assert BOPLIKTOMRAADE_FIELD_METADATA == original_metadata


def test_provider_config_knytter_bopliktomraade_til_metadata(
    stub_postgres_provider,
):
    config = yaml.safe_load(
        (PROJECT_ROOT / "pygeoapi-config.yml").read_text(encoding="utf-8")
    )
    provider_def = config["resources"]["bopliktomraade"]["providers"][0]

    provider = DescribedPostgreSQLProvider(provider_def)

    assert provider.table == "bopliktomraade"
    assert provider.get_fields()["lokalId"]["title"] == "Lokal ID"


def test_provider_lar_ukjent_tabell_vaere_uroert(monkeypatch):
    reflekterte_felter = {"lokalId": {"type": "string", "format": None}}
    monkeypatch.setattr(
        PostgreSQLProvider, "get_fields", lambda self: reflekterte_felter
    )

    provider = DescribedPostgreSQLProvider.__new__(DescribedPostgreSQLProvider)
    provider.table = "annen_tabell"

    assert provider.get_fields() == {"lokalId": {"type": "string", "format": None}}


def test_schema_json_inneholder_alle_publiserte_felter_og_beskrivelser(schema_client):
    config = yaml.safe_load(
        (PROJECT_ROOT / "pygeoapi-config.yml").read_text(encoding="utf-8")
    )
    publiserte = config["resources"]["bopliktomraade"]["providers"][0]["properties"]

    response = schema_client.get(
        "/v1/collections/bopliktomraade/schema?f=json",
        headers={"X-API-Key": "testkey"},
    )

    assert response.status_code == 200
    assert response.mimetype == "application/schema+json"
    props = response.json["properties"]

    assert set(props) == {"geometry", *publiserte}
    assert "harUsikkerAvgrensning" not in props
    assert props["geometry"] == {
        "format": "geometry-any",
        "x-ogc-role": "primary-geometry",
    }
    assert props["lokalId"]["x-ogc-role"] == "id"
    assert props["ikrafttredelse"]["format"] == "date-time"
    for prop in publiserte:
        assert props[prop]["title"] == BOPLIKTOMRAADE_FIELD_METADATA[prop]["title"]
        assert (
            props[prop]["description"]
            == BOPLIKTOMRAADE_FIELD_METADATA[prop]["description"]
        )


def test_schema_html_skjuler_tomme_kolonner_og_viser_geometri_som_kode(schema_client):
    response = schema_client.get(
        "/v1/collections/bopliktomraade/schema?f=html",
        headers={"X-API-Key": "testkey"},
    )

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "<th>Name</th>" in html
    assert "<th>Title</th>" in html
    assert "<th>Description</th>" in html
    assert "<th>Type</th>" in html
    assert "<th>Units</th>" not in html
    assert "<th>Values</th>" not in html
    assert "<code>geometry-any</code>" in html
    assert '<a href="">' not in html
    assert BOPLIKTOMRAADE_FIELD_METADATA["forskriftsreferanse"]["title"] in html
    assert BOPLIKTOMRAADE_FIELD_METADATA["forskriftsreferanse"]["description"] in html
    assert (
        BOPLIKTOMRAADE_FIELD_METADATA["gjelderForBruktSomHelarsbolig"]["description"]
        in html
    )


def test_schema_html_viser_units_og_values_naar_de_finnes(
    schema_client, stub_postgres_provider
):
    stub_postgres_provider(
        extra_fields={
            "malemetode": {
                "type": "string",
                "format": None,
                "x-ogc-unit": "m",
                "enum": ["fastsatt"],
            }
        }
    )

    response = schema_client.get(
        "/v1/collections/bopliktomraade/schema?f=html",
        headers={"X-API-Key": "testkey"},
    )

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "<th>Units</th>" in html
    assert "<th>Values</th>" in html
    assert "<td>m</td>" in html
    assert "<li><i>fastsatt</i></li>" in html


def test_queryables_paavirkes_ikke_og_lekker_ikke_skjult_kolonne(schema_client):
    response = schema_client.get(
        "/v1/collections/bopliktomraade/queryables?f=json",
        headers={"X-API-Key": "testkey"},
    )

    assert response.status_code == 200
    assert response.mimetype == "application/schema+json"
    props = response.json["properties"]
    assert "harUsikkerAvgrensning" not in props
    assert props["lokalId"]["title"] == "lokalId"
    assert props["lokalId"]["x-ogc-role"] == "id"
    assert "description" not in props["lokalId"]


def test_collection_metadata_har_oppdatert_beskrivelse_og_lenker(schema_client):
    response = schema_client.get(
        "/v1/collections/bopliktomraade?f=json",
        headers={"X-API-Key": "testkey"},
    )

    assert response.status_code == 200
    body = response.json
    assert "konsesjonsloven § 7" in body["description"]
    rels = {link["rel"] for link in body["links"]}
    assert "http://www.opengis.net/def/rel/ogc/1.0/styles" in rels
    assert "http://www.opengis.net/def/rel/ogc/1.0/schema" in rels
    assert "http://www.opengis.net/def/rel/ogc/1.0/queryables" in rels
    assert "items" in rels


def test_konfigurasjon_og_openapi_er_gyldige_og_har_feltbeskrivelser(
    monkeypatch, stub_postgres_provider
):
    monkeypatch.setenv("INNDELINGER_DB_HOST", "localhost")
    monkeypatch.setenv("INNDELINGER_DB_USER", "test")
    monkeypatch.setenv("INNDELINGER_DB_PASSWORD", "test")
    monkeypatch.setenv("PYGEOAPI_URL", "http://localhost:5000")

    with (PROJECT_ROOT / "pygeoapi-config.yml").open(encoding="utf-8") as fh:
        cfg = yaml_load(fh)

    assert validate_config(cfg) is True

    spec = get_oas_30(cfg, fail_on_invalid_collection=True)
    add_styles_paths(spec, cfg)
    assert validate_openapi_document(spec) is True

    params = {
        param["name"]: param
        for param in spec["paths"]["/collections/bopliktomraade/items"]["get"][
            "parameters"
        ]
        if "name" in param
    }
    assert (
        params["forskriftsreferanse"]["schema"]["description"]
        == BOPLIKTOMRAADE_FIELD_METADATA["forskriftsreferanse"]["description"]
    )
    assert (
        params["gjelderForBruktSomHelarsbolig"]["schema"]["title"]
        == BOPLIKTOMRAADE_FIELD_METADATA["gjelderForBruktSomHelarsbolig"]["title"]
    )
    assert "harUsikkerAvgrensning" not in params
