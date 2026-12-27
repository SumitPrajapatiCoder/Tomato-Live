from fastapi import APIRouter
from app.controllers.eval_controller import create_actors
router=APIRouter(prefix="/eval",tags=["Local evaluation"])
router.add_api_route("/actors",create_actors,methods=["POST"])
