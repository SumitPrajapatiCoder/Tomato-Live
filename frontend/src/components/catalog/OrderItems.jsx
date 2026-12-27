import {useState} from "react";
import {orderItems,demoPayment} from "../../services/catalogService.js";
import usePolling from "../../hooks/usePolling.js";
import {money} from "../../utils/formatters.js";
import Notice from "../common/Notice.jsx";
export default function OrderItems({actor,order,onPaid}){
 const {data,error,loading}=usePolling(s=>orderItems(actor.token,order.id,s),actor.id+":"+order.id,0),[busy,setBusy]=useState(false),[payError,setPayError]=useState("");
 async function pay(){setBusy(true);setPayError("");try{await demoPayment(actor.token,order.id);onPaid();}catch(e){setPayError(e.message);}finally{setBusy(false);}}
 if(loading)return <div className="empty">Loading order items…</div>;
 if(error)return <Notice kind="error">{error}</Notice>;
 if(!data?.items?.length)return null;
 return <section className="panel"><h2>Ordered dishes</h2><div className="table-scroll"><table className="role-table"><thead><tr><th>Item</th><th>Qty</th><th>Unit price</th><th>Subtotal</th></tr></thead><tbody>{data.items.map(i=><tr key={i.id}><td>{i.name}</td><td>{i.quantity}</td><td>{money(i.unit_price)}</td><td>{money(i.subtotal)}</td></tr>)}</tbody></table></div>{data.delivery_address&&<p><strong>Delivery address:</strong> {data.delivery_address}</p>}
 {data.demo_payment_enabled&&order.payment_status!=="PAID"&&order.status!=="CANCELLED"&&<><Notice>This is a test payment. No real money will be charged.</Notice><button className="button" disabled={busy} onClick={pay}>{busy?"Processing…":"Simulate payment · "+money(order.total)}</button><Notice kind="error">{payError}</Notice></>}</section>;
}
