import {api} from "./api.js";
export const moderate=(token,id,body)=>api("/api/admin/users/"+id+"/state",{token,method:"POST",body});
export const createCategory=(token,name)=>api("/api/restaurant/categories",{token,method:"POST",body:{name}});
export const deleteMenuItem=(token,id)=>api("/api/restaurant/menu/"+id,{token,method:"DELETE"});
export const catalogCategories=(token,signal)=>api("/api/catalog/categories",{token,signal});
export const getReview=(token,id,signal)=>api("/api/orders/"+id+"/review",{token,signal});
export const submitReview=(token,id,body)=>api("/api/orders/"+id+"/review",{token,method:"POST",body});
export const listReviews=(token,offset,signal)=>api("/api/reviews?limit=20&offset="+offset,{token,signal});
