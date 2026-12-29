import logging
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from app.services.cache import get_revenue_summary
from app.services.reservations import get_tenant_properties
from app.core.auth import authenticate_request as get_current_user
from app.models.auth import AuthenticatedUser

router = APIRouter()
logger = logging.getLogger(__name__)


def _get_authenticated_tenant_id(current_user: AuthenticatedUser) -> str:
    if not current_user.tenant_id:
        raise HTTPException(status_code=403, detail="Authenticated user has no tenant")
    return current_user.tenant_id


@router.get("/dashboard/properties")
async def get_dashboard_properties(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> List[Dict[str, str]]:
    tenant_id = _get_authenticated_tenant_id(current_user)
    try:
        return await get_tenant_properties(tenant_id)
    except Exception as exc:
        logger.exception("Unable to load dashboard properties")
        raise HTTPException(status_code=500, detail="Unable to load properties") from exc

@router.get("/dashboard/summary")
async def get_dashboard_summary(
    property_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> Dict[str, Any]:
    tenant_id = _get_authenticated_tenant_id(current_user)
    revenue_data = await get_revenue_summary(property_id, tenant_id)

    return {
        "property_id": revenue_data["property_id"],
        "total_revenue": revenue_data["total_revenue"],
        "currency": revenue_data["currency"],
        "reservations_count": revenue_data["reservations_count"],
        "totals_by_currency": revenue_data["totals_by_currency"],
    }
