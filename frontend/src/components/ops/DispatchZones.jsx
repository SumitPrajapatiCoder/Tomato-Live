import usePolling from "../../hooks/usePolling.js";
import {dispatchZones} from "../../services/bonusService.js";
import Notice from "../common/Notice.jsx";
export default function DispatchZones({actor}){
 const {data,error,loading,refresh}=usePolling(s=>dispatchZones(actor.token,s),actor.id,15000);
 return <section className="role-section"><div className="section-header"><h2>Dispatch demand and supply</h2><button className="button secondary" onClick={refresh}>Refresh</button></div><Notice kind="error">{error}</Notice>{data&&<div className="button-row"><span className={"badge "+(data.batching_enabled?"good":"")}>Route batching {data.batching_enabled?"ON":"OFF"}</span><span className={"badge "+(data.surge_enabled?"good":"")}>Surge scoring {data.surge_enabled?"ON":"OFF"}</span></div>}
 {data?.zones?.length?<div className="table-scroll"><table className="role-table"><thead><tr><th>Zone</th><th>Unreserved ready orders</th><th>Available online riders</th><th>Demand pressure</th></tr></thead><tbody>{data.zones.map(z=><tr key={z.zone}><td>{z.zone}</td><td>{z.ready_orders}</td><td>{z.available_riders}</td><td>{z.pressure_ratio.toFixed(2)}</td></tr>)}</tbody></table></div>:<div className="empty">{loading?"Computing live zones…":"No current demand or available riders."}</div>}
 <p className="small muted">Pressure = unreserved ready orders ÷ max(1, available riders). Zone grid uses latitude/longitude. Surge scoring affects dispatch preference only, not product prices.</p></section>;
}
