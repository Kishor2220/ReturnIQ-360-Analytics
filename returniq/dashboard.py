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
else:  # start.ps1 runs this file directly.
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
<style>
body{font:17px system-ui;color:#173b70;background:#f5f8fc;max-width:840px;margin:5vh auto;padding:1rem}
button{font:inherit;padding:.55rem .8rem;background:#2563eb;color:white;border:0;border-radius:6px;cursor:pointer}
button:disabled{opacity:.55;cursor:default}#clear{background:#963434}
pre{background:white;padding:1rem;white-space:pre-wrap}#status{font-weight:600}
</style>
<h1>ReturnIQ-360</h1>
<p>Historical Olist sales · Simulated returns · All amounts in Brazilian reais</p>
<button onclick="run(10)">Simulate 10</button>
<button onclick="run(50)">Simulate 50</button>
<button onclick="run(100)">Simulate 100</button>
<button id="clear" onclick="clearCases()" disabled>Reset simulations</button>
<p id="status" role="status"></p>
<h2>All simulation runs</h2><pre id="out"></pre>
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
    output.textContent=Object.entries(metrics).filter(([k])=>k!=='reset_enabled'&&!/token/i.test(k))
      .map(([k,v])=>k.replaceAll('_',' ')+': '+(v??'n/a')).join('\\n');
    document.querySelectorAll('button:not(#clear)').forEach(b=>b.disabled=false);
    document.querySelector('#clear').disabled=!metrics.reset_enabled;
    if(!metrics.reset_enabled) output.textContent+='\\nReset is locked for the demonstration.';
  } catch {
    metrics=null;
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
    response = app.make_response(render_template_string(HTML, csrf_token=_csrf_token()))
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
                SELECT row_to_json(summary),
                       (SELECT count(*) FROM sim_returns.return_cases),
                       (SELECT count(*) FROM sim_returns.return_cases WHERE decision='REJECTED'),
                       (SELECT count(*) FROM sim_returns.simulation_runs),
                       (SELECT count(*) FROM sim_returns.return_events)
                FROM sim_returns.v_financial_summary summary
            """)
            result, total, rejected_count, run_count, event_count = cur.fetchone()
            reset_allowed = _reset_enabled()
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
    server = _ExclusiveWSGIServer('127.0.0.1', 8081, app)
    server.log_startup()
    server.serve_forever()
