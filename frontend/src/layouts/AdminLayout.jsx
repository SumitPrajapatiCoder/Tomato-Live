import {useState} from "react";
import {Outlet,Link} from "react-router-dom";
import {ShieldCheck,LayoutGrid,Users,Bike,Store,Package,CreditCard,MapPin,MessageSquare,Menu,X} from "lucide-react";
import RoleNav from "../components/role/RoleNav.jsx";
import AccountMenu from "../components/role/AccountMenu.jsx";
const management=[{to:"/admin",label:"Overview",icon:LayoutGrid,end:true},{to:"/admin/customers",label:"Customers",icon:Users},{to:"/admin/riders",label:"Riders",icon:Bike},{to:"/admin/restaurants",label:"Restaurants",icon:Store},{to:"/admin/orders",label:"Orders",icon:Package}];
const operations=[{to:"/admin/payments",label:"Payments",icon:CreditCard},{to:"/admin/tracking",label:"Tracking",icon:MapPin},{to:"/admin/feedback",label:"Feedback",icon:MessageSquare},{to:"/admin/support",label:"Support",icon:MessageSquare}];
export default function AdminLayout(){
 const [open,setOpen]=useState(false);
 return <div className="admin-shell"><aside className={"admin-rail "+(open?"rail-open":"")}><Link className="role-brand admin-brand" to="/admin"><ShieldCheck size={29}/><span>Tomato Admin<br/><small>Control center</small></span></Link><button className="role-icon rail-close" aria-label="Close menu" onClick={()=>setOpen(false)}><X/></button><span className="rail-heading">Management</span><RoleNav items={management} close={()=>setOpen(false)}/><span className="rail-heading">Operations</span><RoleNav items={operations} close={()=>setOpen(false)}/><Link className="rail-link" to="/login">Switch account</Link></aside>{open&&<button className="role-overlay" aria-label="Close menu" onClick={()=>setOpen(false)}/>}
 <div className="admin-content"><header className="role-top admin-top"><button className="role-icon rail-toggle" aria-label="Open menu" onClick={()=>setOpen(true)}><Menu/></button><div><strong>Platform administration</strong><small>Authenticated administrator</small></div><AccountMenu/></header><main className="admin-main"><Outlet/></main><footer className="role-footer">Tomato Live <span>Administration</span></footer></div></div>;
}
