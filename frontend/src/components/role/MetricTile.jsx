export default function MetricTile({icon:Icon,title,value,note,children}){
 return <article className="metric-tile"><div className="metric-top"><span>{title}</span>{Icon&&<span className="metric-icon"><Icon size={19}/></span>}</div><strong>{value===null||value===undefined?"—":value}</strong>{note&&<p>{note}</p>}{children}</article>;
}
