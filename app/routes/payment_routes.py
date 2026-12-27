from fastapi import APIRouter
from app.controllers.payment_controller import webhook
router=APIRouter(prefix="/payments",tags=["Payments"])
router.add_api_route("/webhook",webhook,methods=["POST"])
