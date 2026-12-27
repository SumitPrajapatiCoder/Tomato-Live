import {createContext,useState,useEffect} from "react";
import {readSession,saveSession,claims} from "../utils/session.js";
export const AuthContext=createContext(null);
export function AuthProvider({children}){
  const [actor,setActor]=useState(()=>{const saved=readSession("tomato.actor",null);const c=saved?.token?claims(saved.token):null;return c&&(!c.exp||c.exp*1000>Date.now())?saved:null;});
  const [actors,setActors]=useState(()=>readSession("tomato.testActors",[]));
  useEffect(()=>{function revoked(e){if(e.detail===actor?.token){setActor(null);saveSession("tomato.actor",null);}}window.addEventListener("tomato:session-revoked",revoked);return()=>window.removeEventListener("tomato:session-revoked",revoked);},[actor?.token]);
  function connect(token,profile){
    const clean=token.trim().replace(/^Bearer\s+/i,"");
    const data=claims(clean);
    if(!data?.sub||!data?.role)throw new Error("Enter a valid JWT with sub and role claims.");
    if(data.exp&&data.exp*1000<=Date.now())throw new Error("Token has expired.");
    const next={token:clean,id:data.sub,role:data.role,name:profile?.name||data.role,email:profile?.email||null};
    setActor(next);saveSession("tomato.actor",next);
  }
  function logout(){setActor(null);saveSession("tomato.actor",null);}
  function saveActors(data){const list=["customers","restaurants","riders"].flatMap(group=>(data[group]||[]).map(a=>({...a,role:group.slice(0,-1)})));setActors(list);saveSession("tomato.testActors",list);}
  function clearActors(){setActors([]);saveSession("tomato.testActors",[]);}
  return <AuthContext.Provider value={{actor,actors,connect,logout,saveActors,clearActors}}>{children}</AuthContext.Provider>;
}
