import {useState} from "react";
import {Link} from "react-router-dom";
import useAuth from "../hooks/useAuth.js";
import usePolling from "../hooks/usePolling.js";
import {listReviews} from "../services/opsService.js";
import {Rating} from "../components/ops/OrderReview.jsx";
import Notice from "../components/common/Notice.jsx";
export default function Feedback(){const {actor}=useAuth(),[offset,setOffset]=useState(0),{data,error,loading,refresh}=usePolling(s=>listReviews(actor.token,offset,s),actor.id+":"+offset,10000);
 return <div className="role-page"><div className="role-page-heading"><div><h1>Feedback</h1><p className="muted">{actor.role==="admin"?"All delivered-order feedback.":"Feedback for orders connected to your account."}</p></div><button className="button secondary" onClick={refresh}>Refresh</button></div><Notice kind="error">{error}</Notice><section className="role-section">{data?.reviews?.length?data.reviews.map(r=><article className="review-card" key={r.order_id}><div className="section-header"><Link className="text-link" to={"/"+actor.role+"/orders/"+r.order_id}>Order #{r.order_id.slice(0,8)}</Link><span className="small muted">{new Date(r.created_at).toLocaleDateString()}</span></div><div className="button-row">Restaurant <Rating value={r.restaurant_rating}/>{r.rider_rating!=null&&<>Rider <Rating value={r.rider_rating}/></>}</div><p>{r.comment||"No comment provided."}</p></article>):<div className="empty">{loading?"Loading reviews...":"No feedback found."}</div>}<div className="section-header"><button className="button secondary" disabled={!offset||loading} onClick={()=>setOffset(v=>Math.max(0,v-20))}>Previous</button><button className="button secondary" disabled={loading||!data||data.reviews.length<20} onClick={()=>setOffset(v=>v+20)}>Next</button></div></section></div>;
}
