from fastapi import APIRouter
from app.controllers.support_controller import ask_support
from app.schemas.support_schema import SupportResponse
router=APIRouter(prefix="/support",tags=["Support"])
router.add_api_route("/ask",ask_support,methods=["POST"],response_model=SupportResponse)
