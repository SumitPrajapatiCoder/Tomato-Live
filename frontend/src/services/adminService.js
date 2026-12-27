import {api} from "./api.js";
export const adminSummary=(token,signal)=>api("/api/admin/summary",{token,signal});
export const adminUsers=(role,search,offset,token,signal)=>api("/api/admin/users?"+new URLSearchParams({role,search,limit:20,offset:String(offset)}),{token,signal});
export const adminUser=(id,token,signal)=>api("/api/admin/users/"+encodeURIComponent(id),{token,signal});
