"""Loopback-only synthetic provider for a human/agent browser execution test."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--port',type=int,default=8767)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    receipt=args.out/'provider-receipt.json'

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            cancelled=receipt.exists()
            state='Cancelled; no renewal after 2026-05-01' if cancelled else 'Active; next renewal 2026-05-01'
            button='' if cancelled else '<form action="/cancel" method="post"><button type="submit">Cancel synthetic subscription</button></form>'
            html=f'''<!doctype html><html lang="en"><meta charset="utf-8"><title>Synthetic provider test</title><style>body{{font:20px system-ui;max-width:800px;margin:70px auto;padding:30px;background:#f5f7fa}}button{{padding:16px;font-size:18px}}aside{{background:#fff2c5;padding:16px}}</style><h1>Synthetic subscription provider</h1><aside>TEST ONLY. No real account, payment or message.</aside><h2>Example Plan: 200 ILS/month</h2><p>Status: {state}</p><p>Cancellation fee: 0 ILS. No refund. Access until 2026-04-30. No data deletion or dependent services in this invented scenario.</p>{button}<p>Receipt ID: {'DEMO-CANCEL-001' if cancelled else 'none'}</p></html>'''
            self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(html.encode())
        def do_POST(self):
            if self.path!='/cancel':
                self.send_error(404); return
            if not receipt.exists():
                with receipt.open('x',encoding='utf-8') as handle:
                    json.dump(dict(synthetic=True,id='DEMO-CANCEL-001',status='cancelled',effective_date='2026-05-01',monthly_contract_reduction_ils=200,realized_savings_ils=0,submissions=1),handle,indent=2)
            self.send_response(303); self.send_header('Location','/'); self.end_headers()
        def log_message(self,*args):
            pass

    print(f'Synthetic provider listening on http://127.0.0.1:{args.port}',flush=True)
    HTTPServer(('127.0.0.1',args.port),Handler).serve_forever()


if __name__=='__main__':
    main()
