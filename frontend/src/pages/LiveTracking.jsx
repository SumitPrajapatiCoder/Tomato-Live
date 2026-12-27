import {useState} from "react";
import {useParams,useNavigate,Link} from "react-router-dom";
import PageHeader from "../components/common/PageHeader.jsx";
import OrderLookup from "../components/common/OrderLookup.jsx";
import StatusBadge from "../components/common/StatusBadge.jsx";
import Notice from "../components/common/Notice.jsx";
import RequireActor from "../components/common/RequireActor.jsx";
import EventFeed from "../components/EventFeed.jsx";
import TrackingMap from "../components/TrackingMap.jsx";
import useAuth from "../hooks/useAuth.js";
import useTracking from "../hooks/useTracking.js";
import {isUuid} from "../utils/formatters.js";
function Stream({id,actor}){
 const [enabled,setEnabled]=useState(true),{events,status,snapshot,error}=useTracking(id,enabled,actor.token);
 const rider=snapshot?.rider_location;
 return <><section className="panel"><div className="section-header"><h2>Delivery tracking</h2><StatusBadge status={status}/></div><Notice kind="error">{error}</Notice><div className="button-row"><button className="button secondary" onClick={()=>setEnabled(v=>!v)}>{enabled?"Disconnect":"Connect"}</button><Link className="text-link" to={"/orders/"+id}>Order details</Link></div>
 {snapshot&&<dl className="details"><div><dt>Order status</dt><dd><StatusBadge status={snapshot.status}/></dd></div><div><dt>Estimated duration</dt><dd>{Number.isFinite(snapshot.eta_seconds)?Math.ceil(snapshot.eta_seconds/60)+" min":"Unavailable"}</dd></div></dl>}
 {snapshot?.pickup&&snapshot?.dropoff?<><TrackingMap pickup={snapshot.pickup} dropoff={snapshot.dropoff} rider={rider}/>{!rider&&<Notice>{["DELIVERED","CANCELLED"].includes(snapshot.status)?"Delivery is complete or cancelled.":snapshot.rider_id?"Rider has no recent online location.":"Waiting for rider assignment."}</Notice>}<p className="muted small">Map tiles require internet. ETA is based on distance and assumed average speed, not road traffic.</p></>:<div className="empty">Waiting for the first authorized tracking snapshot...</div>}</section>
 <section className="panel"><h2>Live event history</h2><EventFeed events={events}/></section></>;
}
export default function LiveTracking(){const {id}=useParams(),navigate=useNavigate(),{actor}=useAuth();return <><PageHeader title="Live tracking" description="Follow real rider positions, status and ETA from the backend."/><RequireActor><section className="panel"><OrderLookup key={id||"new"} initial={id||""} label="Start tracking" onSubmit={value=>navigate("/orders/"+value+"/track")}/></section>{actor&&id&&(isUuid(id)?<Stream key={id+actor.id} id={id} actor={actor}/>:<Notice kind="error">Invalid order UUID.</Notice>)}</RequireActor></>;}
