"""HelpDesk Inteligente — protótipo acadêmico. Execute python app.py."""
import os, sqlite3, secrets, hashlib, hmac, html, re
from datetime import datetime, timezone
from pathlib import Path
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlencode
from wsgiref.simple_server import make_server

DB = os.environ.get('HELPDESK_DB', str(Path(__file__).with_name('helpdesk.db')))
SESSIONS = {}
STATES = ('Aberto','Em atendimento','Resolvido','Encerrado')
PRIORITIES = ('Baixa','Média','Alta','Crítica')
ROLES = ('Solicitante','Técnico','Administrador')

class ClosingConnection(sqlite3.Connection):
    """Commit or roll back a transaction, then release the database handle."""
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()

def db():
    c=sqlite3.connect(DB, factory=ClosingConnection); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def esc(v): return html.escape(str(v if v is not None else ''),quote=True)
def password_hash(p, salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+':'+hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),240000).hex()
def verify(p, stored): return hmac.compare_digest(password_hash(p,stored.split(':')[0]),stored)
def init():
    with db() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('Solicitante','Técnico','Administrador')));
        CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL, category_id INTEGER NOT NULL REFERENCES categories(id), priority TEXT NOT NULL CHECK(priority IN ('Baixa','Média','Alta','Crítica')), status TEXT NOT NULL CHECK(status IN ('Aberto','Em atendimento','Resolvido','Encerrado')), requester_id INTEGER NOT NULL REFERENCES users(id), technician_id INTEGER REFERENCES users(id), created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL REFERENCES tickets(id), user_id INTEGER NOT NULL REFERENCES users(id), event TEXT NOT NULL, created_at TEXT NOT NULL);''')
        for x in ('Hardware','Software','Rede e conectividade','Acesso e segurança','Outros'):
            c.execute('INSERT OR IGNORE INTO categories(name) VALUES(?)',(x,))
        if os.environ.get('HELPDESK_DEMO','1')=='1':
            for name,email,role in [('Ana Solicitante','ana@exemplo.test','Solicitante'),('Rafael Técnico','tecnico@exemplo.test','Técnico'),('Admin Demo','admin@exemplo.test','Administrador')]:
                if not c.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone():
                    c.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',(name,email,password_hash('Demo@2026'),role))
            if not c.execute('SELECT id FROM tickets LIMIT 1').fetchone():
                u=c.execute('SELECT id FROM users WHERE email=?',('ana@exemplo.test',)).fetchone()[0]; t=c.execute('SELECT id FROM users WHERE email=?',('tecnico@exemplo.test',)).fetchone()[0]
                for title,desc,cat,priority,status,tech in [('Sem acesso ao e-mail','A caixa corporativa não abre após atualização.',4,'Alta','Aberto',None),('Notebook lento','Inicialização demora após atualização.',1,'Média','Em atendimento',t),('Instalação de aplicativo','Solicitação de instalação do leitor de PDF.',2,'Baixa','Resolvido',t),('Wi-Fi indisponível','Conexão instável na sala de testes.',3,'Alta','Encerrado',t)]:
                    i=c.execute('INSERT INTO tickets(title,description,category_id,priority,status,requester_id,technician_id,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)',(title,desc,cat,priority,status,u,tech,now(),now())).lastrowid
                    c.execute('INSERT INTO history(ticket_id,user_id,event,created_at) VALUES(?,?,?,?)',(i,u,'Chamado de demonstração registrado.',now()))
                    if tech: c.execute('INSERT INTO history(ticket_id,user_id,event,created_at) VALUES(?,?,?,?)',(i,t,'Atendimento de demonstração: '+status,now()))

def suggest(title, desc):
    s=(title+' '+desc).lower()
    if any(w in s for w in ('todos os usuários','sistema indisponível','vazamento','produção parada','ransomware')): return 'Crítica'
    if any(w in s for w in ('sem acesso','não funciona','indisponível','bloquead','não liga')): return 'Alta'
    if any(w in s for w in ('dúvida','instalação','solicitação','orientação')): return 'Baixa'
    return 'Média'

CSS='''*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,Arial,sans-serif;background:#f3f6fa;color:#172a43}header{background:#152c4c;color:white;padding:19px max(24px,calc((100% - 1120px)/2));display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}header a{color:#fff;text-decoration:none}header strong{font-size:21px}nav{display:flex;gap:20px;align-items:center;flex-wrap:wrap}main{max-width:1120px;margin:34px auto;padding:0 24px}h1{font-size:30px;margin:0 0 5px}h2{font-size:20px;margin:0 0 16px}h3{margin:0 0 8px}.muted{color:#61728a}.panel{background:#fff;border:1px solid #dce4ee;border-radius:12px;padding:24px;margin:20px 0;box-shadow:0 3px 8px #132b4510}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin:24px 0}.stat{background:white;border:1px solid #dce4ee;border-left:4px solid #3475c8;padding:18px;border-radius:10px}.stat b{font-size:32px;display:block}.head{display:flex;align-items:center;justify-content:space-between;gap:15px;flex-wrap:wrap}.btn,button{border:0;background:#2464af;color:white;padding:10px 16px;border-radius:7px;cursor:pointer;text-decoration:none;font:inherit;font-weight:600;display:inline-block}.btn.secondary,button.secondary{background:#e8eef6;color:#183554}nav button{background:#40546e;padding:7px 12px}label{display:block;font-weight:600;margin:12px 0 5px}input,select,textarea{border:1px solid #cbd6e3;background:white;border-radius:6px;width:100%;padding:10px;font:inherit;color:#172a43}textarea{min-height:100px}form.inline{display:inline}.filters{display:grid;grid-template-columns:2fr 1fr 1fr auto;gap:12px;align-items:end;margin:14px 0}.tablewrap{overflow-x:auto}table{border-collapse:collapse;width:100%;text-align:left;white-space:nowrap}th,td{border-bottom:1px solid #e5ebf3;padding:13px 10px}th{color:#52647a;font-size:13px;background:#f6f8fc}td a{color:#245fa4;font-weight:600}.pill{display:inline-block;padding:4px 9px;border-radius:20px;background:#edf2f8;color:#284b75;font-size:12px;font-weight:650}.Alta,.Crítica{background:#ffe9e5;color:#a5392a}.Média{background:#fff0d9;color:#8a5a10}.Baixa,.Resolvido,.Encerrado{background:#e0f3e7;color:#1f6a44}.grid{display:grid;grid-template-columns:1fr 1fr;gap:22px}.login{max-width:480px;margin:55px auto}.error{background:#ffebe8;color:#8f2922;padding:12px;border-radius:6px}.history{border-left:3px solid #d6e4f5;padding:8px 14px;margin:12px 0}.detail{white-space:pre-wrap;overflow-wrap:anywhere}.small{font-size:13px}.footer{text-align:center;color:#61728a;padding:20px}a{color:#245fa4}.notice{background:#eaf3ff;border-radius:8px;padding:12px;color:#284c76}@media(max-width:700px){.stats,.grid,.filters{grid-template-columns:1fr 1fr}.head{align-items:start}main{padding:0 14px}.panel{padding:16px}h1{font-size:24px}}@media(max-width:430px){.stats,.grid,.filters{grid-template-columns:1fr}nav{gap:10px}}'''

