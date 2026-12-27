from fastapi import APIRouter
from app.controllers import rider_controller as c
from app.schemas.rider_schema import OffersResponse

router=APIRouter(prefix="/riders",tags=["Riders"])
router.add_api_route("/{rider_id}/location",c.update_location,methods=["POST"])
router.add_api_route("/{rider_id}/offers",c.list_offers,methods=["GET"],response_model=OffersResponse)
router.add_api_route("/{rider_id}/offers/{offer_id}/accept",c.accept_offer,methods=["POST"])
