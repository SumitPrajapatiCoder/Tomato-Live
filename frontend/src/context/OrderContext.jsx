import {createContext,useState,useCallback} from "react";
import {readSession,saveSession} from "../utils/session.js";
import useAuth from "../hooks/useAuth.js";
export const OrderContext=createContext(null);
export function OrderProvider({children}){
 const {actor}=useAuth();const actorKey=actor?.id||"guest";
 const [history,setHistory]=useState(()=>readSession("tomato.history",{}));
 const remember=useCallback(order=>{if(!order?.id)return;setHistory(prev=>{const list=prev[actorKey]||[];const next={...prev,[actorKey]:[{...list.find(o=>o.id===order.id),...order},...list.filter(o=>o.id!==order.id)].slice(0,100)};saveSession("tomato.history",next);return next;});},[actorKey]);
 return <OrderContext.Provider value={{orders:history[actorKey]||[],remember}}>{children}</OrderContext.Provider>;
}
