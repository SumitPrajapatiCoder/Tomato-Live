import {Link} from "react-router-dom";
import {LogOut,UserRound} from "lucide-react";
import useAuth from "../../hooks/useAuth.js";
import {useRiderLocation} from "../../context/RiderLocationContext.jsx";
export default function AccountMenu(){
 const {actor,logout}=useAuth(),gps=useRiderLocation();
 return <div className="role-account">{gps.active&&<button className="button secondary gps-stop" onClick={gps.stop}>Stop GPS</button>}<Link to="/login" className="account-link" title="Switch account"><UserRound size={18}/><span>{actor?.name||actor?.role}</span></Link><button className="role-icon" title="Sign out" aria-label="Sign out" onClick={logout}><LogOut size={19}/></button></div>;
}
