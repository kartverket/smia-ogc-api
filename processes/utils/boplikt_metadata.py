"""Felles feltmetadata og output-schema for bopliktområder og bopliktsjekk."""

from processes.utils.boplikt_db import Column

BOPLIKTOMRAADE_FIELD_METADATA: dict[str, dict[str, str]] = {
    "lokalId": {
        "title": "Lokal ID",
        "description": "Unik identifikator (UUID) for bopliktområdet.",
    },
    "kommunenavn": {
        "title": "Kommunenavn",
        "description": "Offisielt navn på kommunen bopliktområdet tilhører, med språk og rekkefølge.",
    },
    "kommunenummer": {
        "title": "Kommunenummer",
        "description": "Firesifret kommunenummer for kommunen bopliktområdet tilhører.",
    },
    "forskriftsreferanse": {
        "title": "Forskriftsreferanse",
        "description": "URL til forskrift (Lovdata).",
    },
    "ikrafttredelse": {
        "title": "Ikrafttredelse",
        "description": "Tidspunkt for forskriftens ikrafttredelse.",
    },
    "opphevelse": {
        "title": "Opphevelse",
        "description": "Tidspunkt for forskriftens opphevelse, dersom fastsatt.",
    },
    "oppdateringsdato": {
        "title": "Oppdateringsdato",
        "description": "Tidspunkt for siste endring på objektet.",
    },
    "malemetode": {
        "title": "Målemetode",
        "description": "Metode som ligger til grunn for registrering av bopliktområdene.",
    },
    Column.GJELDER_KUN_DEL_AV_KOMMUNEN.value: {
        "title": "Gjelder kun del av kommunen",
        "description": "Angir om bopliktområdet kun gjelder deler av kommunen (true) eller hele kommunen (false).",
    },
    Column.GJELDER_FOR_BRUKT_SOM_HELARSBOLIG.value: {
        "title": "Gjelder for bolig brukt som helårsbolig",
        "description": "Angir om nedsatt konsesjonsgrense med boplikt gjelder for bebygd eiendom som er eller har vært brukt som helårsbolig.",
    },
    Column.GJELDER_FOR_BOLIG_IKKE_TATT_I_BRUK.value: {
        "title": "Gjelder for bolig ikke tatt i bruk",
        "description": "Angir om nedsatt konsesjonsgrense med boplikt gjelder for bolig under oppføring eller bolig som ikke er tatt i bruk som helårsbolig.",
    },
    Column.GJELDER_FOR_UBEBYGD_BOLIGTOMT.value: {
        "title": "Gjelder for ubebygd boligtomt",
        "description": "Angir om nedsatt konsesjonsgrense med boplikt gjelder for ubebygd tomt regulert til boligformål.",
    },
    Column.HAR_UNNTAK_FRA_SLEKTSKAPSUNNTAK.value: {
        "title": "Har unntak fra slektskapsunntak",
        "description": "Angir om kommunen har innført unntak fra slektskapsunntaket.",
    },
    Column.ANDRE_LOKALE_AVGRENSNINGER.value: {
        "title": "Andre lokale avgrensninger",
        "description": "Andre lokale begrensninger eller vilkår som ikke dekkes av de andre feltene.",
    },
}

BOPLIKTSJEKK_OUTPUT = {
    "resultat": {
        "title": "Bopliktsjekk-resultat",
        "schema": {
            "type": "object",
            "contentMediaType": "application/json",
            "properties": {
                "iBopliktomrade": {
                    "type": "string",
                    "description": "Om geometrien er i et bopliktområde. JA = helt innenfor, NEI = utenfor, DELVIS = delvis innenfor.",
                    "enum": ["JA", "NEI", "DELVIS"],
                },
                Column.GJELDER_FOR_BRUKT_SOM_HELARSBOLIG.value: {
                    "type": "boolean",
                    "description": BOPLIKTOMRAADE_FIELD_METADATA[
                        Column.GJELDER_FOR_BRUKT_SOM_HELARSBOLIG.value
                    ]["description"],
                },
                Column.GJELDER_FOR_BOLIG_IKKE_TATT_I_BRUK.value: {
                    "type": "boolean",
                    "description": BOPLIKTOMRAADE_FIELD_METADATA[
                        Column.GJELDER_FOR_BOLIG_IKKE_TATT_I_BRUK.value
                    ]["description"],
                },
                Column.GJELDER_FOR_UBEBYGD_BOLIGTOMT.value: {
                    "type": "boolean",
                    "description": BOPLIKTOMRAADE_FIELD_METADATA[
                        Column.GJELDER_FOR_UBEBYGD_BOLIGTOMT.value
                    ]["description"],
                },
                Column.HAR_UNNTAK_FRA_SLEKTSKAPSUNNTAK.value: {
                    "type": "boolean",
                    "description": BOPLIKTOMRAADE_FIELD_METADATA[
                        Column.HAR_UNNTAK_FRA_SLEKTSKAPSUNNTAK.value
                    ]["description"],
                },
                Column.ANDRE_LOKALE_AVGRENSNINGER.value: {
                    "type": "string",
                    "nullable": True,
                    "description": BOPLIKTOMRAADE_FIELD_METADATA[
                        Column.ANDRE_LOKALE_AVGRENSNINGER.value
                    ]["description"],
                },
            },
        },
    }
}
