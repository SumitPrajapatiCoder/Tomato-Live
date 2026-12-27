import {useState} from "react";
import {Link} from "react-router-dom";
import {Bike,Radio,MapPin,CheckCircle,ArrowRight,Navigation,Package} from "lucide-react";
import useAuth from "../../hooks/useAuth.js";
import {useRiderLocation} from "../../context/RiderLocationContext.jsx";
import usePolling from "../../hooks/usePolling.js";
import {getSummary} from "../../services/dashboardService.js";
import {riderJobs} from "../../services/workspaceService.js";
import Notice from "../../components/common/Notice.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import MetricTile from "../../components/role/MetricTile.jsx";
import RoutePlan from "../../components/ops/RoutePlan.jsx";
import {money} from "../../utils/formatters.js";
export default function RiderDashboard(){
 const {actor}=useAuth(),gps=useRiderLocation(),[offset,setOffset]=useState(0);
 const metrics=usePolling(s=>getSummary(actor.token,s),actor.id,5000),jobs=usePolling(s=>riderJobs(actor.token,offset,s),actor.id+":"+offset,5000);
 const online=metrics.data?.online;
 return <div className="role-page rider-page"><section className="rider-hero"><div><p className="role-eyebrow">Delivery workspace</p><h1>Ready for your next delivery, {actor.name||"rider"}?</h1><p>Go online to receive nearby delivery offers.</p><div className="button-row"><button className="button" onClick={gps.active?gps.stop:gps.start}><Navigation size={18}/>{gps.active?"Stop GPS sharing":"Enable GPS sharing"}</button><Link className="button secondary" to="/rider/dispatch">Open offers</Link></div></div><div className="rider-availability"><Bike size={42}/><span className={"presence-dot "+(online?"is-online":"")}/><strong>{online?"Online":online===false?"Offline":"Checking..."}</strong><span>{gps.active?"Automatic GPS enabled":"Location sharing off"}</span></div></section>
 <Notice kind="error">{gps.error||metrics.error||jobs.error}</Notice><div className="role-metrics"><MetricTile icon={Radio} title="Pending offers" value={metrics.data?.pending_offers}><Link className="text-link" to="/rider/dispatch">View offers</Link></MetricTile><MetricTile icon={Package} title="Active deliveries" value={metrics.data?.counts.active}/><MetricTile icon={CheckCircle} title="Delivered" value={metrics.data?.counts.delivered}/></div>
 <RoutePlan actor={actor}/><section className="role-section"><div className="section-header"><h2>My active deliveries</h2><button className="button secondary" onClick={jobs.refresh}>Refresh</button></div>{jobs.data?.orders?.length?jobs.data.orders.map(o=><article className="delivery-card" key={o.id}><div><span className="small muted">Pickup</span><h2>{o.restaurant_name}</h2><p className="small muted">Order #{o.id.slice(0,8)} · {money(o.total)}</p></div><StatusBadge status={o.status}/><div className="delivery-coords"><MapPin size={19}/><div><span className="small muted">Pickup coordinates</span><strong>{o.pickup.lat.toFixed(4)}, {o.pickup.lng.toFixed(4)}</strong></div></div><div className="button-row"><Link className="button" to={"/rider/orders/"+o.id}>Manage delivery <ArrowRight size={17}/></Link><Link className="button secondary" to={"/rider/orders/"+o.id+"/track"}>Track</Link></div></article>):<div className="empty">{jobs.loading?"Loading assignments...":"No active deliveries. Accept an offer when you are online."}</div>}{jobs.data&&<div className="section-header"><button className="button secondary" disabled={!offset||jobs.loading} onClick={()=>setOffset(v=>v-100)}>Previous</button><button className="button secondary" disabled={jobs.loading||jobs.data.orders.length<100} onClick={()=>setOffset(v=>v+100)}>Next</button></div>}</section></div>;
}
