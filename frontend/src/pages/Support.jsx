import {useState} from "react";
import PageHeader from "../components/common/PageHeader.jsx";
import StatusBadge from "../components/common/StatusBadge.jsx";
import Notice from "../components/common/Notice.jsx";
import {askSupport} from "../services/supportService.js";
import useAuth from "../hooks/useAuth.js";
import RequireActor from "../components/common/RequireActor.jsx";
import {isUuid} from "../utils/formatters.js";
function SupportForm({actor}){
 const [id,setId]=useState(""),[question,setQuestion]=useState("Where is my order?"),[result,setResult]=useState(null),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 async function submit(e){e.preventDefault();setError("");setResult(null);if(!isUuid(id.trim())){setError("Invalid order UUID.");return;}setBusy(true);try{setResult(await askSupport(id.trim(),question.trim(),actor.token));}catch(e){setError(e.message);}finally{setBusy(false);}}
 return <><PageHeader title="Order support" description="Check order status, delay reason and estimated delivery time."/><section className="panel form-panel"><form className="form-stack" onSubmit={submit}><label>Order UUID<input required value={id} onChange={e=>setId(e.target.value)}/></label><label>Question<textarea rows="3" required value={question} onChange={e=>setQuestion(e.target.value)}/></label><button className="button" disabled={busy}>{busy?"Checking...":"Ask support"}</button></form><Notice kind="error">{error}</Notice></section>{result&&<section className="panel"><h2>Support response</h2>{result.answer&&<p>{result.answer}</p>}<span className="small muted">Source: live order data · {result.mode==="model_tool"?"model-selected tool":"local tool"}</span><dl className="details"><div><dt>Status</dt><dd><StatusBadge status={result.status}/></dd></div><div><dt>Delay reason</dt><dd>{result.delay_reason?.replaceAll("_"," ")||"Unavailable"}</dd></div><div><dt>Estimated delivery duration</dt><dd>{Number.isFinite(result.eta_seconds)?Math.ceil(result.eta_seconds/60)+" min":"Unavailable"}</dd></div></dl><p className="muted small">The estimate is distance-based, not a live traffic prediction.</p></section>}</>;
}

export default function Support(){const {actor}=useAuth();return <RequireActor>{actor&&<SupportForm key={actor.id} actor={actor}/>}</RequireActor>;}
