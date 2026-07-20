from app.routes.booking import router
from app.routes.admin import router as admin_router
from app.routes.intake import router as intake_router

__all__ = ["router", "admin_router", "intake_router"]
