import {api} from "./api.js";
export const getSummary=(token,signal)=>api("/api/dashboard/summary",{token,signal});
export const getRestaurants=(token,offset=0,signal)=>api("/api/restaurants?limit=100&offset="+offset,{token,signal});
