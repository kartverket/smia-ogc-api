CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS inndelinger;

-- Mockdata for local development and tests; values are not production data.
CREATE TABLE inndelinger.bopliktomraade (
    "lokalId"                          text PRIMARY KEY,
    kommunenavn                      jsonb,
    kommunenummer                    text NOT NULL,
    forskriftsreferanse              text,
    ikrafttredelse                   timestamp,
    opphevelse                       timestamp,
    oppdateringsdato                 timestamp,
    malemetode                       text,
    "gjelderKunDelAvKommunen"        boolean NOT NULL,
    "gjelderForBruktSomHelarsbolig"  boolean,
    "gjelderForBoligIkkeTattIBruk"   boolean,
    "gjelderForUbebygdBoligtomt"     boolean,
    "harUnntakFraSlektskapsunntak"   boolean,
    "andreLokaleAvgrensninger"       text,
    "harUsikkerAvgrensning"          boolean,
    omrade                           geometry(MultiPolygon, 25833) NOT NULL
);

CREATE INDEX bopliktomraade_omrade_gix
    ON inndelinger.bopliktomraade USING gist (omrade);

CREATE INDEX bopliktomraade_kommunenummer_idx
    ON inndelinger.bopliktomraade (kommunenummer);

INSERT INTO inndelinger.bopliktomraade (
    "lokalId",
    kommunenavn,
    kommunenummer,
    forskriftsreferanse,
    ikrafttredelse,
    opphevelse,
    oppdateringsdato,
    malemetode,
    "gjelderKunDelAvKommunen",
    "gjelderForBruktSomHelarsbolig",
    "gjelderForBoligIkkeTattIBruk",
    "gjelderForUbebygdBoligtomt",
    "harUnntakFraSlektskapsunntak",
    "andreLokaleAvgrensninger",
    "harUsikkerAvgrensning",
    omrade
) VALUES (
    '00000000-0000-0000-0000-000000000001',
    '[{"navn": "Bergen", "spraak": "nor", "rekkefolge": 0}]'::jsonb,
    '4601',
    'https://lovdata.no/dokument/LF/forskrift/2001-01-01-1',
    '2020-01-01T00:00:00',
    NULL,
    '2026-01-15T02:00:00',
    '',
    true, true, true, false, true, NULL, false,
    ST_Multi(ST_GeomFromText(
        'POLYGON((68900 6627300, 69100 6627300, 69100 6627400, 68900 6627400, 68900 6627300))',
        25833))
);

INSERT INTO inndelinger.bopliktomraade (
    "lokalId",
    kommunenavn,
    kommunenummer,
    forskriftsreferanse,
    ikrafttredelse,
    opphevelse,
    oppdateringsdato,
    malemetode,
    "gjelderKunDelAvKommunen",
    "gjelderForBruktSomHelarsbolig",
    "gjelderForBoligIkkeTattIBruk",
    "gjelderForUbebygdBoligtomt",
    "harUnntakFraSlektskapsunntak",
    "andreLokaleAvgrensninger",
    "harUsikkerAvgrensning",
    omrade
) VALUES (
    '00000000-0000-0000-0000-000000000002',
    '[{"navn": "Bergen", "spraak": "nor", "rekkefolge": 0}]'::jsonb,
    '4601',
    'https://lovdata.no/dokument/LF/forskrift/2001-01-01-2',
    '2021-06-01T00:00:00',
    NULL,
    '2026-01-15T02:00:00',
    '',
    true, true, true, false, true, NULL, false,
    ST_Multi(ST_GeomFromText(
        'POLYGON((69400 6627300, 69600 6627300, 69600 6627400, 69400 6627400, 69400 6627300))',
        25833))
);


-- Full boplikt for hele kommunen
INSERT INTO inndelinger.bopliktomraade (
    "lokalId",
    kommunenavn,
    kommunenummer,
    forskriftsreferanse,
    ikrafttredelse,
    opphevelse,
    oppdateringsdato,
    malemetode,
    "gjelderKunDelAvKommunen",
    "gjelderForBruktSomHelarsbolig",
    "gjelderForBoligIkkeTattIBruk",
    "gjelderForUbebygdBoligtomt",
    "harUnntakFraSlektskapsunntak",
    "andreLokaleAvgrensninger",
    "harUsikkerAvgrensning",
    omrade
) VALUES (
    '00000000-0000-0000-0000-000000000003',
    '[{"navn": "Oslo", "spraak": "nor", "rekkefolge": 0}]'::jsonb,
    '0301',
    'https://lovdata.no/dokument/LF/forskrift/2002-01-01-3',
    '2019-01-01T00:00:00',
    NULL,
    '2026-01-15T02:00:00',
    '',
    false, true, true, true, false, NULL, false,
    ST_Multi(ST_GeomFromText(
        'POLYGON((260000 6650000, 261000 6650000, 261000 6651000, 260000 6651000, 260000 6650000))',
        25833))
);

-- Område med usikker avgrensning
INSERT INTO inndelinger.bopliktomraade (
    "lokalId",
    kommunenavn,
    kommunenummer,
    forskriftsreferanse,
    ikrafttredelse,
    opphevelse,
    oppdateringsdato,
    malemetode,
    "gjelderKunDelAvKommunen",
    "gjelderForBruktSomHelarsbolig",
    "gjelderForBoligIkkeTattIBruk",
    "gjelderForUbebygdBoligtomt",
    "harUnntakFraSlektskapsunntak",
    "andreLokaleAvgrensninger",
    "harUsikkerAvgrensning",
    omrade
) VALUES (
    '00000000-0000-0000-0000-000000000004',
    '[{"navn": "Narvik", "spraak": "nor", "rekkefolge": 0}]'::jsonb,
    '1806',
    'https://lovdata.no/dokument/LF/forskrift/2003-01-01-4',
    '2022-07-01T00:00:00',
    NULL,
    '2026-01-15T02:00:00',
    '99',
    true, true, false, true, true, 'Avgrensning under revisjon.', true,
    ST_Multi(ST_GeomFromText(
        'POLYGON((599500 7596500, 600500 7596500, 600500 7597500, 599500 7597500, 599500 7596500))',
        25833))
);

-- Naboområde som deler grense med 4601 i x=69100.
INSERT INTO inndelinger.bopliktomraade (
    "lokalId",
    kommunenavn,
    kommunenummer,
    forskriftsreferanse,
    ikrafttredelse,
    opphevelse,
    oppdateringsdato,
    malemetode,
    "gjelderKunDelAvKommunen",
    "gjelderForBruktSomHelarsbolig",
    "gjelderForBoligIkkeTattIBruk",
    "gjelderForUbebygdBoligtomt",
    "harUnntakFraSlektskapsunntak",
    "andreLokaleAvgrensninger",
    "harUsikkerAvgrensning",
    omrade
) VALUES (
    '00000000-0000-0000-0000-000000000005',
    '[{"navn": "Kinn", "spraak": "nor", "rekkefolge": 0}]'::jsonb,
    '4602',
    'https://lovdata.no/dokument/LF/forskrift/2004-01-01-5',
    '2023-03-15T00:00:00',
    NULL,
    '2026-01-15T02:00:00',
    '',
    true, true, false, false, false, NULL, false,
    ST_Multi(ST_GeomFromText(
        'POLYGON((69100 6627300, 69300 6627300, 69300 6627400, 69100 6627400, 69100 6627300))',
        25833))
);
