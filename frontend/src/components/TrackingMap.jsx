import {useEffect,useRef} from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
const valid=p=>p&&Number.isFinite(p.lat)&&Number.isFinite(p.lng);
export default function TrackingMap({pickup,dropoff,rider}){
 const container=useRef(null),map=useRef(null),features=useRef(null),fitted=useRef(false),follow=useRef(null);
 useEffect(()=>{
   const instance=L.map(container.current,{zoomControl:true}).setView([0,0],2);
   L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',maxZoom:19}).addTo(instance);
   const group=L.layerGroup().addTo(instance);map.current=instance;features.current=group;
   const resize=new ResizeObserver(()=>instance.invalidateSize());resize.observe(container.current);
   return()=>{resize.disconnect();instance.remove();map.current=null;features.current=null;fitted.current=false;};
 },[]);
 useEffect(()=>{
   if(!map.current||!features.current)return;
   features.current.clearLayers();
   const points=[];
   for(const [point,color,label] of [[pickup,"#c93831","Pickup"],[dropoff,"#176d43","Drop-off"],[rider,"#2457c5","Rider"]]){
     if(!valid(point))continue;
     const coords=[point.lat,point.lng];points.push(coords);
     L.circleMarker(coords,{radius:9,color:"#fff",weight:3,fillColor:color,fillOpacity:1}).addTo(features.current).bindTooltip(label,{direction:"top",permanent:true,offset:[0,-10]});
   }
   if(points.length&&!fitted.current){map.current.fitBounds(L.latLngBounds(points),{padding:[55,55],maxZoom:15});fitted.current=true;}
   if(valid(rider)&&follow.current!==rider){follow.current=rider;}
 },[pickup,dropoff,rider]);
 return <><div className="tracking-map" ref={container} aria-label="Map showing real order and rider coordinates"/><div className="map-legend"><span><i className="pickup-dot"/>Pickup</span><span><i className="drop-dot"/>Drop-off</span>{valid(rider)&&<span><i className="rider-dot"/>Rider</span>}</div></>;
}
