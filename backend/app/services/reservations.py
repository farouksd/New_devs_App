import logging
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List
from zoneinfo import ZoneInfo

from sqlalchemy import text

logger = logging.getLogger(__name__)


async def _get_database_pool():
    from app.core.database_pool import db_pool

    if db_pool.session_factory is None:
        await db_pool.initialize()
    if db_pool.session_factory is None:
        raise RuntimeError("Database pool is not available")
    return db_pool


async def calculate_monthly_revenue(
    property_id: str,
    tenant_id: str,
    year: int,
    month: int,
) -> Decimal:
    """Calculate a property's revenue for a calendar month in its own timezone."""
    db_pool = await _get_database_pool()
    next_year, next_month = (year + 1, 1) if month == 12 else (year, month + 1)

    async with db_pool.get_session() as session:
        property_result = await session.execute(
            text("""
                SELECT timezone
                FROM properties
                WHERE id = :property_id AND tenant_id = :tenant_id
            """),
            {"property_id": property_id, "tenant_id": tenant_id},
        )
        property_row = property_result.fetchone()
        if property_row is None:
            raise LookupError(f"Property {property_id} was not found for tenant {tenant_id}")

        property_timezone = ZoneInfo(property_row.timezone)
        start_local = datetime(year, month, 1, tzinfo=property_timezone)
        end_local = datetime(next_year, next_month, 1, tzinfo=property_timezone)
        start_utc = start_local.astimezone(timezone.utc)
        end_utc = end_local.astimezone(timezone.utc)

        revenue_result = await session.execute(
            text("""
                SELECT COALESCE(currency, 'USD') AS currency,
                       SUM(total_amount) AS total_revenue
                FROM reservations
                WHERE property_id = :property_id
                  AND tenant_id = :tenant_id
                  AND check_in_date >= :start_utc
                  AND check_in_date < :end_utc
                GROUP BY COALESCE(currency, 'USD')
            """),
            {
                "property_id": property_id,
                "tenant_id": tenant_id,
                "start_utc": start_utc,
                "end_utc": end_utc,
            },
        )
        rows = revenue_result.fetchall()

    if len(rows) > 1:
        raise ValueError("Monthly revenue spans multiple currencies; calculate each currency separately")
    if not rows:
        return Decimal("0.00")

    return Decimal(str(rows[0].total_revenue)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


async def calculate_total_revenue(property_id: str, tenant_id: str) -> Dict[str, Any]:
    """Aggregate a property's revenue separately for each currency."""
    db_pool = await _get_database_pool()
    try:
        async with db_pool.get_session() as session:
            result = await session.execute(
                text("""
                    SELECT COALESCE(currency, 'USD') AS currency,
                           SUM(total_amount) AS total_revenue,
                           COUNT(*) AS reservation_count
                    FROM reservations
                    WHERE property_id = :property_id AND tenant_id = :tenant_id
                    GROUP BY COALESCE(currency, 'USD')
                    ORDER BY currency
                """),
                {"property_id": property_id, "tenant_id": tenant_id},
            )
            rows = result.fetchall()

        totals_by_currency = []
        for row in rows:
            total = Decimal(str(row.total_revenue)).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )
            totals_by_currency.append({
                "currency": row.currency or "USD",
                "total": format(total, ".2f"),
                "count": row.reservation_count,
            })

        if len(totals_by_currency) == 1:
            total_revenue = totals_by_currency[0]["total"]
            currency = totals_by_currency[0]["currency"]
        elif totals_by_currency:
            total_revenue = None
            currency = None
        else:
            total_revenue = "0.00"
            currency = "USD"

        return {
            "property_id": property_id,
            "tenant_id": tenant_id,
            "total_revenue": total_revenue,
            "currency": currency,
            "reservations_count": sum(row["count"] for row in totals_by_currency),
            "totals_by_currency": totals_by_currency,
        }
    except Exception:
        logger.exception(
            "Failed to calculate revenue for property %s (tenant: %s)",
            property_id,
            tenant_id,
        )
        raise


async def get_tenant_properties(tenant_id: str) -> List[Dict[str, str]]:
    """Return property options scoped to one tenant."""
    db_pool = await _get_database_pool()
    try:
        async with db_pool.get_session() as session:
            result = await session.execute(
                text("""
                    SELECT id AS property_id, name, timezone
                    FROM properties
                    WHERE tenant_id = :tenant_id
                    ORDER BY id, name
                """),
                {"tenant_id": tenant_id},
            )
            return [
                {
                    "property_id": row.property_id,
                    "name": row.name,
                    "timezone": row.timezone,
                }
                for row in result.fetchall()
            ]
    except Exception:
        logger.exception("Failed to load properties for tenant %s", tenant_id)
        raise
