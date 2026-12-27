import {Link} from "react-router-dom";
import {Package,Truck,CheckCircle2,Radio,CreditCard} from "lucide-react";
import PageHeader from "../components/common/PageHeader.jsx";
import Notice from "../components/common/Notice.jsx";
import StatCard from "../components/StatCard.jsx";
import OrderCard from "../components/OrderCard.jsx";
import useAuth from "../hooks/useAuth.js";
import usePolling from "../hooks/usePolling.js";
import {getSummary} from "../services/dashboardService.js";
function Summary({actor}){
 const {data,error,loading,refresh}=usePolling(signal=>getSummary(actor.token,signal),actor.id,10000);
 const stats=data?.counts;
 return <><PageHeader title={"Overview"} description={"Signed in as "+(actor.name||actor.role)+". Data is refreshed from PostgreSQL every 10 seconds."}><div className="button-row">{["customer","admin"].includes(actor.role)&&<Link className="button" to="/orders/create">Create order</Link>}<button className="button secondary" onClick={refresh}>Refresh</button></div></PageHeader>
 <Notice kind="error">{error}</Notice>
 {stats?<><div className="stats"><StatCard icon={Package} label="Total orders" value={stats.total}/><StatCard icon={Truck} label="Active orders" value={stats.active}/><StatCard icon={CheckCircle2} label="Delivered" value={stats.delivered}/><StatCard icon={CreditCard} label="Paid orders" value={stats.paid}/>{actor.role==="rider"&&<StatCard icon={Radio} label="Pending offers" value={data.pending_offers}/>}</div>{actor.role==="rider"&&<Notice kind={data.online?"success":"info"}>{data.online?"You are online for dispatch.":"You are offline. Enable live location on the Riders page."}</Notice>}<section className="panel"><div className="section-header"><h2>Recent orders</h2><Link className="text-link" to="/orders">View all orders</Link></div>{data.recent_orders.length?data.recent_orders.map(o=><OrderCard key={o.id} order={o}/>):<div className="empty">No orders for this account yet.</div>}</section></>:loading?<div className="empty">Loading dashboard...</div>:null}
 <div className="two-grid"><Link className="quick-link" to="/tracking"><Truck/><div><strong>Live tracking</strong><p className="muted small">Follow actual delivery events.</p></div></Link>{actor.role==="rider"&&<Link className="quick-link" to="/dispatch"><Radio/><div><strong>Dispatch offers</strong><p className="muted small">Check available jobs.</p></div></Link>}</div></>;
}
export default function Dashboard(){const {actor}=useAuth();return actor?<Summary key={actor.id} actor={actor}/>:<><PageHeader title="Overview"/><section className="welcome"><div><h2>Welcome to Tomato Live</h2><p>Sign in or register to see your real orders and delivery operations.</p><Link className="button" to="/login">Sign in or register</Link></div><Truck size={88} strokeWidth={1.3}/></section></>;}
