import {Link,useParams} from "react-router-dom";
import {ArrowLeft,UserRound,Package,CheckCircle,Clock,CreditCard} from "lucide-react";
import useAuth from "../../hooks/useAuth.js";
import usePolling from "../../hooks/usePolling.js";
import {adminUser} from "../../services/adminService.js";
import {isUuid} from "../../utils/formatters.js";
import Notice from "../../components/common/Notice.jsx";
import MetricTile from "../../components/role/MetricTile.jsx";
import OrderTable from "../../components/role/OrderTable.jsx";
import AccountModeration from "../../components/ops/AccountModeration.jsx";
const back={customer:"customers",rider:"riders",restaurant:"restaurants"};
export default function AdminUserDetails(){
 const {id}=useParams(),{actor}=useAuth(),valid=isUuid(id);
 const {data,loading,error,refresh}=usePolling(s=>adminUser(id,actor.token,s),actor.id+":"+id,10000,valid);
 const u=data?.user;
 return <div className="role-page admin-page"><Link className="text-link" to={u?"/admin/"+back[u.role]:"/admin"}><ArrowLeft size={16}/>Back to {u?back[u.role]:"overview"}</Link>
 <Notice kind="error">{!valid?"Invalid account UUID":error}</Notice>
 {u?<><div className="admin-profile"><span className="profile-avatar"><UserRound size={32}/></span><div><p className="small muted">{u.role[0].toUpperCase()+u.role.slice(1)} account</p><h1>{u.name}</h1><p className="muted">{u.email||"Test actor — no registered email"}</p></div><button className="button secondary" onClick={refresh}>Refresh</button></div>
 <div className="role-metrics"><MetricTile icon={Package} title="Total orders" value={u.total_orders}/><MetricTile icon={Clock} title="Active" value={u.active_orders}/><MetricTile icon={CheckCircle} title="Delivered" value={u.delivered_orders}/><MetricTile icon={CreditCard} title="Paid" value={u.paid_orders}/></div>
 <section className="role-section"><h2>Account details</h2><dl className="details"><div><dt>Account ID</dt><dd>{u.id}</dd></div><div><dt>Role</dt><dd>{u.role}</dd></div><div><dt>Email</dt><dd>{u.email||"Not registered"}</dd></div><div><dt>Created at</dt><dd>{new Date(u.created_at).toLocaleString()}</dd></div><div><dt>Account type</dt><dd>{u.account_type}</dd></div>{u.role==="rider"&&<><div><dt>Availability</dt><dd><span className="online-pill"><span className={"presence-dot "+(u.online?"is-online":"")}/>{u.online?"Online":"Offline"}</span></dd></div><div><dt>Delivery capacity</dt><dd>{u.capacity}</dd></div></>}</dl></section>
 <AccountModeration key={u.id} user={u} token={actor.token} audit={data.audit} onRefresh={refresh}/>
 <section className="role-section"><h2>Recent orders</h2><OrderTable orders={data.recent_orders} role="admin"/></section></>:valid&&!error&&<div className="empty">{loading?"Loading account...":"No account found."}</div>}</div>;
}
