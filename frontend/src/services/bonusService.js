import {api} from "./api.js";
export const riderPlan=(token,id,signal)=>api("/api/riders/"+encodeURIComponent(id)+"/route-plan",{token,signal});
export const dispatchZones=(token,signal)=>api("/api/admin/dispatch/zones",{token,signal});