def hidden(token): return f'<input type="hidden" name="csrf" value="{esc(token)}">'
def options(values, selected=''):
    return ''.join(f'<option value="{esc(v)}"'+(' selected' if str(v)==str(selected) else '')+f'>{esc(label)}</option>' for v,label in values)
def page(title,body,u=None,token='',error=''):
    nav='<a href="/login">Entrar</a><a href="/register">Criar conta</a>' if not u else f'<a href="/">Painel</a><a href="/new">Novo chamado</a>'+('<a href="/admin">Administração</a>' if u['role']=='Administrador' else '')+f'<span>{esc(u["name"])} · {esc(u["role"])}</span><form class="inline" method="post" action="/logout">{hidden(token)}<button>Sair</button></form>'
    return f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | HelpDesk Inteligente</title><style>{CSS}</style></head><body><header><a href="/"><strong>HelpDesk Inteligente</strong></a><nav>{nav}</nav></header><main>'+ (f'<p class="error" role="alert">{esc(error)}</p>' if error else '')+body+'</main><div class="footer small">Projeto Integrador · UNISA · Ambiente acadêmico com dados fictícios</div></body></html>'

def form_login(token, reg=False):
    return f'<section class="panel login"><h1>{"Criar conta" if reg else "Acessar o sistema"}</h1><p class="muted">{ "Cadastro de solicitantes" if reg else "Central de serviços de tecnologia da informação"}</p><form method="post">{hidden(token)}'+('<label for="name">Nome</label><input id="name" name="name" required maxlength="80">' if reg else '')+'<label for="email">E-mail</label><input id="email" name="email" type="email" required maxlength="120"><label for="password">Senha</label><input id="password" name="password" type="password" required minlength="8" maxlength="128"><p><button>'+('Cadastrar' if reg else 'Entrar')+'</button></p></form>'+ ('<a href="/login">Voltar ao login</a>' if reg else '<a href="/register">Não tem conta? Cadastre-se</a>')+'</section>'

