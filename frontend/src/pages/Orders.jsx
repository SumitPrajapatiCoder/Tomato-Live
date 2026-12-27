import {useState} from "react";
import {Link,useNavigate} from "react-router-dom";
import PageHeader from "../components/common/PageHeader.jsx";
import OrderLookup from "../components/common/OrderLookup.jsx";
import OrderCard from "../components/OrderCard.jsx";
import RequireActor from "../components/common/RequireActor.jsx";
import Notice from "../components/common/Notice.jsx";
import useAuth from "../hooks/useAuth.js";
import usePolling from "../hooks/usePolling.js";
import {listOrders} from "../services/orderService.js";
function OrderList({actor}){
 const navigate=useNavigate(),[page,setPage]=useState(0),limit=20;
 const {data,error,loading,refresh}=usePolling(signal=>listOrders(actor.token,limit,page*limit,signal),actor.id+":"+page,10000);
 return <><section className="panel"><h2>Find order</h2><OrderLookup onSubmit={id=>navigate("/"+actor.role+"/orders/"+id)}/></section>
 <section className="panel"><div className="section-header"><h2>Database orders</h2><button className="button secondary" onClick={refresh}>Refresh</button></div><Notice kind="error">{error}</Notice>
 {loading?<div className="empty">Loading...</div>:data&&(data.orders.length?data.orders.map(o=><OrderCard key={o.id} order={o}/>):<div className="empty">No orders on this page.</div>)}
 <div className="section-header"><button className="button secondary" disabled={page===0||loading} onClick={()=>setPage(p=>p-1)}>Previous</button><span className="muted small">Page {page+1}</span><button className="button secondary" disabled={loading||!data||data.orders.length<limit} onClick={()=>setPage(p=>p+1)}>Next</button></div></section></>;
}
export default function Orders(){const {actor}=useAuth();return <><PageHeader title="Orders" description="Orders are fetched from PostgreSQL and scoped to your account.">{actor&&actor.role==="customer"&&<Link className="button" to="/customer">Browse menu</Link>}</PageHeader><RequireActor>{actor&&<OrderList key={actor.id} actor={actor}/>}</RequireActor></>;}
