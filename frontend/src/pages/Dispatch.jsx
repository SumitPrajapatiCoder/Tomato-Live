import {useState,useEffect} from "react";
import {Link} from "react-router-dom";
import PageHeader from "../components/common/PageHeader.jsx";
import RequireActor from "../components/common/RequireActor.jsx";
import Notice from "../components/common/Notice.jsx";
import useAuth from "../hooks/useAuth.js";
import usePolling from "../hooks/usePolling.js";
import {listOffers,acceptOffer} from "../services/riderService.js";
import {isUuid} from "../utils/formatters.js";
function OfferList({actor}){
 const [id,setId]=useState(actor.id),[loaded,setLoaded]=useState(actor.role==="rider"?actor.id:""),[error,setError]=useState(""),[message,setMessage]=useState(""),[busy,setBusy]=useState(false),[now,setNow]=useState(Date.now()),[accepted,setAccepted]=useState(null);
 const {data,error:loadError,loading,refresh}=usePolling(signal=>listOffers(loaded,actor.token,signal),actor.id+":"+loaded,3000,Boolean(loaded));
 useEffect(()=>{const interval=setInterval(()=>setNow(Date.now()),1000);return()=>clearInterval(interval);},[]);
 function load(e){e.preventDefault();setError("");if(!isUuid(id.trim())){setError("Invalid rider UUID.");return;}setLoaded(id.trim());refresh();}
 async function accept(offer){setBusy(true);setError("");setMessage("");try{await acceptOffer(loaded,offer.offer_id,actor.token);setAccepted(offer.order_id);setMessage("Offer accepted.");refresh();}catch(e){setError(e.message);refresh();}finally{setBusy(false);}}
 return <><section className="panel"><form className="form-stack" onSubmit={load}><label>Rider UUID<input required readOnly={actor.role==="rider"} value={id} onChange={e=>{setId(e.target.value);setLoaded("");}}/></label><button className="button" disabled={loading}>{loading?"Loading...":"Refresh pending offers"}</button></form><Notice kind="error">{error||loadError}</Notice><Notice kind="success">{message}</Notice>{accepted&&<Link className="text-link" to={"/orders/"+accepted}>Open assigned order</Link>}</section>
 {loaded&&<section className="panel"><div className="section-header"><h2>Pending offers</h2><span className="small muted">Refreshes every 3 seconds</span></div>{data?.offers?.length?data.offers.map(o=>{const seconds=Math.max(0,Math.ceil((Date.parse(o.expires_at)-now)/1000));return <div className="offer" key={o.offer_id}><div><strong>Order {o.order_id}</strong><p className="muted small">Offer expires in {seconds} s</p></div><button className="button" disabled={busy||seconds===0} onClick={()=>accept(o)}>Accept</button></div>;}):<div className="empty">{loading?"Loading offers...":"No pending offers. Go online near a ready order."}</div>}</section>}</>;
}
export default function Dispatch(){const {actor}=useAuth();return <><PageHeader title="Dispatch offers" description="Available delivery offers update automatically."/><RequireActor roles={["rider","admin"]}>{actor&&<OfferList key={actor.id} actor={actor}/>}</RequireActor></>;}
