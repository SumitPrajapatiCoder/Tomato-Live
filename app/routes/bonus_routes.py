from fastapi import APIRouter
from app.controllers import bonus_controller as c
router=APIRouter(tags=["Dispatch optimization"])
router.add_api_route("/riders/{rider_id}/route-plan",c.plan,methods=["GET"])
router.add_api_route("/admin/dispatch/zones",c.zones,methods=["GET"])
