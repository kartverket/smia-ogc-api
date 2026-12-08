"""PostgreSQL-provider som beriker feltskjemaet med tittel og beskrivelse."""

from pygeoapi.provider.sql import PostgreSQLProvider

from processes.utils.boplikt_metadata import BOPLIKTOMRAADE_FIELD_METADATA

COLLECTION_FIELD_METADATA = {
    "bopliktomraade": BOPLIKTOMRAADE_FIELD_METADATA,
}


class DescribedPostgreSQLProvider(PostgreSQLProvider):
    """PostgreSQLProvider som legger til feltmetadata på tabellkolonner."""

    def get_fields(self) -> dict[str, dict]:
        fields = super().get_fields()
        metadata = COLLECTION_FIELD_METADATA.get(self.table, {})
        for name, field in fields.items():
            if name in metadata:
                field.update(metadata[name])
        return fields
