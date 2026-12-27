import {Menu,LogOut} from "lucide-react";
import {Link} from "react-router-dom";
import {useRiderLocation} from "../context/RiderLocationContext.jsx";
import useAuth from "../hooks/useAuth.js";
export default function Header({open,toggle}){
  const {actor,logout}=useAuth(); const gps=useRiderLocation();
  return <header className="header"><button className="icon-button mobile-menu" onClick={toggle} aria-expanded={open} aria-label="Toggle menu"><Menu/></button><strong>Delivery operations</strong><div className="header-right">{gps.active&&<button className="button secondary small" onClick={gps.stop}>Stop GPS</button>}{actor?<><Link className="actor" to="/login">{actor.name||actor.role}</Link><button className="icon-button" onClick={logout} aria-label="Disconnect actor"><LogOut size={20}/></button></>:<Link className="button secondary" to="/login">Sign in</Link>}</div></header>;
}
