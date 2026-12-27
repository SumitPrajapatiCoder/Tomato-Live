import {Navigate,Outlet,Link,useLocation} from "react-router-dom";
import useAuth from "../hooks/useAuth.js";
import {roleHome} from "../utils/roleRoutes.js";
export default function RoleGate({role}){
 const {actor}=useAuth(),location=useLocation();
 if(!actor)return <Navigate to="/login" replace state={{from:location.pathname}}/>;
 if(actor.role!==role)return <main className="auth-layout"><section className="panel auth-card"><h1>Access restricted</h1><p>This workspace is reserved for {role} accounts. Your current account is {actor.role}.</p><Link className="button" to={roleHome(actor.role)}>Go to my workspace</Link><Link className="text-link" to="/login">Switch account</Link></section></main>;
 return <Outlet/>;
}
