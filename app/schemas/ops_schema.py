from typing import Literal
from pydantic import BaseModel,ConfigDict,Field
class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
class AccountAction(Strict):
    action:Literal["block","unlock","delete"]
    reason:str=Field(min_length=3,max_length=500)
class CategoryReq(Strict):
    name:str=Field(min_length=2,max_length=40)
class ReviewReq(Strict):
    restaurant_rating:int=Field(ge=1,le=5)
    rider_rating:int|None=Field(default=None,ge=1,le=5)
    comment:str=Field(default="",max_length=1000)
