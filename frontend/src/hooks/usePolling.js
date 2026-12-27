import {useEffect,useState,useCallback} from "react";
// A new poll starts only after the preceding request completes.
export default function usePolling(fetcher,key,interval=0,enabled=true){
  const [data,setData]=useState(null),[error,setError]=useState(""),[loading,setLoading]=useState(false),[revision,setRevision]=useState(0);
  const refresh=useCallback(()=>setRevision(v=>v+1),[]);
  useEffect(()=>{
    let stop=false,timer;const ctrl=new AbortController();
    if(!enabled){setData(null);setError("");setLoading(false);return;}
    setData(null);setError("");setLoading(true);
    async function run(){
      try{const result=await fetcher(ctrl.signal);if(!stop){setData(result);setError("");}}
      catch(e){if(!stop&&e.name!=="AbortError")setError(e.message);}
      finally{if(!stop){setLoading(false);if(interval>0)timer=setTimeout(run,interval);}}
    }
    run();return()=>{stop=true;clearTimeout(timer);ctrl.abort();};
  },[key,interval,enabled,revision]);
  return {data,error,loading,refresh};
}
