import {Link} from "react-router-dom";
import {Users,Bike,Store,Package,CheckCircle,CreditCard,Clock,ArrowRight} from "lucide-react";
import useAuth from "../../hooks/useAuth.js";
import usePolling from "../../hooks/usePolling.js";
import {adminSummary} from "../../services/adminService.js";
import MetricTile from "../../components/role/MetricTile.jsx";
import DispatchZones from "../../components/ops/DispatchZones.jsx";
import OrderTable from "../../components/role/OrderTable.jsx";
import Notice from "../../components/common/Notice.jsx";
export default function AdminDashboard(){
 const {actor}=useAuth(),{data,error,loading,refresh}=usePolling(s=>adminSummary(actor.token,s),actor.id,10000);
 return <div className="role-page admin-page">
 <div className="role-page-heading"><div><h1>Platform overview</h1><p className="muted">Accounts, orders and live delivery activity.</p></div><button className="button secondary" onClick={refresh}>Refresh</button></div>
 <Notice kind="error">{error}</Notice>
 <div className="admin-people-grid">
 <MetricTile icon={Users} title="Customers" value={data?.users.customer}><Link className="text-link" to="/admin/customers">View customers <ArrowRight size={15}/></Link></MetricTile>
 <MetricTile icon={Bike} title="Delivery riders" value={data?.users.rider} note={data?data.online_riders+" currently online":undefined}><Link className="text-link" to="/admin/riders">View riders <ArrowRight size={15}/></Link></MetricTile>
 <MetricTile icon={Store} title="Restaurants" value={data?.users.restaurant}><Link className="text-link" to="/admin/restaurants">View restaurants <ArrowRight size={15}/></Link></MetricTile>
 </div>
 <section className="role-section"><div className="section-header"><h2>Order activity</h2><Link className="text-link" to="/admin/orders">All orders <ArrowRight size={15}/></Link></div><div className="admin-order-grid">
 {[[Package,"Total","total"],[Clock,"Active","active"],[CheckCircle,"Delivered","delivered"],[CreditCard,"Paid","paid"]].map(([Icon,title,key])=><div className="admin-order-metric" key={key}><Icon size={20}/><span>{title}</span><strong>{data?.orders?.[key]??"—"}</strong></div>)}
 </div><div className="small muted">Cancelled orders: {data?.orders.cancelled??"—"}</div></section>
 <DispatchZones actor={actor}/><section className="role-section"><h2>Active order diagnostics</h2>{data&&Object.keys(data.delay_reasons||{}).length?<div className="details">{Object.entries(data.delay_reasons).map(([reason,count])=><div key={reason}><dt>{reason.replaceAll("_"," ")}</dt><dd>{count}</dd></div>)}</div>:<div className="empty">No active orders to classify.</div>}</section><section className="role-section"><div className="section-header"><h2>Recent orders</h2><Link className="text-link" to="/admin/orders">View all</Link></div>{loading?<div className="empty">Loading orders...</div>:<OrderTable orders={data?.recent_orders} role="admin"/>}</section>
 </div>;
}