def application(env,start_response):
    method=env.get('REQUEST_METHOD','GET'); path=env.get('PATH_INFO','/'); query=parse_qs(env.get('QUERY_STRING','')); cookies=SimpleCookie(); cookies.load(env.get('HTTP_COOKIE',''))
    sid=cookies['hd_session'].value if 'hd_session' in cookies else ''; new_sid=False
    if sid not in SESSIONS:
        sid=secrets.token_urlsafe(32); SESSIONS[sid]={'csrf':secrets.token_urlsafe(24),'uid':None}; new_sid=True
    session=SESSIONS[sid]; token=session['csrf']
    def respond(body='',status='200 OK',location=None):
        headers=[('Content-Type','text/html; charset=utf-8'),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('X-Frame-Options','DENY'),('Referrer-Policy','no-referrer'),('Content-Security-Policy',"default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'")]
        if new_sid: headers.append(('Set-Cookie',f'hd_session={sid}; Path=/; HttpOnly; SameSite=Lax'+('; Secure' if env.get('wsgi.url_scheme')=='https' else '')))
        if location: headers.append(('Location',location))
        start_response(status,headers); return [body.encode()]
    def redirect(to): return respond(status='303 See Other',location=to)
    def get(d,k,default=''): return d.get(k,[default])[0].strip()
    form={}
    if method=='POST':
        try: length=int(env.get('CONTENT_LENGTH') or 0)
        except ValueError: length=0
        if length>50000: return respond('Requisição muito grande','413 Payload Too Large')
        form=parse_qs(env['wsgi.input'].read(length).decode('utf-8','replace'),keep_blank_values=True)
        if not hmac.compare_digest(get(form,'csrf'),token): return respond('Token de segurança inválido.','403 Forbidden')
    with db() as c:
        u=c.execute('SELECT id,name,email,role FROM users WHERE id=?',(session['uid'],)).fetchone()
        def render(title,body,error='',status='200 OK'): return respond(page(title,body,u,token,error),status)
        if path in ('/login','/register'):
            reg=path=='/register'
            if u: return redirect('/')
            if method=='GET': return render('Cadastro' if reg else 'Login',form_login(token,reg))
            email=get(form,'email').lower(); pw=get(form,'password'); name=get(form,'name')
            if reg:
                if not (2<=len(name)<=80 and re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) and len(email)<=120 and 8<=len(pw)<=128): return render('Cadastro',form_login(token,True),'Confira nome, e-mail e senha (8 a 128 caracteres).','400 Bad Request')
                try: c.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',(name,email,password_hash(pw),'Solicitante'))
                except sqlite3.IntegrityError: return render('Cadastro',form_login(token,True),'E-mail já cadastrado.','400 Bad Request')
                return redirect('/login')
            row=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
            if not row or not verify(pw,row['password']): return render('Login',form_login(token),'E-mail ou senha inválidos.','401 Unauthorized')
            SESSIONS.pop(sid,None); sid=secrets.token_urlsafe(32); SESSIONS[sid]={'uid':row['id'],'csrf':secrets.token_urlsafe(24)}; new_sid=True
            return redirect('/')
        if not u: return redirect('/login')
        if path=='/logout' and method=='POST': SESSIONS.pop(sid,None); sid=secrets.token_urlsafe(32); SESSIONS[sid]={'uid':None,'csrf':secrets.token_urlsafe(24)}; new_sid=True; return redirect('/login')
        base='SELECT t.*, c.name AS category, r.name AS requester, tech.name AS technician FROM tickets t JOIN categories c ON c.id=t.category_id JOIN users r ON r.id=t.requester_id LEFT JOIN users tech ON tech.id=t.technician_id'
        if path=='/' and method=='GET':
            clauses=[]; params=[]
            if u['role']=='Solicitante': clauses.append('t.requester_id=?');params.append(u['id'])
            scope=' WHERE '+' AND '.join(clauses) if clauses else ''
            allrows=c.execute(base+scope,params).fetchall()
            q=get(query,'q'); status=get(query,'status'); priority=get(query,'priority')
            if q: clauses.append('(t.title LIKE ? OR t.description LIKE ?)');params.extend(['%'+q+'%']*2)
            if status in STATES: clauses.append('t.status=?');params.append(status)
            if priority in PRIORITIES: clauses.append('t.priority=?');params.append(priority)
            rows=c.execute(base+(' WHERE '+' AND '.join(clauses) if clauses else '')+' ORDER BY t.id DESC',params).fetchall()
            counts=[sum(x['status']==s for x in allrows) for s in STATES]
            cards=''.join(f'<div class="stat"><span class="muted">{s}</span><b>{n}</b></div>' for s,n in zip(STATES,counts))
            listing=''.join(f'<tr><td>#{x["id"]:04}</td><td><a href="/ticket/{x["id"]}">{esc(x["title"])}</a></td><td>{esc(x["category"])}</td><td><span class="pill {esc(x["priority"])}">{esc(x["priority"])}</span></td><td><span class="pill {esc(x["status"])}">{esc(x["status"])}</span></td><td>{esc(x["technician"] or "Não atribuído")}</td></tr>' for x in rows) or '<tr><td colspan="6">Nenhum chamado encontrado.</td></tr>'
            body=f'<div class="head"><div><h1>Painel de chamados</h1><div class="muted">Acompanhe solicitações e organize atendimentos.</div></div><a class="btn" href="/new">+ Novo chamado</a></div><div class="stats">{cards}</div><section class="panel"><h2>Chamados registrados</h2><form class="filters" method="get"><div><label for="q">Buscar</label><input id="q" name="q" placeholder="Título ou descrição" value="{esc(q)}"></div><div><label for="status">Status</label><select id="status" name="status">{options([("","Todos")]+[(s,s) for s in STATES],status)}</select></div><div><label for="priority">Prioridade</label><select id="priority" name="priority">{options([("","Todas")]+[(s,s) for s in PRIORITIES],priority)}</select></div><button>Filtrar</button></form><div class="tablewrap"><table><thead><tr><th>ID</th><th>Assunto</th><th>Categoria</th><th>Prioridade</th><th>Status</th><th>Responsável</th></tr></thead><tbody>{listing}</tbody></table></div></section>'
            return render('Painel',body)
        if path=='/new':
            cats=c.execute('SELECT * FROM categories ORDER BY name').fetchall()
            body=f'<h1>Novo chamado</h1><p class="muted">Informe os detalhes para facilitar a triagem.</p><section class="panel"><form method="post">{hidden(token)}<label for="title">Título</label><input id="title" name="title" maxlength="120" required><label for="description">Descrição do problema</label><textarea id="description" name="description" maxlength="3000" required></textarea><label for="category">Categoria</label><select id="category" name="category" required>{options([(x["id"],x["name"]) for x in cats])}</select><p class="notice">A prioridade inicial será sugerida automaticamente por regras de palavras-chave e poderá ser revisada pela equipe técnica.</p><button>Registrar chamado</button> <a class="btn secondary" href="/">Cancelar</a></form></section>'
            if method=='GET': return render('Novo chamado',body)
            title=get(form,'title'); desc=get(form,'description'); category=get(form,'category')
            if not (3<=len(title)<=120 and 5<=len(desc)<=3000 and any(str(x['id'])==category for x in cats)): return render('Novo chamado',body,'Preencha título, descrição e categoria válidos.','400 Bad Request')
            p=suggest(title,desc); i=c.execute('INSERT INTO tickets(title,description,category_id,priority,status,requester_id,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)',(title,desc,category,p,'Aberto',u['id'],now(),now())).lastrowid
            c.execute('INSERT INTO history(ticket_id,user_id,event,created_at) VALUES(?,?,?,?)',(i,u['id'],'Chamado aberto; prioridade sugerida: '+p,now()));return redirect(f'/ticket/{i}')
        match=re.fullmatch(r'/ticket/(\d+)',path)
        if match:
            i=int(match[1]); t=c.execute(base+' WHERE t.id=?',(i,)).fetchone()
            if not t: return render('Não encontrado','<h1>Chamado não encontrado</h1>',status='404 Not Found')
            staff=u['role']!='Solicitante'
            if not staff and t['requester_id']!=u['id']: return render('Acesso negado','<h1>Acesso negado</h1>',status='403 Forbidden')
            if method=='POST':
                event=get(form,'comment'); action=get(form,'action')
                if action=='update':
                    if not staff: return render('Acesso negado','<h1>Acesso negado</h1>',status='403 Forbidden')
                    status=get(form,'status'); priority=get(form,'priority'); tech=get(form,'technician') or None
                    if status not in STATES or priority not in PRIORITIES or (tech and not c.execute("SELECT id FROM users WHERE id=? AND role IN ('Técnico','Administrador')",(tech,)).fetchone()): return render('Dados inválidos','<h1>Dados inválidos</h1>',status='400 Bad Request')
                    old=t['technician_id']; new=int(tech) if tech else None
                    name=c.execute('SELECT name FROM users WHERE id=?',(new,)).fetchone()[0] if new else 'Não atribuído'
                    event=f'Status: {t["status"]} → {status}; prioridade: {t["priority"]} → {priority}; responsável: {t["technician"] or "Não atribuído"} → {name}.'
                    c.execute('UPDATE tickets SET status=?,priority=?,technician_id=?,updated_at=? WHERE id=?',(status,priority,new,now(),i))
                elif action=='comment':
                    if not 1<=len(event)<=1500: return render('Comentário inválido','<h1>Comentário inválido</h1>',status='400 Bad Request')
                    event='Comentário: '+event;c.execute('UPDATE tickets SET updated_at=? WHERE id=?',(now(),i))
                else: return render('Ação inválida','<h1>Ação inválida</h1>',status='400 Bad Request')
                c.execute('INSERT INTO history(ticket_id,user_id,event,created_at) VALUES(?,?,?,?)',(i,u['id'],event,now()));return redirect(path)
            hist=c.execute('SELECT h.*,u.name FROM history h JOIN users u ON u.id=h.user_id WHERE ticket_id=? ORDER BY h.id DESC',(i,)).fetchall()
            history=''.join(f'<div class="history"><b>{esc(x["name"])}</b> <span class="muted small">{esc(x["created_at"].replace("T"," "))}</span><div class="detail">{esc(x["event"])}</div></div>' for x in hist)
            staffform=''
            if staff:
                techs=c.execute("SELECT id,name FROM users WHERE role IN ('Técnico','Administrador') ORDER BY name").fetchall()
                staffform=f'<section class="panel"><h2>Gerenciar atendimento</h2><form method="post">{hidden(token)}<input type="hidden" name="action" value="update"><label for="status">Status</label><select id="status" name="status">{options([(s,s) for s in STATES],t["status"])}</select><label for="priority">Prioridade</label><select id="priority" name="priority">{options([(s,s) for s in PRIORITIES],t["priority"])}</select><label for="technician">Responsável</label><select id="technician" name="technician">{options([("","Não atribuído")]+[(x["id"],x["name"]) for x in techs],t["technician_id"])}</select><p><button>Salvar atendimento</button></p></form></section>'
            body=f'<a href="/">← Voltar ao painel</a><div class="head"><h1>#{i:04} · {esc(t["title"])}</h1><span class="pill {esc(t["status"])}">{esc(t["status"])}</span></div><div class="grid"><section class="panel"><h2>Detalhes do chamado</h2><p><b>Solicitante:</b> {esc(t["requester"])}</p><p><b>Categoria:</b> {esc(t["category"])}</p><p><b>Prioridade:</b> <span class="pill {esc(t["priority"])}">{esc(t["priority"])}</span></p><p><b>Responsável:</b> {esc(t["technician"] or "Não atribuído")}</p><p><b>Descrição:</b></p><p class="detail">{esc(t["description"])}</p></section>{staffform}</div><section class="panel"><h2>Histórico de atendimento</h2>{history}<form method="post">{hidden(token)}<input type="hidden" name="action" value="comment"><label for="comment">Adicionar comentário</label><textarea id="comment" name="comment" required maxlength="1500"></textarea><p><button>Registrar comentário</button></p></form></section>'
            return render('Detalhes',body)
        if path=='/admin':
            if u['role']!='Administrador': return render('Acesso negado','<h1>Acesso negado</h1>',status='403 Forbidden')
            if method=='POST':
                action=get(form,'action')
                if action=='category':
                    name=get(form,'name')
                    if not 2<=len(name)<=60: return render('Administração','<h1>Categoria inválida</h1>',status='400 Bad Request')
                    try: c.execute('INSERT INTO categories(name) VALUES(?)',(name,))
                    except sqlite3.IntegrityError: return render('Administração','<h1>Categoria já existe</h1>',status='400 Bad Request')
                elif action=='role':
                    uid=get(form,'uid'); role=get(form,'role'); target=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
                    if role not in ROLES or not target or target['id']==u['id']: return render('Administração','<h1>Alteração inválida</h1>',status='400 Bad Request')
                    if role=='Solicitante' and c.execute('SELECT id FROM tickets WHERE technician_id=?',(uid,)).fetchone(): return render('Administração','<h1>Reatribua os chamados antes de alterar o perfil.</h1>',status='400 Bad Request')
                    c.execute('UPDATE users SET role=? WHERE id=?',(role,uid))
                else: return render('Administração','<h1>Ação inválida</h1>',status='400 Bad Request')
                return redirect('/admin')
            users=c.execute('SELECT id,name,email,role FROM users ORDER BY name').fetchall(); cats=c.execute('SELECT name FROM categories ORDER BY name').fetchall()
            rows=''.join(f'<tr><td>{esc(x["name"])}</td><td>{esc(x["email"])}</td><td>{esc(x["role"])}</td><td>'+('Conta atual' if x['id']==u['id'] else f'<form method="post" class="inline">{hidden(token)}<input type="hidden" name="action" value="role"><input type="hidden" name="uid" value="{x["id"]}"><select aria-label="Perfil" name="role">{options([(s,s) for s in ROLES],x["role"])}</select><button>Salvar</button></form>')+'</td></tr>' for x in users)
            return render('Administração',f'<h1>Administração</h1><section class="panel"><h2>Usuários e permissões</h2><div class="tablewrap"><table><tr><th>Nome</th><th>E-mail</th><th>Perfil</th><th>Alteração</th></tr>{rows}</table></div></section><section class="panel"><h2>Categorias</h2><p>{" · ".join(esc(x["name"]) for x in cats)}</p><form method="post">{hidden(token)}<input type="hidden" name="action" value="category"><label for="name">Nova categoria</label><input id="name" name="name" required maxlength="60"><p><button>Adicionar categoria</button></p></form></section>')
        return render('Não encontrado','<h1>Página não encontrada</h1>',status='404 Not Found')

if __name__=='__main__':
    init()
    # Optional Flask integration, preserving the original technical proposal.
    try:
        from flask import Flask
        server=Flask(__name__); server.wsgi_app=application
    except ImportError:
        print('Flask não instalado; utilizando servidor WSGI da biblioteca padrão.')
        with make_server('127.0.0.1',8000,application) as httpd:
            print('Acesse http://127.0.0.1:8000');httpd.serve_forever()
    else:
        server.run(host='127.0.0.1',port=8000,debug=False)
