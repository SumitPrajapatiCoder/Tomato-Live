from fastapi import APIRouter
from app.controllers import admin_controller as c
router=APIRouter(prefix="/admin",tags=["Admin"])
router.add_api_route("/summary",c.summary,methods=["GET"])
router.add_api_route("/users",c.list_users,methods=["GET"])
router.add_api_route("/users/{user_id}",c.user_detail,methods=["GET"])
