from app.schemas.eval_schema import EvalActorsReq
from app.services import eval_service

async def create_actors(req:EvalActorsReq):
    return await eval_service.create_actors(req)
