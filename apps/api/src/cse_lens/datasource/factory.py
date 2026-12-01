from cse_lens.config import Settings, get_settings
from cse_lens.datasource.base import MarketDataSource


def get_data_source(settings: Settings | None = None) -> MarketDataSource:
    settings = settings or get_settings()
    if settings.data_source == "cse_web":
        from cse_lens.datasource.cse_web import CseWebSource

        return CseWebSource.from_settings(settings)
    raise ValueError(f"Unknown data source: {settings.data_source}")
