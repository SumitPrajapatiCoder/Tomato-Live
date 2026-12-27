from decimal import Decimal
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from urllib.parse import urlparse
class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False,str_strip_whitespace=True)
class ShopReq(Strict):
    pickup_address:str=Field(min_length=3,max_length=300)
    pickup_lat:float=Field(ge=-85.05112878,le=85.05112878)
    pickup_lng:float=Field(ge=-180,le=180)
class MenuReq(Strict):
    name:str=Field(min_length=2,max_length=100)
    description:str=Field(default="",max_length=500)
    category:str=Field(min_length=2,max_length=40)
    price:Decimal=Field(gt=0,max_digits=12,decimal_places=2)
    image_url:str|None=Field(default=None,max_length=1000)
    available:bool=True
    @field_validator("image_url")
    @classmethod
    def safe_url(cls,v):
        if not v:return None
        u=urlparse(v)
        if u.scheme!="https" or not u.hostname or u.username or u.password:
            raise ValueError("Enter an HTTPS image URL")
        return v
class CartLine(Strict):
    item_id:UUID
    quantity:int=Field(ge=1,le=99)
class CheckoutReq(Strict):
    restaurant_id:UUID
    items:list[CartLine]=Field(min_length=1,max_length=50)
    expected_total:Decimal=Field(gt=0,max_digits=12,decimal_places=2)
    delivery_address:str=Field(min_length=5,max_length=300)
    drop_lat:float=Field(ge=-90,le=90)
    drop_lng:float=Field(ge=-180,le=180)
    @model_validator(mode="after")
    def unique_items(self):
        if len({i.item_id for i in self.items})!=len(self.items):
            raise ValueError("Duplicate cart item")
        return self
