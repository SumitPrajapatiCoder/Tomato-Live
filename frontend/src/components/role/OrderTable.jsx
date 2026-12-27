import {Link} from "react-router-dom";
import StatusBadge from "../common/StatusBadge.jsx";
import {money} from "../../utils/formatters.js";
import {rolePath} from "../../utils/roleRoutes.js";
export default function OrderTable({orders,role}){
 if(!orders?.length)return <div className="empty">No orders found.</div>;
 return <div className="table-scroll"><table className="role-table"><thead><tr><th>Order</th><th>Status</th><th>Payment</th><th>Total</th><th>Rider</th></tr></thead><tbody>{orders.map(o=><tr key={o.id}><td><Link className="text-link" title={o.id} to={rolePath(role,"orders/"+o.id)}>#{o.id.slice(0,8)}</Link></td><td><StatusBadge status={o.status}/></td><td><StatusBadge status={o.payment_status}/></td><td>{money(o.total)}</td><td>{o.rider_id?o.rider_id.slice(0,8):"Unassigned"}</td></tr>)}</tbody></table></div>;
}
