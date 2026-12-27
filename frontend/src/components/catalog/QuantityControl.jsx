import {Minus,Plus} from "lucide-react";
export default function QuantityControl({quantity,onAdd,onMinus,disabled=false}){
 return quantity?<div className="quantity-control"><button type="button" aria-label="Decrease quantity" onClick={onMinus} disabled={disabled}><Minus size={16}/></button><strong>{quantity}</strong><button type="button" aria-label="Increase quantity" onClick={onAdd} disabled={disabled||quantity>=99}><Plus size={16}/></button></div>:<button type="button" className="button food-add" onClick={onAdd} disabled={disabled}>Add <Plus size={15}/></button>;
}
