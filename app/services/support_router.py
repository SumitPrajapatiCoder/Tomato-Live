"""Optional model-based tool selection, never free-form status generation."""
import logging,httpx
from app.config.settings import settings
logger=logging.getLogger(__name__)
TOOL_NAMES={"lookup_order","explain_delay"}
def local_tool(question):
    q=question.casefold()
    return "explain_delay" if any(s in q for s in ("late","delay","why","slow","der","dheri","wait","time","kab")) else "lookup_order"
async def choose_tool(question):
    default=local_tool(question)
    if not (settings.support_ai_enabled and settings.openai_api_key):
        return default,"local_tool"
    tools=[{"type":"function","function":{"name":name,"description":desc,"parameters":{"type":"object","properties":{},"additionalProperties":False},"strict":True}}
        for name,desc in [("lookup_order","Locate the current order"),("explain_delay","Explain current delivery delay")]]
    try:
        # Explicit opt-in only. Only the question is sent; no order UUID, address,
        # account data or location, and the model cannot choose another order ID.
        async with httpx.AsyncClient(timeout=7.0) as client:
            response=await client.post("https://api.openai.com/v1/chat/completions",
              headers={"Authorization":"Bearer "+settings.openai_api_key},
              json={"model":settings.openai_model,"messages":[{"role":"system","content":"Select exactly one order-support tool. No answer text."},{"role":"user","content":question}],
                "tools":tools,"tool_choice":"required","parallel_tool_calls":False,"store":False})
            response.raise_for_status()
            call=response.json()["choices"][0]["message"]["tool_calls"][0]["function"]["name"]
            if call in TOOL_NAMES:return call,"model_tool"
    except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError):
        logger.warning("Support model unavailable; using deterministic tool")
    return default,"local_tool"
