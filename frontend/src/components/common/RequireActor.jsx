import {Link} from "react-router-dom";
import useAuth from "../../hooks/useAuth.js";
import Notice from "./Notice.jsx";
export default function RequireActor({roles,children}){const {actor}=useAuth();return !actor||roles&&!roles.includes(actor.role)?<Notice>{!actor?"Connect an API actor first.":"This action requires "+roles.join(" or ")+"."} <Link to="/login" className="text-link">Connect or switch actor</Link></Notice>:children;}
