import {Link} from "react-router-dom";
import {MapPin,PackageCheck,Navigation} from "lucide-react";
import usePolling from "../../hooks/usePolling.js";
import {riderPlan} from "../../services/bonusService.js";
import Notice from "../common/Notice.jsx";
export default function RoutePlan({actor}){
 const {data,error,loading,refresh}=usePolling(s=>riderPlan(actor.token,actor.id,s),actor.id,5000);
 return <section className="role-section"><div className="section-header"><h2>Suggested delivery sequence</h2><button className="button secondary" onClick={refresh}>Refresh</button></div><Notice kind="error">{error}</Notice>{data&&<div className="button-row"><span className={"badge "+(data.batching_enabled?"good":"")}>Batching {data.batching_enabled?"ON":"OFF"}</span><span className={"badge "+(data.surge_enabled?"good":"")}>Demand-aware {data.surge_enabled?"ON":"OFF"}</span>{data.route_distance_km!=null&&<span className="small muted">Estimated {data.route_distance_km.toFixed(2)} km</span>}</div>}
 {data?.stops?.length?<ol className="route-stops">{data.stops.map((s,i)=><li key={s.order_id+":"+s.kind}><span className="stop-index">{i+1}</span><div><strong>{s.kind==="pickup"?"Collect order":"Deliver order"}</strong><p className="small muted">{s.lat.toFixed(5)}, {s.lng.toFixed(5)} · ~{Math.max(1,Math.ceil(s.eta_seconds/60))} min from current position</p><Link className="text-link" to={"/rider/orders/"+s.order_id}>Order #{s.order_id.slice(0,8)}</Link></div>{s.kind==="pickup"?<MapPin size={20}/>:<PackageCheck size={20}/>}</li>)}</ol>:<div className="empty"><Navigation size={25}/>{loading?"Planning route…":data?.active_orders?"Send a fresh GPS ping to compute your route.":"No current route."}</div>}
 <p className="small muted">Indicative order sequence using coordinates and assumed speed. Follow legal roads; traffic and wait times are not modelled.</p></section>;
}
