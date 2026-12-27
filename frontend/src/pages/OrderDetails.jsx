import {useEffect,useState} from "react";
import {Link,useParams} from "react-router-dom";
import PageHeader from "../components/common/PageHeader.jsx";
import RequireActor from "../components/common/RequireActor.jsx";
import Notice from "../components/common/Notice.jsx";
import StatusBadge from "../components/common/StatusBadge.jsx";
import OrderItems from "../components/catalog/OrderItems.jsx";
import OrderReview from "../components/ops/OrderReview.jsx";
import useAuth from "../hooks/useAuth.js";
import useOrders from "../hooks/useOrders.js";
import {getOrder,updateStatus} from "../services/orderService.js";
import {isUuid,money,nextStatuses} from "../utils/formatters.js";
function Details({id,actor}){
 const {remember}=useOrders(),[order,setOrder]=useState(null),[error,setError]=useState(""),[busy,setBusy]=useState(false),[reason,setReason]=useState(""),[version,setVersion]=useState(0);
 useEffect(()=>{const ctrl=new AbortController();setOrder(null);setError("");getOrder(id,actor.token,ctrl.signal).then(o=>{if(!ctrl.signal.aborted){setOrder(o);remember(o);}}).catch(e=>{if(!ctrl.signal.aborted)setError(e.message);});return()=>ctrl.abort();},[id,actor.token,version,remember]);
 async function change(status){setBusy(true);setError("");try{const result=await updateStatus(id,{status,...(status==="CANCELLED"&&reason.trim()?{reason:reason.trim()}:{})},actor.token);remember(result);setVersion(v=>v+1);}catch(e){setError(e.message);}finally{setBusy(false);}}
 const allowed=(nextStatuses[order?.status]||[]).filter(s=>actor.role==="admin"||(actor.role==="customer"&&order?.status==="PLACED"&&s==="CANCELLED")||(actor.role==="restaurant"&&["ACCEPTED","READY","CANCELLED"].includes(s))||(actor.role==="rider"&&["PICKED_UP","DELIVERED"].includes(s)));
 return <><Notice kind="error">{error}</Notice>{order?<><section className="panel"><div className="section-header"><h2>Order summary</h2><button className="button secondary" onClick={()=>setVersion(v=>v+1)}>Refresh</button></div><dl className="details"><div><dt>Status</dt><dd><StatusBadge status={order.status}/></dd></div><div><dt>Total</dt><dd>{money(order.total)}</dd></div><div><dt>Payment</dt><dd><StatusBadge status={order.payment_status}/></dd></div><div><dt>Assigned rider</dt><dd>{order.rider_id||"Not assigned"}</dd></div></dl></section><OrderItems key={id+":"+version} actor={actor} order={order} onPaid={()=>setVersion(v=>v+1)}/><OrderReview actor={actor} order={order}/>{allowed.length>0&&<section className="panel"><h2>Update status</h2><p className="muted">The backend requires payment before acceptance.</p>{allowed.includes("CANCELLED")&&<label>Cancellation reason (optional)<input value={reason} onChange={e=>setReason(e.target.value)}/></label>}<div className="button-row">{allowed.map(s=><button key={s} className="button" disabled={busy||(s==="ACCEPTED"&&order.payment_status!=="PAID")||(s==="PICKED_UP"&&!order.rider_id)} onClick={()=>change(s)}>{s.replaceAll("_"," ")}</button>)}</div></section>}</>:!error&&<div className="empty">Loading order...</div>}</>;
}
export default function OrderDetails(){const {id}=useParams(),{actor}=useAuth();return <><PageHeader title="Order details" description={id}><Link className="button secondary" to={"/orders/"+id+"/track"}>Track order</Link></PageHeader>{!isUuid(id)?<Notice kind="error">Invalid order UUID.</Notice>:<RequireActor>{actor&&<Details key={id+actor.id} id={id} actor={actor}/>}</RequireActor>}</>;}
