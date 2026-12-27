export default function Notice({children,kind="info"}){return children?<div role={kind==="error"?"alert":"status"} className={"notice "+kind}>{children}</div>:null;}
