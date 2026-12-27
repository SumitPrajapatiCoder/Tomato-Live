import {api} from "./api.js";
export const kitchenQueue=(token,offset=0,signal)=>api("/api/restaurant/queue?limit=100&offset="+offset,{token,signal});
export const riderJobs=(token,offset=0,signal)=>api("/api/rider/jobs?limit=100&offset="+offset,{token,signal});
