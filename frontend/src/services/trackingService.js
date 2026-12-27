import {API_BASE} from "./api.js";
export const trackingUrl=id=>API_BASE+"/api/orders/"+encodeURIComponent(id)+"/track";
