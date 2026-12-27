import {api} from "./api.js";
export const askSupport=(id,question,token)=>api("/api/support/ask",{method:"POST",token,body:{order_id:id,question}});
