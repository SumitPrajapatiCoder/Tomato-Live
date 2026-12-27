from fastapi import APIRouter
from app.controllers import catalog_controller as c
router=APIRouter(tags=["Food catalog"])
router.add_api_route("/catalog",c.catalog,methods=["GET"])
router.add_api_route("/restaurant/menu",c.menu,methods=["GET"])
router.add_api_route("/restaurant/shop",c.shop,methods=["PUT"])
router.add_api_route("/restaurant/menu",c.create,methods=["POST"],status_code=201)
router.add_api_route("/restaurant/menu/sample",c.seed,methods=["POST"])
router.add_api_route("/restaurant/menu/{item_id}",c.update,methods=["PUT"])
router.add_api_route("/checkout",c.checkout,methods=["POST"],status_code=201)
router.add_api_route("/orders/{order_id}/items",c.order_items,methods=["GET"])
router.add_api_route("/orders/{order_id}/demo-payment",c.demo_pay,methods=["POST"])
