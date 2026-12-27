from fastapi import APIRouter
from app.controllers.auth_controller import restaurants
from app.controllers.dashboard_controller import dashboard
router=APIRouter(tags=["Dashboard"])
router.add_api_route("/dashboard/summary",dashboard,methods=["GET"])
router.add_api_route("/restaurants",restaurants,methods=["GET"],tags=["Restaurants"])
