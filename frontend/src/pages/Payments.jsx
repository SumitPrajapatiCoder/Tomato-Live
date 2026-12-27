import {useState} from "react";
import PageHeader from "../components/common/PageHeader.jsx";
import RequireActor from "../components/common/RequireActor.jsx";
import OrderLookup from "../components/common/OrderLookup.jsx";
import StatusBadge from "../components/common/StatusBadge.jsx";
import Notice from "../components/common/Notice.jsx";
import useAuth from "../hooks/useAuth.js";
import {getOrder} from "../services/orderService.js";
import {money} from "../utils/formatters.js";
function PaymentLookup({actor}){
 const [order,setOrder]=useState(null),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 async function lookup(id){setBusy(true);setOrder(null);setError("");try{setOrder(await getOrder(id,actor.token));}catch(e){setError(e.message);}finally{setBusy(false);}}
 return <section className="panel"><OrderLookup label="Check payment" busy={busy} onSubmit={lookup}/><Notice kind="error">{error}</Notice>{order&&<dl className="details"><div><dt>Order total</dt><dd>{money(order.total)}</dd></div><div><dt>Payment status</dt><dd><StatusBadge status={order.payment_status}/></dd></div></dl>}</section>;
}
export default function Payments(){const {actor}=useAuth();return <><PageHeader title="Payments" description="Inspect the recorded payment state for an order."/><RequireActor>{actor&&<PaymentLookup key={actor.id} actor={actor}/>}</RequireActor><Notice>Payment updates require a signed server-side webhook. The UI never collects card details or exposes the webhook secret.</Notice></>;}
