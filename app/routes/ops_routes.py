from fastapi import APIRouter
from app.controllers import ops_controller as c
router=APIRouter(tags=["Account operations and feedback"])
router.add_api_route("/admin/users/{user_id}/state",c.moderate,methods=["POST"])
router.add_api_route("/restaurant/categories",c.new_category,methods=["POST"],status_code=201)
router.add_api_route("/restaurant/menu/{item_id}",c.delete_item,methods=["DELETE"])
router.add_api_route("/catalog/categories",c.categories,methods=["GET"])
router.add_api_route("/orders/{order_id}/review",c.review,methods=["POST"],status_code=201)
router.add_api_route("/orders/{order_id}/review",c.get_review,methods=["GET"])
router.add_api_route("/reviews",c.reviews,methods=["GET"])
