import {useState} from "react";
import {Link} from "react-router-dom";
import {Search,ArrowRight,Users,Bike,Store} from "lucide-react";
import useAuth from "../../hooks/useAuth.js";
import usePolling from "../../hooks/usePolling.js";
import {adminUsers} from "../../services/adminService.js";
import Notice from "../../components/common/Notice.jsx";
const roles={customer:["Customers",Users],restaurant:["Restaurants",Store],rider:["Riders",Bike]};
export default function AdminUsers({role}){
 const {actor}=useAuth(),[draft,setDraft]=useState(""),[search,setSearch]=useState(""),[offset,setOffset]=useState(0);
 const {data,error,loading,refresh}=usePolling(s=>adminUsers(role,search,offset,actor.token,s),JSON.stringify([actor.id,role,search,offset]),10000);
 const [title,Icon]=roles[role];
 function submit(e){e.preventDefault();setOffset(0);setSearch(draft.trim());refresh();}
 return <div className="role-page admin-page">
 <div className="role-page-heading"><div><h1>{title}</h1><p className="muted">Search accounts and inspect their order history.</p></div><button className="button secondary" onClick={refresh}>Refresh</button></div>
 <Notice kind="error">{error}</Notice>
 <section className="role-section directory"><div className="directory-top"><div><span className="directory-icon"><Icon size={24}/></span><strong>{data?.total??"—"} {title.toLowerCase()}</strong></div><form className="directory-search" onSubmit={submit}><label className="sr-only" htmlFor="account-search">Search accounts</label><div className="search-input"><Search size={18}/><input id="account-search" placeholder="Name, email or UUID" value={draft} maxLength={150} onChange={e=>setDraft(e.target.value)}/></div><button className="button">Search</button>{search&&<button type="button" className="button secondary" onClick={()=>{setDraft("");setSearch("");setOffset(0);}}>Clear</button>}</form></div>
 {loading?<div className="empty">Loading accounts...</div>:data?.users?.length?<div className="table-scroll"><table className="role-table directory-table"><thead><tr><th>Account</th><th>Registered</th><th>Type</th><th>Account state</th><th>Orders</th><th>Active</th><th>Delivered</th>{role==="rider"&&<><th>Online</th><th>Capacity</th></>}<th>Details</th></tr></thead><tbody>{data.users.map(u=><tr key={u.id}><td><div className="account-cell"><span className="account-avatar">{u.name.slice(0,1).toUpperCase()}</span><div><strong>{u.name}</strong><span>{u.email||"No email (test actor)"}</span></div></div></td><td>{new Date(u.created_at).toLocaleDateString()}</td><td><span className="badge">{u.account_type==="registered"?"Registered":"Test actor"}</span></td><td><span className={"badge "+(u.account_state==="ACTIVE"?"good":"bad")}>{u.account_state}</span></td><td>{u.total_orders}</td><td>{u.active_orders}</td><td>{u.delivered_orders}</td>{role==="rider"&&<><td><span className="online-pill"><span className={"presence-dot "+(u.online?"is-online":"")}/>{u.online?"Online":"Offline"}</span></td><td>{u.capacity}</td></>}<td><Link className="text-link" to={"/admin/users/"+u.id}>Open <ArrowRight size={14}/></Link></td></tr>)}</tbody></table></div>:<div className="empty">{error?"Unable to load accounts.":"No matching accounts."}</div>}
 <div className="section-header"><button className="button secondary" disabled={offset===0||loading} onClick={()=>setOffset(v=>Math.max(0,v-20))}>Previous</button><span className="small muted">{data?.total?offset+1+"–"+Math.min(offset+20,data.total)+" of "+data.total:"0 results"}</span><button className="button secondary" disabled={loading||!data||offset+20>=data.total} onClick={()=>setOffset(v=>v+20)}>Next</button></div></section></div>;
}
