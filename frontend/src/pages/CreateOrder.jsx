import {useState,useRef} from "react";
import {useNavigate,useSearchParams} from "react-router-dom";
import PageHeader from "../components/common/PageHeader.jsx";
import RequireActor from "../components/common/RequireActor.jsx";
import Notice from "../components/common/Notice.jsx";
import useAuth from "../hooks/useAuth.js";
import useOrders from "../hooks/useOrders.js";
import {createOrder} from "../services/orderService.js";
import {getRestaurants} from "../services/dashboardService.js";
import usePolling from "../hooks/usePolling.js";
import {isUuid} from "../utils/formatters.js";
function Form({actor,actors}){
 const {remember}=useOrders(),navigate=useNavigate(),retry=useRef({}),[params]=useSearchParams();
 const [form,setForm]=useState({restaurant_id:params.get("restaurant")||"",total:"",pickup_lat:"",pickup_lng:"",drop_lat:"",drop_lng:""}),[busy,setBusy]=useState(false),[error,setError]=useState("");
 const {data:catalog,error:catalogError,loading:catalogLoading}=usePolling(signal=>getRestaurants(actor.token,0,signal),actor.id);
 function useMyLocation(){
   if(!navigator.geolocation){setError("This browser has no location service.");return;}
   navigator.geolocation.getCurrentPosition(p=>setForm(old=>({...old,drop_lat:String(p.coords.latitude),drop_lng:String(p.coords.longitude)})),e=>setError(e.message),{timeout:10000,enableHighAccuracy:true});
 }
 const field=(key,value)=>setForm(p=>({...p,[key]:value}));
 async function submit(e){e.preventDefault();setError("");if(!isUuid(form.restaurant_id.trim())){setError("Invalid restaurant UUID.");return;}if(Object.entries(form).some(([k,v])=>!v.trim()||(k!=="restaurant_id"&&!Number.isFinite(Number(v))))||Number(form.total)<=0){setError("Enter valid coordinates and a positive total.");return;}
 const body=Object.fromEntries(Object.entries(form).map(([k,v])=>[k,k==="restaurant_id"?v.trim():Number(v)])),signature=JSON.stringify(body);if(retry.current.signature!==signature)retry.current={signature,key:crypto.randomUUID()};
 setBusy(true);try{const order=await createOrder(body,actor.token,retry.current.key);remember(order);navigate("/customer/orders/"+order.id);}catch(e){setError(e.message);}finally{setBusy(false);}}
 return <section className="panel form-panel"><form className="form-stack" onSubmit={submit}><label>Restaurant<select required value={form.restaurant_id} onChange={e=>field("restaurant_id",e.target.value)}><option value="">{catalogLoading?"Loading restaurants...":"Select a restaurant"}</option>{(catalog?.restaurants||[]).map(r=><option value={r.id} key={r.id}>{r.name}</option>)}{form.restaurant_id&&!catalog?.restaurants?.some(r=>r.id===form.restaurant_id)&&<option value={form.restaurant_id}>Selected restaurant</option>}</select></label><Notice kind="error">{catalogError}</Notice><details><summary>Enter restaurant UUID manually</summary><label>Restaurant UUID<input value={form.restaurant_id} onChange={e=>field("restaurant_id",e.target.value)}/></label></details><label>Total (INR)<input required type="number" min=".01" step=".01" value={form.total} onChange={e=>field("total",e.target.value)}/></label>{["pickup","drop"].map(prefix=><div key={prefix} className="form-stack"><h2>{prefix==="pickup"?"Pickup":"Drop-off"} coordinates</h2>{prefix==="drop"&&<button type="button" className="button secondary" onClick={useMyLocation}>Use my current location</button>}<div className="two-grid">{["lat","lng"].map((k,i)=>{const key=prefix+"_"+k;return <label key={k}>{i?"Longitude":"Latitude"}<input required type="number" step="any" min={i?-180:-85} max={i?180:85} value={form[key]} onChange={e=>field(key,e.target.value)}/></label>;})}</div></div>)}<Notice kind="error">{error}</Notice><button className="button" disabled={busy}>{busy?"Creating...":"Create order"}</button></form></section>;
}
export default function CreateOrder(){const {actor,actors}=useAuth();return <><PageHeader title="Create order" description="Submit a new delivery order."/><RequireActor roles={["customer"]}>{actor&&<Form key={actor.id} actor={actor} actors={actors}/>}</RequireActor></>;}
