import {Outlet,Link} from "react-router-dom";
import {Bike,Home,Radio,MapPin,Package,MessageCircle,Navigation} from "lucide-react";
import RoleNav from "../components/role/RoleNav.jsx";
import AccountMenu from "../components/role/AccountMenu.jsx";
import {useRiderLocation} from "../context/RiderLocationContext.jsx";
const nav=[{to:"/rider",label:"Home",icon:Home,end:true},{to:"/rider/dispatch",label:"Offers",icon:Radio},{to:"/rider/riders",label:"Location",icon:Navigation},{to:"/rider/orders",label:"Deliveries",icon:Package},{to:"/rider/tracking",label:"Tracking",icon:MapPin},{to:"/rider/feedback",label:"Feedback",icon:MessageCircle},{to:"/rider/support",label:"Support",icon:MessageCircle}];
export default function RiderLayout(){
 const gps=useRiderLocation();
 return <div className="rider-shell"><header className="rider-top"><Link to="/rider" className="role-brand rider-brand"><Bike size={29}/><span>Tomato Rider<br/><small>Delivery workspace</small></span></Link><div className="gps-indicator"><span className={"presence-dot "+(gps.active?"is-online":"")}/>{gps.active?"GPS enabled":"GPS off"}</div><AccountMenu/></header><div className="rider-body"><aside className="rider-nav"><RoleNav items={nav}/></aside><main className="rider-main"><Outlet/></main></div><footer className="role-footer">Tomato Rider <span>Delivery operations</span></footer></div>;
}
