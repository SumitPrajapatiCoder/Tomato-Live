"""Generate a signed local development payment webhook for an existing order."""
import argparse
import hashlib
import hmac
import json
import time
from decimal import Decimal
from uuid import UUID,uuid4
import httpx
from app.config.settings import settings

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("order_id",type=UUID)
    parser.add_argument("amount",type=Decimal)
    parser.add_argument("--url",default="http://127.0.0.1:8000")
    args=parser.parse_args()
    if not settings.local_environment:
        parser.error("Development/test environment only")
    body=json.dumps({"id":str(uuid4()),"type":"payment.succeeded","data":{"order_id":str(args.order_id),"amount":str(args.amount)}},separators=(",",":")).encode()
    ts=int(time.time())
    signature=hmac.new(settings.webhook_secret.encode(),str(ts).encode()+b"."+body,hashlib.sha256).hexdigest()
    response=httpx.post(args.url.rstrip("/")+"/api/payments/webhook",content=body,headers={"Content-Type":"application/json","X-Signature":f"t={ts},v1={signature}"},timeout=15)
    print(response.status_code,response.text)
    response.raise_for_status()

if __name__=="__main__":
    main()
