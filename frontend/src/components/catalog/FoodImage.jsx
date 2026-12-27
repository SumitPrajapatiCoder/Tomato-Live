import {useState} from "react";
import {Pizza,Flame,Sandwich,CupSoda,CakeSlice,Utensils,CookingPot} from "lucide-react";
const icons={Pizza:Pizza,Burgers:Sandwich,Biryani:CookingPot,Indian:Utensils,Snacks:Flame,Desserts:CakeSlice,Drinks:CupSoda,Other:Utensils};
export default function FoodImage({item}){
 const [failed,setFailed]=useState(false),Icon=icons[item.category]||Utensils;
 return <div className={"food-image food-"+item.category.toLowerCase()}>{item.image_url&&!failed?<img src={item.image_url} alt={item.name} loading="lazy" referrerPolicy="no-referrer" onError={()=>setFailed(true)}/>:<Icon size={51} strokeWidth={1.4}/>}</div>;
}
