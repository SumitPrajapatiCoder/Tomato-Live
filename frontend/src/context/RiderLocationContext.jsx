import {createContext,useEffect,useState,useContext} from "react";
import useAuth from "../hooks/useAuth.js";
import {pingLocation} from "../services/riderService.js";
const Context=createContext(null);
export function RiderLocationProvider({children}){
 const {actor}=useAuth();
 const [activeId,setActiveId]=useState(null),[last,setLast]=useState(null),[error,setError]=useState("");
 const active=Boolean(actor?.role==="rider"&&activeId===actor.id);
 useEffect(()=>{setActiveId(null);setLast(null);setError("");},[actor?.id]);
 useEffect(()=>{
   if(!active)return;
   let stopped=false,timer;
   async function update(){
     try{
       const position=await new Promise((resolve,reject)=>navigator.geolocation.getCurrentPosition(resolve,reject,{enableHighAccuracy:true,maximumAge:0,timeout:5000}));
       if(stopped)return;
       const body={lat:position.coords.latitude,lng:position.coords.longitude};
       await pingLocation(actor.id,body,actor.token);
       if(!stopped){setLast({...body,time:Date.now(),accuracy:position.coords.accuracy});setError("");}
     }catch(e){if(!stopped){setError(e.message||"Location unavailable.");if(e.code===1)setActiveId(null);}}
     finally{if(!stopped)timer=setTimeout(update,5000);}
   }
   update(); return()=>{stopped=true;clearTimeout(timer);};
 },[active,actor?.id,actor?.token]);
 function start(){if(actor?.role!=="rider")return;if(!navigator.geolocation){setError("Geolocation is unavailable in this browser.");return;}setError("");setActiveId(actor.id);}
 function stop(){setActiveId(null);}
 return <Context.Provider value={{active,last,error,start,stop}}>{children}</Context.Provider>;
}
export const useRiderLocation=()=>useContext(Context);
