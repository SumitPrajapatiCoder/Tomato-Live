import {Outlet,Link} from "react-router-dom";
import Brand from "../components/Brand.jsx";
export default function AuthLayout(){return <main className="auth-layout"><Brand/><Link className="text-link" to="/">Back to overview</Link><Outlet/></main>;}
