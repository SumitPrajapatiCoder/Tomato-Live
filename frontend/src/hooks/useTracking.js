import {useEffect,useState} from "react";
import {trackingUrl} from "../services/trackingService.js";
export default function useTracking(id,enabled,token){
 const [events,setEvents]=useState([]),[status,setStatus]=useState("DISCONNECTED"),[error,setError]=useState(""),[snapshot,setSnapshot]=useState(null);
 useEffect(()=>{
   setEvents([]);setSnapshot(null);setError("");
   if(!id||!enabled||!token){setStatus("DISCONNECTED");return;}
   let stopped=false,seq=0,timeout;const ctrl=new AbortController();
   function push(data){
     if(stopped)return;
     if(data.type==="access_revoked"){stopped=true;setSnapshot(null);setEvents([]);setStatus("ERROR");setError("Tracking access revoked.");window.dispatchEvent(new CustomEvent("tomato:session-revoked",{detail:token}));ctrl.abort();return;}
     const item={id:++seq,time:Date.now(),data};
     setEvents(prev=>[item,...prev].slice(0,50));
     setSnapshot(prev=>{
       if(data.type==="snapshot")return data;
       const next={...(prev||{}),...(data.status?{status:data.status}:{}),...(data.rider_id?{rider_id:data.rider_id}:{}),...(data.eta_seconds!==undefined?{eta_seconds:data.eta_seconds}:{}),...(data.payment_status?{payment_status:data.payment_status}:{})};
       if(data.type==="location"){next.rider_location={lat:data.lat,lng:data.lng};next.rider_online=true;}
       if(["DELIVERED","CANCELLED"].includes(next.status)){next.rider_location=null;next.rider_online=false;next.eta_seconds=0;}
       return next;
     });
   }
   async function run(){
     setStatus("CONNECTING");
     try{
       const response=await fetch(trackingUrl(id),{headers:{Authorization:"Bearer "+token,Accept:"text/event-stream"},signal:ctrl.signal});
       if([401,403,404,422].includes(response.status)){setError("Tracking unavailable: HTTP "+response.status+". Check the order and account permissions.");setStatus("ERROR");return;}
       if(!response.ok||!response.body)throw new Error("Stream unavailable (HTTP "+response.status+").");
       setStatus("CONNECTED");setError("");
       const reader=response.body.getReader(),decoder=new TextDecoder();let buffer="";
       try{
         while(!stopped){
           const {value,done}=await reader.read();if(done)break;
           buffer=(buffer+decoder.decode(value,{stream:true})).replace(/\r\n/g,"\n");
           let end;
           while((end=buffer.indexOf("\n\n"))!==-1){
             const frame=buffer.slice(0,end);buffer=buffer.slice(end+2);
             const content=frame.split("\n").filter(line=>line.startsWith("data:")).map(line=>line.slice(5).trimStart()).join("\n");
             if(content){try{push(JSON.parse(content));}catch{push({type:"event",raw:content});}}
           }
         }
       }finally{reader.releaseLock();}
       if(!stopped)throw new Error("Stream disconnected.");
     }catch(e){
       if(!stopped&&e.name!=="AbortError"){setError(e.message);setStatus("RECONNECTING");timeout=setTimeout(run,3000);}
     }
   }
   run();return()=>{stopped=true;clearTimeout(timeout);ctrl.abort();};
 },[id,enabled,token]);
 return {events,status,error,snapshot};
}
