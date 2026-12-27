from fastapi import APIRouter
from app.controllers.health_controller import health
from app.routes import order_routes,rider_routes,payment_routes,eval_routes,support_routes,auth_routes,dashboard_routes,admin_routes,workspace_routes,catalog_routes,ops_routes,bonus_routes
api_router=APIRouter(prefix="/api")
api_router.add_api_route("/health",health,methods=["GET"],tags=["Health"])
for module in (order_routes,rider_routes,payment_routes,eval_routes,support_routes,auth_routes,dashboard_routes,admin_routes,workspace_routes,catalog_routes,ops_routes,bonus_routes):
    api_router.include_router(module.router)
