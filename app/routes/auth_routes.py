from fastapi import APIRouter
from app.controllers import auth_controller as c
from app.schemas.auth_schema import AuthResponse,UserProfile
router=APIRouter(prefix="/auth",tags=["Accounts"])
router.add_api_route("/register",c.register,methods=["POST"],status_code=201,response_model=AuthResponse)
router.add_api_route("/login",c.login,methods=["POST"],response_model=AuthResponse)
router.add_api_route("/me",c.me,methods=["GET"],response_model=UserProfile)
