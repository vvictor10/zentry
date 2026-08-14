from typing import Any

import pyarrow as pa

from zentry_core.data_cleaning import read_broker_csv, scrub_transactions


class MalformedCSVError(Exception):
    """Raised when a broker CSV cannot be mapped into Zentry's upload schema."""


class UniversalScrubber:
    """
    CSV ingestion facade for broker exports.

    The core scrubber owns the normalization rules so the app uploader and the
    ingestion package cannot drift into different privacy or mapping behavior.
    """

    def scrub_and_convert(self, file_path_or_buffer: Any) -> pa.Table:
        """
        Ingest a broker CSV, remove non-analytic/private fields, and return Arrow.
        """
        try:
            df = read_broker_csv(file_path_or_buffer)
            scrubbed = scrub_transactions(df)
            return pa.Table.from_pandas(scrubbed, preserve_index=False)
        except Exception as exc:
            if isinstance(exc, MalformedCSVError):
                raise
            raise MalformedCSVError(f"Failed to parse CSV: {exc}") from exc
