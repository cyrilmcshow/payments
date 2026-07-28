from fastapi import APIRouter, Depends

from app.api.deps import require_api_key
from app.api.v1.endpoints.payment import router as payment_router
from app.api.v1.endpoints.ping import router as ping_router

api_router = APIRouter(dependencies=[Depends(require_api_key)])
api_router.include_router(payment_router, prefix="/payments", tags=["payment"])
api_router.include_router(ping_router, prefix="/system", tags=["ping"])
