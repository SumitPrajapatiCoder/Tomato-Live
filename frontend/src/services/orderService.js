import {api} from "./api.js";
const path=id=>"/api/orders/"+encodeURIComponent(id);
export const getOrder=(id,token,signal)=>api(path(id),{token,signal});
export const createOrder=(body,token,key)=>api("/api/orders",{method:"POST",body,token,headers:{"Idempotency-Key":key}});
export const updateStatus=(id,body,token)=>api(path(id)+"/status",{method:"POST",body,token});

export const listOrders=(token,limit=20,offset=0,signal)=>api("/api/orders?limit="+limit+"&offset="+offset,{token,signal});
