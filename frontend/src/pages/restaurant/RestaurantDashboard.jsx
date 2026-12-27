import {useState} from "react";
import {Link} from "react-router-dom";
import {ChefHat,ClipboardList,CheckCircle,Clock,ArrowRight} from "lucide-react";
import useAuth from "../../hooks/useAuth.js";
import usePolling from "../../hooks/usePolling.js";
import {getSummary} from "../../services/dashboardService.js";
import {kitchenQueue} from "../../services/workspaceService.js";
import {updateStatus} from "../../services/orderService.js";
import {money} from "../../utils/formatters.js";
import Notice from "../../components/common/Notice.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import MetricTile from "../../components/role/MetricTile.jsx";
const columns=[{status:"PLACED",label:"Incoming",action:"ACCEPTED",button:"Accept order"},{status:"ACCEPTED",label:"Preparing",action:"READY",button:"Mark ready"},{status:"READY",label:"Ready for pickup",action:null}];
export default function RestaurantDashboard(){
 const {actor}=useAuth();
 const [offset,setOffset]=useState(0),[busy,setBusy]=useState(null),[error,setError]=useState("");
 const metrics=usePolling(s=>getSummary(actor.token,s),actor.id,10000);
 const queue=usePolling(s=>kitchenQueue(actor.token,offset,s),actor.id+":"+offset,5000);
 async function transition(o,target){setBusy(o.id);setError("");try{await updateStatus(o.id,{status:target},actor.token);queue.refresh();metrics.refresh();}catch(e){setError(e.message);}finally{setBusy(null);}}
 return <div className="role-page kitchen-page"><div className="role-page-heading"><div><p className="role-eyebrow">Kitchen board</p><h1>{actor.name||"Restaurant"}</h1><p className="muted">Manage incoming orders, preparation and pickup.</p></div><button className="button secondary" onClick={()=>{queue.refresh();metrics.refresh();}}>Refresh queue</button></div>
 <Notice kind="error">{error||metrics.error||queue.error}</Notice><div className="role-metrics"><MetricTile icon={ClipboardList} title="Total orders" value={metrics.data?.counts.total}/><MetricTile icon={ChefHat} title="Active orders" value={metrics.data?.counts.active}/><MetricTile icon={CheckCircle} title="Delivered" value={metrics.data?.counts.delivered}/></div>
 <div className="kitchen-board-heading"><h2>Live preparation queue</h2><span className="small muted"><Clock size={14}/>Refreshes every 5 seconds</span></div><div className="kitchen-board">{columns.map(col=>{
 const records=(queue.data?.orders||[]).filter(o=>o.status===col.status);
 return <section key={col.status} className={"kitchen-column col-"+col.status.toLowerCase()}><div className="kitchen-col-head"><h2>{col.label}</h2><span className="kitchen-count">{records.length}</span></div>{records.length?records.map(o=><article className="kitchen-ticket" key={o.id}><div className="section-header"><strong>#{o.id.slice(0,8)}</strong><StatusBadge status={o.payment_status}/></div><p>{o.customer_name}</p><p className="small muted">{new Date(o.created_at).toLocaleTimeString()}</p><strong>{money(o.total)}</strong>{col.action&&<button className="button" disabled={Boolean(busy)||(col.action==="ACCEPTED"&&o.payment_status!=="PAID")} onClick={()=>transition(o,col.action)}>{busy===o.id?"Updating...":col.button}</button>}{col.status==="READY"&&<p className="small muted">{o.rider_id?"Rider assigned":"Waiting for dispatch"}</p>}<Link className="text-link" to={"/restaurant/orders/"+o.id}>Order details <ArrowRight size={15}/></Link></article>):<div className="empty">{queue.loading?"Loading...":"No orders"}</div>}</section>;})}</div>
 <div className="section-header"><button className="button secondary" disabled={offset===0||queue.loading} onClick={()=>setOffset(v=>Math.max(0,v-100))}>Previous</button><span className="small muted">Queue page {Math.floor(offset/100)+1}</span><button className="button secondary" disabled={queue.loading||!queue.data||queue.data.orders.length<100} onClick={()=>setOffset(v=>v+100)}>Next</button></div>
 </div>;
}
