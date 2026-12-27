import {Link} from "react-router-dom";
import useAuth from "../hooks/useAuth.js";
import {rolePath} from "../utils/roleRoutes.js";
import StatusBadge from "./common/StatusBadge.jsx";
import {money} from "../utils/formatters.js";
export default function OrderCard({order}){const {actor}=useAuth();return <Link className="order-card" to={rolePath(actor?.role,"orders/"+order.id)}><div><strong>Order #{order.id.slice(0,8)}</strong><p className="small muted">{order.id}</p></div><div className="order-meta">{order.total!=null&&<strong>{money(order.total)}</strong>}<StatusBadge status={order.status}/></div></Link>;}
