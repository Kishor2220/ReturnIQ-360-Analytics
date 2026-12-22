"""Local demonstration dashboard. All return outcomes are simulated."""
import hmac
import os
import secrets
import socket
import threading
from contextlib import closing
from urllib.parse import urlparse

import psycopg2
from flask import Flask, jsonify, render_template_string, request, session
from werkzeug.serving import ThreadedWSGIServer

if __package__:
    from .scripts import simulate_returns as engine
else:  # Direct execution for local development.
    from scripts import simulate_returns as engine

URL = os.getenv('DATABASE_URL', engine.DEFAULT_URL)
app = Flask(__name__)
app.secret_key = os.getenv('RETURNIQ_SECRET_KEY') or secrets.token_hex(32)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Strict'
_RESET_TOKEN_LOCK = threading.Lock()
_USED_RESET_TOKENS = set()
_USED_RESET_TOKEN_ORDER = []


def _reset_enabled():
    if os.getenv('RETURNIQ_ALLOW_RESET') != '1':
        return False
    try:
        target = urlparse(URL)
        return (target.scheme in ('postgres', 'postgresql')
                and target.hostname == '127.0.0.1'
                and target.port == 55432
                and target.path.rstrip('/') == '/returniq_demo'
                and target.username == '32kis')
    except ValueError:
        return False


def _csrf_token():
    token = session.get('csrf_token')
    if not isinstance(token, str):
        token = secrets.token_urlsafe(32)
        session['csrf_token'] = token
    return token


def _consume_reset_token(token):
    with _RESET_TOKEN_LOCK:
        if token in _USED_RESET_TOKENS:
            return False
        if len(_USED_RESET_TOKEN_ORDER) == 1024:
            _USED_RESET_TOKENS.discard(_USED_RESET_TOKEN_ORDER.pop(0))
        _USED_RESET_TOKEN_ORDER.append(token)
        _USED_RESET_TOKENS.add(token)
        return True


def _reset_token_was_used(token):
    with _RESET_TOKEN_LOCK:
        return token in _USED_RESET_TOKENS


@app.before_request
def protect_api_posts():
    if request.method == 'POST' and request.path.startswith('/api/'):
        expected = session.get('csrf_token')
        supplied = request.headers.get('X-CSRF-Token', '')
        if not isinstance(expected, str) or not supplied.isascii() or not hmac.compare_digest(expected, supplied):
            return 'CSRF validation failed.', 403


@app.after_request
def prevent_api_caching(response):
    if request.path == '/' or request.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
    return response


HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="csrf-token" content="{{ csrf_token }}">
<title>ReturnIQ-360</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{box-sizing:border-box}body{margin:0;color:#142b4f;background:#f5f8fc;font:16px/1.5 system-ui,sans-serif}
main{max-width:1060px;margin:auto;padding:clamp(18px,4vw,54px) 22px}
header,.actions,.totals,.row{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
header,.row{justify-content:space-between}h1,h2,p{margin:0}h1{font-size:32px;letter-spacing:-1px}
h1 span{color:#2765c4}h2{font-size:19px}p,small{color:#506581}small{font-size:14px}
#source{color:#164a92;font-weight:650;background:#e5efff;border-radius:5px;padding:6px 12px}
section,article{background:#fff;border:1px solid #dde6f2;border-radius:13px;padding:20px}
.totals{margin:26px 0 16px}.totals article{flex:1 1 190px}.totals article:last-child{background:#142b4f;color:white}
article:last-child small{color:#d6eaff}strong{display:block;font-size:clamp(21px,2.3vw,29px);letter-spacing:-.6px}
.actions{margin-top:16px}button{font:600 15px system-ui;padding:11px 17px;background:#2058ba;color:white;border:0;border-radius:7px;cursor:pointer}
button:disabled{opacity:.55;cursor:default}button:hover:enabled{background:#123b80}#clear{background:#913536;margin-left:auto}
#status{margin-top:12px;font-weight:600;color:#175e53}#out{margin-top:16px}.row{padding:9px 0;border-bottom:1px solid #edf1f7}
.row:last-child{border:0}.row b{font-variant-numeric:tabular-nums}#out h2{margin-bottom:10px}
</style>
<main>
<header><h1>ReturnIQ<span> 360</span></h1><span id="source">{{ source_label }}</span></header>
<p>Simulated returns · Amounts in Brazilian reais</p>
<div class="totals">
<article><small>Return requests</small><strong id="cases">—</strong></article>
<article><small>Approved</small><strong id="approvals">—</strong></article>
<article><small>Refunds</small><strong id="refunds">—</strong></article>
<article><small>Net return loss</small><strong id="loss">—</strong></article>
</div>
<section><h2>Run a simulation</h2>
<p>Each click saves a new batch. Refresh Power BI after it finishes.</p>
<div class="actions">
<button onclick="run(10)">Simulate 10</button>
<button onclick="run(50)">Simulate 50</button>
<button onclick="run(100)">Simulate 100</button>
<button id="clear" hidden onclick="clearCases()" disabled>Reset simulations</button>
</div><p id="status" role="status" aria-live="polite"></p></section>
<section id="out">Loading totals…</section>
</main>
<script>
const statusLine=document.querySelector('#status'), output=document.querySelector('#out');
let csrfToken=document.querySelector('meta[name="csrf-token"]').content;
let metrics;
document.querySelectorAll('button').forEach(b=>b.disabled=true);
async function load(){
  try {
    const r=await fetch('/api/metrics',{cache:'no-store'});
    if(!r.ok) throw Error();
    if(!csrfToken) throw Error();
    metrics=await r.json();
    const money=n=>'R$ '+Number(n).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
    const count=n=>Number(n).toLocaleString('en-US');
    for(const [id,value] of Object.entries({cases:count(metrics.simulated_cases),approvals:count(metrics.approved_cases),
      refunds:money(metrics.total_refunds),loss:money(metrics.net_return_loss)})){
      document.getElementById(id).textContent=value;
    }
    const title=document.createElement('h2');
    title.textContent='All runs';
    output.replaceChildren(title);
    for(const [label,value] of [
      ['Batches',count(metrics.simulated_runs)],['Rejected requests',count(metrics.rejected_cases)],
      ['Lifecycle events',count(metrics.simulated_events)],['Excluded repeat cases',count(metrics.excluded_repeats)],
      ['Unused eligible items',count(metrics.remaining_items)],['Reverse shipping',money(metrics.reverse_logistics_cost)],
      ['Inspection',money(metrics.inspection_cost)],['Repairs',money(metrics.repair_cost)],
      ['Recovered value',money(metrics.recovered_value)],['Average refund duration',metrics.average_refund_duration??'—'],
      ['Source product revenue',money(metrics.total_revenue)],['Delivered orders',count(metrics.delivered_orders)],
      ['Approved per eligible item',(100*(metrics.return_rate_per_delivered_item??0)).toFixed(3)+'%']]){
      const row=document.createElement('div'), amount=document.createElement('b');
      row.className='row'; amount.textContent=value; row.append(label,amount); output.append(row);
    }
    document.querySelectorAll('button:not(#clear)').forEach(b=>b.disabled=Number(b.textContent.split(' ')[1])>metrics.remaining_items);
    document.querySelector('#clear').disabled=!metrics.reset_enabled;
    document.querySelector('#clear').hidden=!metrics.reset_enabled;
  } catch {
    metrics=null;
    document.querySelectorAll('.totals strong').forEach(el=>el.textContent='—');
    document.querySelectorAll('button').forEach(b=>b.disabled=true);
    output.textContent='Metrics unavailable. Check PostgreSQL and reload this page.';
  }
}
async function post(path,body){
  document.querySelectorAll('button').forEach(b=>b.disabled=true);
  statusLine.textContent='Working…';
  try {
    const headers={'Content-Type':'application/json','X-ReturnIQ':'demo',
      'X-CSRF-Token':csrfToken};
    const r=await fetch(path,{method:'POST',credentials:'same-origin',headers,body:JSON.stringify(body)});
    const message=await r.text();
    const expired=r.status===403&&message==='CSRF validation failed.';
    statusLine.textContent=expired?'Session expired. Please retry your action.':message;
    if(expired||path==='/api/reset'){
      // Renew the form and single-use cookie without replaying a write.
      const page=await fetch('/',{cache:'no-store',credentials:'same-origin'});
      if(!page.ok) throw Error();
      const form=new DOMParser().parseFromString(await page.text(),'text/html');
      csrfToken=form.querySelector('meta[name="csrf-token"]').content;
    }
  } catch { statusLine.textContent='Connection lost. Check the latest run before retrying.'; }
  await load();
}
function run(n){return post('/api/simulate/'+n,{})}
function clearCases(){
  if(!metrics?.reset_enabled)return;
  const answer=prompt('This will delete '+metrics.simulated_cases+' simulated cases, '
    +metrics.simulated_runs+' runs, and '+metrics.simulated_events+' lifecycle events.\\n'
    +'This cannot be undone. Type RESET to continue:');
  if(answer==='RESET')post('/api/reset',{
    confirmation:answer,
    expected_counts:{runs:metrics.simulated_runs,cases:metrics.simulated_cases,events:metrics.simulated_events}
  });
  else statusLine.textContent='Reset cancelled. No data changed.';
}
load();
</script></html>"""


@app.get('/')
def index():
    response = app.make_response(render_template_string(
        HTML, csrf_token=_csrf_token(), source_label=os.getenv('RETURNIQ_SOURCE', 'Local sales data')))
    if _reset_enabled():
        token = session.get('reset_token')
        if not isinstance(token, str) or _reset_token_was_used(token):
            token = secrets.token_urlsafe(32)
            session['reset_token'] = token
        response.set_cookie('returniq_reset', token, httponly=True, samesite='Strict',
                            secure=request.is_secure, path='/api/reset')
    else:
        session.pop('reset_token', None)
        response.delete_cookie('returniq_reset', path='/api/reset', httponly=True,
                               samesite='Strict', secure=request.is_secure)
    return response


@app.get('/api/metrics')
def metrics():
    with closing(psycopg2.connect(URL, connect_timeout=5, options='-c statement_timeout=15000')) as conn:
        conn.set_session(readonly=True)
        with conn, conn.cursor() as cur:
            cur.execute("""
                SELECT row_to_json(summary)::jsonb || jsonb_build_object(
                           'excluded_repeats', (SELECT count(*) FROM sim_returns.return_cases WHERE archived_repeat),
                           'remaining_items', (SELECT count(*) FROM core.v_eligible_return_items i
                             WHERE NOT EXISTS (SELECT 1 FROM sim_returns.return_cases c
                                 WHERE (c.order_id,c.order_item_id)=(i.order_id,i.order_item_id)))),
                       (SELECT count(*) FROM sim_returns.v_active_cases),
                       (SELECT count(*) FROM sim_returns.v_active_cases WHERE decision='REJECTED'),
                       (SELECT count(*) FROM sim_returns.simulation_runs),
                       (SELECT count(*) FROM sim_returns.return_events JOIN sim_returns.v_active_cases USING (return_case_id))
                FROM sim_returns.v_financial_summary summary
            """)
            result, total, rejected_count, run_count, event_count = cur.fetchone()
            reset_allowed = _reset_enabled() and not result.get('excluded_repeats')
            result.update(simulated_cases=total, approved_cases=result['returned_items'],
                          rejected_cases=rejected_count, simulated_runs=run_count,
                          simulated_events=event_count, reset_enabled=reset_allowed)
            return jsonify({key: value for key, value in result.items() if 'token' not in key.lower()})


@app.errorhandler(psycopg2.Error)
def database_error(error):
    app.logger.error("Database request failed on %s (%s)", request.path, error.pgcode)
    return "Database unavailable or busy. Check totals before retrying.", 503


@app.errorhandler(engine.SimulationError)
def rejected(error):
    app.logger.warning("Request rejected on %s (%s)", request.path, error)
    return str(error), 409


@app.post('/api/simulate/<int:events>')
def simulate(events):
    if events not in (10, 50, 100):
        return 'Choose 10, 50 or 100 cases.', 400
    if request.headers.get('X-ReturnIQ') != 'demo':
        return 'Reload the dashboard before simulating.', 403
    message = engine.execute(URL, engine.simulate, events)
    app.logger.info("%s", message)
    return message


@app.post('/api/reset')
def reset():
    if not _reset_enabled():
        return 'Reset is locked. No data changed.', 403
    data = request.get_json(silent=True)
    if request.headers.get('X-ReturnIQ') != 'demo':
        return 'Reload the dashboard before resetting.', 403
    if not isinstance(data, dict) or data.get('confirmation') is None:
        return 'Reset cancelled or confirmation missing. No data changed.', 400
    if data.get('confirmation') != 'RESET':
        return 'Type RESET exactly to confirm. No data changed.', 409
    expected_counts = data.get('expected_counts')
    if (not isinstance(expected_counts, dict)
            or set(expected_counts) != {'runs', 'cases', 'events'}
            or any(type(value) is not int or value < 0 for value in expected_counts.values())):
        return 'Reset counts are missing or invalid. Refresh the dashboard.', 400
    expected_token = session.get('reset_token')
    reset_token = request.cookies.get('returniq_reset', '')
    if (not isinstance(expected_token, str) or not reset_token.isascii()
            or not hmac.compare_digest(expected_token, reset_token)):
        return 'Reset request is stale or already submitted. Refresh the dashboard.', 409
    if not _consume_reset_token(reset_token):
        return 'Reset request was already submitted. No data changed.', 409
    session.pop('reset_token', None)
    message = engine.execute(URL, engine.reset, data['confirmation'], expected_counts)
    app.logger.warning("%s", message)
    return message


class _ExclusiveWSGIServer(ThreadedWSGIServer):
    """Fail fast on Windows instead of double-binding an occupied port."""

    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


if __name__ == '__main__':
    from logging import Formatter
    from logging.handlers import RotatingFileHandler
    from pathlib import Path

    log_path = Path(os.getenv('RETURNIQ_LOG_FILE') or
                    Path(__file__).resolve().parents[1] / 'logs' / 'dashboard.log')
    log_path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(log_path, maxBytes=500000,
                                  backupCount=2, encoding='utf-8', delay=True)
    handler.setFormatter(Formatter('%(asctime)s %(levelname)s %(message)s'))
    app.logger.addHandler(handler)
    app.logger.setLevel('INFO')
    server = _ExclusiveWSGIServer('127.0.0.1', int(os.getenv('RETURNIQ_WEB_PORT', '8081')), app)
    server.log_startup()
    server.serve_forever()
