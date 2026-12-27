import {useState} from "react";
import {Outlet,Link} from "react-router-dom";
import {ChefHat,LayoutDashboard,ClipboardList,CreditCard,MapPin,MessageCircle,Menu,X,Utensils} from "lucide-react";
import RoleNav from "../components/role/RoleNav.jsx";
import AccountMenu from "../components/role/AccountMenu.jsx";
const nav=[{to:"/restaurant",label:"Kitchen board",icon:LayoutDashboard,end:true},{to:"/restaurant/menu",label:"Manage menu",icon:Utensils},{to:"/restaurant/orders",label:"Order history",icon:ClipboardList},{to:"/restaurant/payments",label:"Payments",icon:CreditCard},{to:"/restaurant/tracking",label:"Track delivery",icon:MapPin},{to:"/restaurant/feedback",label:"Feedback",icon:MessageCircle},{to:"/restaurant/support",label:"Support",icon:MessageCircle}];
export default function RestaurantLayout(){
 const [open,setOpen]=useState(false);
 return <div className="restaurant-shell">
 <aside className={"restaurant-rail "+(open?"rail-open":"")}><Link className="role-brand kitchen-brand" to="/restaurant"><ChefHat size={28}/><span>Tomato Kitchen<br/><small>Restaurant workspace</small></span></Link><button className="role-icon rail-close" aria-label="Close menu" onClick={()=>setOpen(false)}><X/></button><RoleNav items={nav} close={()=>setOpen(false)}/><Link className="rail-link" to="/login">Switch account</Link></aside>
 {open&&<button className="role-overlay" aria-label="Close menu" onClick={()=>setOpen(false)}/>}
 <div className="restaurant-content"><header className="role-top kitchen-top"><button className="role-icon rail-toggle" aria-label="Open menu" onClick={()=>setOpen(true)}><Menu/></button><div><strong>Kitchen operations</strong><small>Restaurant workspace</small></div><AccountMenu/></header><main className="restaurant-main"><Outlet/></main><footer className="role-footer">Tomato Kitchen <span>Order preparation</span></footer></div>
 </div>;
}
