export const API_BASE=(import.meta.env.VITE_API_BASE||"").replace(/\/$/,"");
export async function api(path,{method="GET",token,body,headers,signal}={}){
 let response;
 try{response=await fetch(API_BASE+path,{method,signal,headers:{Accept:"application/json",...(body===undefined?{}:{"Content-Type":"application/json"}),...(token?{Authorization:"Bearer "+token}:{}),...headers},...(body===undefined?{}:{body:JSON.stringify(body)})});}
 catch(e){if(e.name==="AbortError")throw e;throw new Error("Cannot reach API. Check that FastAPI is running on port 8000.");}
 const raw=await response.text();let data;try{data=JSON.parse(raw);}catch{data=null;}
 if(!response.ok){if(token&&["ACCOUNT_DISABLED","TOKEN_REVOKED","INVALID_TOKEN"].includes(data?.error?.code))window.dispatchEvent(new CustomEvent("tomato:session-revoked",{detail:token}));const detail=data?.error?.message||(Array.isArray(data?.detail)?data.detail.map(d=>d.msg).join("; "):data?.detail);const error=new Error(typeof detail==="string"?detail:"API request failed (HTTP "+response.status+").");error.status=response.status;throw error;}
 if(data===null)throw new Error("Expected JSON from API.");return data;
}
