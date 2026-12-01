"""Live check of the cse.lk endpoints: `python -m cse_lens.datasource.smoke`.

Makes about eight requests at the normal polite rate and exits non-zero if any endpoint fails
or parses to nothing. Used by the `cse-smoke` workflow.
"""

import sys

from cse_lens.config import get_settings
from cse_lens.datasource.cse_web import CseWebSource


def main() -> int:
    src = CseWebSource.from_settings(get_settings())
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str) -> None:
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {detail}")
        if not ok:
            failures.append(name)

    try:
        quotes = src.quotes()
        priced = [q for q in quotes if q.price is not None]
        check("tradeSummary", len(quotes) > 100 and bool(priced), f"{len(quotes)} securities")
        summary = src.market_summary()
        check(
            "indices",
            len(summary.indices) == 2,
            ", ".join(f"{i.code}={i.value}" for i in summary.indices),
        )
        symbol = "JKH.N0000"
        bars = src.price_history(symbol)
        check(
            "price_history",
            len(bars) > 20,
            f"{len(bars)} bars, last {bars[-1].date if bars else None}",
        )
        anns = src.announcements()
        check("announcements", bool(anns), f"{len(anns)} items")
        reports = src.financial_reports(symbol)
        check("financial_reports", bool(reports), f"{len(reports)} documents")
        if reports:
            pdf = src.download(reports[0].document_url)
            check("download", pdf.startswith(b"%PDF"), f"{len(pdf)} bytes")
    except Exception as exc:
        check("exception", False, repr(exc))
    finally:
        src.close()
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
