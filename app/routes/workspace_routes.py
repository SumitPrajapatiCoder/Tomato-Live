from fastapi import APIRouter
from app.controllers import workspace_controller as c
router=APIRouter(tags=["Role workspaces"])
router.add_api_route("/restaurant/queue",c.restaurant_queue,methods=["GET"])
router.add_api_route("/rider/jobs",c.rider_jobs,methods=["GET"])
