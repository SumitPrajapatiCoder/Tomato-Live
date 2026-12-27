import {useState} from "react";
import {Lock,Unlock,Trash2,ShieldCheck} from "lucide-react";
import {moderate} from "../../services/opsService.js";
import Notice from "../common/Notice.jsx";
export default function AccountModeration({user,token,audit,onRefresh}){
 const [reason,setReason]=useState(""),[busy,setBusy]=useState(false),[error,setError]=useState(""),[message,setMessage]=useState("");
 const state=user.account_state||"ACTIVE";
 async function act(action){setError("");setMessage("");if(reason.trim().length<3){setError("Enter a reason of at least 3 characters.");return;}
 if(action==="delete"&&!window.confirm("Delete this account? It will be permanently disabled; past order and payment records will remain."))return;
 setBusy(true);try{const r=await moderate(token,user.id,{action,reason:reason.trim()});setMessage("Account is now "+r.account_state.toLowerCase()+".");setReason("");onRefresh();}catch(e){setError(e.message);}finally{setBusy(false);}}
 return <section className="role-section"><div className="section-header"><h2>Account access</h2><span className={"badge "+(state==="ACTIVE"?"good":"bad")}>{state}</span></div><Notice kind="error">{error}</Notice><Notice kind="success">{message}</Notice>
 {state!=="DELETED"?<><p className="muted">Block or delete revokes existing sessions. Active orders must be resolved first. Unlock restores sign-in; old tokens stay revoked.</p><label>Reason<textarea rows={2} maxLength={500} value={reason} onChange={e=>setReason(e.target.value)}/></label><div className="button-row">{state==="ACTIVE"?<button className="button secondary" disabled={busy} onClick={()=>act("block")}><Lock size={16}/>Block account</button>:<button className="button" disabled={busy} onClick={()=>act("unlock")}><Unlock size={16}/>Unlock account</button>}<button className="button danger-button" disabled={busy} onClick={()=>act("delete")}><Trash2 size={16}/>Delete account</button></div></>:<Notice>This account is deleted. Historical records are retained and sign-in is permanently disabled.</Notice>}
 <h2>Moderation history</h2>{audit?.length?<div className="table-scroll"><table className="role-table"><thead><tr><th>Time</th><th>Change</th><th>Reason</th><th>Admin</th></tr></thead><tbody>{audit.map(a=><tr key={a.id}><td>{new Date(a.created_at).toLocaleString()}</td><td>{a.previous_state} → {a.new_state}</td><td className="wrap-cell">{a.reason}</td><td title={a.admin_id}>{a.admin_id.slice(0,8)}</td></tr>)}</tbody></table></div>:<div className="empty"><ShieldCheck size={23}/>No moderation actions recorded.</div>}
 </section>;
}
