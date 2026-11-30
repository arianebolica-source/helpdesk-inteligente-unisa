"""Testes de integração WSGI com banco temporário, sem dependências externas."""
import tempfile, os, io, re, json, urllib.parse
from pathlib import Path
from wsgiref.util import setup_testing_defaults
from http.cookies import SimpleCookie
from contextlib import contextmanager
out=Path(__file__).parent/'evidencias';out.mkdir(exist_ok=True)
checks=[]
def check(name, ok):
    assert ok,name
    checks.append(name);print('PASSOU:',name)
with tempfile.TemporaryDirectory() as d:
    os.environ['HELPDESK_DB']=str(Path(d)/'teste.db')
    import app
    app.init(); cookies={}; csrf=''
    def req(path='/', data=None, follow=True):
        global csrf
        env={};setup_testing_defaults(env);u=urllib.parse.urlsplit(path);env.update(PATH_INFO=u.path,QUERY_STRING=u.query,HTTP_COOKIE='; '.join(k+'='+v for k,v in cookies.items()))
        if data is not None:
            raw=urllib.parse.urlencode(data).encode();env.update(REQUEST_METHOD='POST',CONTENT_LENGTH=str(len(raw),),**{'wsgi.input':io.BytesIO(raw)})
        response=[]
        def start(s,h):response.extend([int(s.split()[0]),dict(h)])
        body=b''.join(app.application(env,start)).decode();s,h=response
        if 'Set-Cookie' in h:
            c=SimpleCookie();c.load(h['Set-Cookie']);cookies.update({k:v.value for k,v in c.items()})
        m=re.search(r'name="csrf" value="([^"]+)"',body)
        if m:csrf=m[1]
        if follow and s==303:return req(h['Location'])
        return s,body,h
    def post(path, **data):return req(path,dict(csrf=csrf,**data))
    def login(email,password='Demo@2026'):req('/login');return post('/login',email=email,password=password)
    def logout():post('/logout')
    def save(name,body): (out/(name+'.html')).write_text(body,encoding='utf8')
    s,b,h=req('/',follow=False);check('Acesso anônimo redirecionado ao login',s==303 and h['Location']=='/login');s,b,h=req('/login');save('01_login',b)
    s,b,h=login('ana@exemplo.test','errada');check('Senha inválida recusada',s==401)
    req('/register');s,b,h=post('/register',name='Pessoa Teste',email='teste@exemplo.test',password='Teste@2026');check('Cadastro de solicitante','Acessar o sistema' in b)
    s,b,h=login('teste@exemplo.test','Teste@2026');check('Autenticação válida e painel restrito','Nenhum chamado encontrado' in b)
    s,b,h=req('/new');save('02_novo_chamado',b)
    s,b,h=post('/new',title='Sistema indisponível',description='Todos os usuários sem acesso.',category='2');check('Abertura e prioridade crítica por regra','Chamado aberto; prioridade sugerida: Crítica' in b);tid='5';
    s,b,h=post('/ticket/'+tid,action='comment',comment='Falha reproduzida com dados fictícios.');check('Registro de comentário no histórico','Comentário: Falha reproduzida' in b)
    s,b,h=req('/ticket/1');check('Solicitante não consulta chamado alheio',s==403)
    s,b,h=req('/admin');check('Administração bloqueada ao solicitante',s==403)
    logout();s,b,h=login('tecnico@exemplo.test');check('Técnico visualiza chamado de outro solicitante','Sistema indisponível' in b);save('03_painel_tecnico',b)
    req('/ticket/'+tid);s,b,h=post('/ticket/'+tid,action='update',status='Em atendimento',priority='Alta',technician='2');check('Técnico altera status, prioridade e responsável','Status: Aberto → Em atendimento;' in b and 'Rafael Técnico' in b);save('04_atendimento',b)
    post('/ticket/'+tid,action='update',status='Resolvido',priority='Alta',technician='2');s,b,h=post('/ticket/'+tid,action='update',status='Encerrado',priority='Alta',technician='2');check('Ciclo até o encerramento','Status: Resolvido → Encerrado;' in b)
    s,b,h=req('/?q=Sistema+indispon%C3%ADvel&status=Encerrado');check('Busca e filtro combinados','Sistema indisponível' in b and 'Notebook lento' not in b)
    logout();login('admin@exemplo.test');s,b,h=req('/admin');save('05_administracao',b);s,b,h=post('/admin',action='category',name='Telefonia');check('Administrador cria categoria','Telefonia' in b);s,b,h=post('/admin',action='role',uid='4',role='Técnico');
    with app.db() as conn:
        check('Administrador altera perfil',conn.execute('SELECT role FROM users WHERE id=4').fetchone()[0]=='Técnico')
    s,b,h=req('/admin',{'action':'category','name':'Sem token'});check('POST sem token CSRF recusado',s==403)
(out/'resultados.json').write_text(json.dumps({'total':len(checks),'aprovados':len(checks),'casos':checks,'ambiente':'Python WSGI / SQLite, testes de integração diretos, dados fictícios'},ensure_ascii=False,indent=2),encoding='utf8')

print(f'\nRESULTADO FINAL: {len(checks)}/{len(checks)} testes aprovados. OK')
