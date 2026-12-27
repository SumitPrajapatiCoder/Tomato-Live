from fastapi import APIRouter
from app.controllers import order_controller as c, tracking_controller as t
from app.schemas.order_schema import OrderCreated,OrderDetail,OrderStatusResponse

router=APIRouter(prefix="/orders",tags=["Orders"])
router.add_api_route("",c.create_order,methods=["POST"],status_code=201,response_model=OrderCreated)
router.add_api_route("",c.list_orders,methods=["GET"])
router.add_api_route("/{order_id}",c.get_order,methods=["GET"],response_model=OrderDetail)
router.add_api_route("/{order_id}/status",c.update_order_status,methods=["POST"],response_model=OrderStatusResponse)
router.add_api_route("/{order_id}/track",t.track_order,methods=["GET"],tags=["Tracking"])
