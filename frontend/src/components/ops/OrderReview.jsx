import {useState} from "react";
import {Star} from "lucide-react";
import {getReview,submitReview} from "../../services/opsService.js";
import usePolling from "../../hooks/usePolling.js";
import Notice from "../common/Notice.jsx";
export function Rating({value}){return <span className="review-stars" aria-label={value+" out of 5"}>{[1,2,3,4,5].map(n=><Star key={n} size={16} fill={n<=value?"currentColor":"none"}/>)}</span>;}
export default function OrderReview({actor,order}){
 const [restaurant,setRestaurant]=useState(5),[rider,setRider]=useState(5),[comment,setComment]=useState(""),[busy,setBusy]=useState(false),[error,setError]=useState("");
 const {data,error:loadError,loading,refresh}=usePolling(s=>getReview(actor.token,order.id,s),actor.id+":"+order.id,0,order.status==="DELIVERED");
 if(order.status!=="DELIVERED")return null;
 async function send(e){e.preventDefault();setBusy(true);setError("");try{await submitReview(actor.token,order.id,{restaurant_rating:restaurant,rider_rating:data.has_rider?rider:null,comment:comment.trim()});refresh();}catch(e){setError(e.message);}finally{setBusy(false);}}
 return <section className="role-section"><h2>Delivery feedback</h2><Notice kind="error">{error||loadError}</Notice>{loading?<div className="empty">Loading feedback...</div>:data?.review?<><div className="button-row">Restaurant <Rating value={data.review.restaurant_rating}/></div>{data.review.rider_rating!=null&&<div className="button-row">Rider <Rating value={data.review.rider_rating}/></div>}<p>{data.review.comment||"No comment provided."}</p><span className="muted small">{new Date(data.review.created_at).toLocaleString()}</span></>:data?.can_review?<form className="form-stack" onSubmit={send}><label>Restaurant rating<select value={restaurant} onChange={e=>setRestaurant(Number(e.target.value))}>{[5,4,3,2,1].map(n=><option key={n} value={n}>{n} / 5</option>)}</select></label>{data.has_rider&&<label>Delivery rider rating<select value={rider} onChange={e=>setRider(Number(e.target.value))}>{[5,4,3,2,1].map(n=><option key={n} value={n}>{n} / 5</option>)}</select></label>}<label>Feedback<textarea rows={3} maxLength={1000} value={comment} onChange={e=>setComment(e.target.value)} placeholder="Tell us how your order went"/></label><button className="button" disabled={busy}>{busy?"Submitting...":"Submit feedback"}</button></form>:!loadError&&<div className="empty">No feedback yet.</div>}</section>;
}
