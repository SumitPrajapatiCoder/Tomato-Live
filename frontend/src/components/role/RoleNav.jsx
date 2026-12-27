import {NavLink} from "react-router-dom";
export default function RoleNav({items,className="",close}){
 return <nav className={"role-nav "+className} aria-label="Workspace navigation">{items.map(({to,label,icon:Icon,end})=><NavLink key={to} to={to} end={end??false} onClick={close} className={({isActive})=>"role-nav-link"+(isActive?" active":"")}><Icon size={19}/><span>{label}</span></NavLink>)}</nav>;
}
