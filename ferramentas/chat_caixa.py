"""Caixa de escrever do chat da Alanol (pedido do Filipe, 27/11/2026): 3 linhas de início,
«Escrever mensagem», cinza mais claro no modo escuro — o mesmo que no chat-comum do tarimbo-site.

O chat só existe no servidor (alanol.pt), por isso isto corre no GitHub Actions com o FTP do repositório.
MODO=ver   procura os ficheiros do chat e mostra só as linhas da caixa de escrever (não muda nada);
MODO=aplicar faz as mudanças, guarda o original ao lado (.antes-caixa-AAAAMMDD) e envia.
O repositório é público: o registo só mostra caminhos de pastas com «chat» no nome e as linhas da caixa.
"""
import ftplib, io, os, re, ssl, sys, datetime

HOST, USER, PASS = (os.environ.get(k, '') for k in ('FTP_HOST', 'FTP_USER', 'FTP_PASSWORD'))
if not (HOST and USER and PASS):
    sys.exit('Faltam os segredos ALANOL_FTP_HOST, ALANOL_FTP_USER e ALANOL_FTP_PASSWORD (Settings › Secrets and variables › Actions).')
MODO = os.environ.get('MODO', 'ver')
SALTAR = {'data', 'dados', 'uploads', 'upload', 'vendor', 'node_modules', '.git', 'backups', 'backup',
          'img', 'imagens', 'images', 'fotos', 'cache', 'logs', 'tmp', 'mail', 'pecas', 'fontes', 'fonts'}
CHAVES = re.compile(r'textarea|placeholder|Escreva|scrollHeight|min-height|max-height|rows=', re.I)


def ligar():
    for ctx in (ssl.create_default_context(), ssl._create_unverified_context()):
        try:
            f = ftplib.FTP_TLS(HOST, timeout=40, context=ctx)
            f.login(USER, PASS); f.prot_p(); return f
        except (ssl.SSLError, ftplib.error_perm, OSError) as e:
            print('FTPS falhou:', type(e).__name__)
    sys.exit('Sem ligação cifrada ao FTP.')


def listar(f, d):
    try:
        return list(f.mlsd(d or '.', facts=['type']))
    except ftplib.error_perm:
        out = []
        for n in f.nlst(d or '.'):
            n = n.rsplit('/', 1)[-1]
            if n in ('.', '..'): continue
            p = (d + '/' if d else '') + n
            try: f.cwd('/' + p); f.cwd('/'); out.append((n, {'type': 'dir'}))
            except ftplib.error_perm: out.append((n, {'type': 'file'}))
        return out


def pastas_chat(f, d='', prof=0, achadas=None):
    achadas = [] if achadas is None else achadas
    if prof > 4: return achadas
    for n, fa in listar(f, d):
        if fa.get('type') != 'dir' or n in ('.', '..') or n.lower() in SALTAR or n.startswith('.'): continue
        p = (d + '/' if d else '') + n
        if 'chat' in n.lower(): achadas.append(p)
        pastas_chat(f, p, prof + 1, achadas)
    return achadas


def ler(f, p):
    b = io.BytesIO(); f.retrbinary('RETR /' + p, b.write); return b.getvalue().decode('utf-8', 'replace')


def mudar(txt):
    """Devolve (novo texto, lista do que mudou)."""
    feito = []
    # 1) a textarea da caixa: rows 3 e o texto «Escrever mensagem»
    def tx(m):
        t = m.group(0)
        if not re.search(r'Escreva uma mensagem', t): return t
        t2 = re.sub(r'\brows\s*=\s*"\d+"', 'rows="3"', t)
        if 'rows=' not in t2: t2 = t2.replace('<textarea', '<textarea rows="3"', 1)
        t2 = re.sub(r'Escreva uma mensagem[.…]*', 'Escrever mensagem', t2)
        if t2 != t: feito.append('textarea')
        return t2
    txt = re.sub(r'<textarea\b[^>]*>', tx, txt)
    # placeholder posto pelo JS
    n = len(re.findall(r'Escreva uma mensagem[.…]*', txt))
    if n:
        txt = re.sub(r'Escreva uma mensagem[.…]*', 'Escrever mensagem', txt); feito.append('texto no JS x%d' % n)
    return txt, feito


f = ligar()
pastas = pastas_chat(f)
print('Pastas com «chat»:', pastas or 'nenhuma')
alvos = []
for d in pastas:
    for n, fa in listar(f, d):
        if fa.get('type') != 'file' or not re.search(r'\.(php|js|css|html)$', n): continue
        p = d + '/' + n
        t = ler(f, p)
        if 'Escreva uma mensagem' in t or re.search(r'<textarea', t):
            alvos.append((p, t))
            print('\n==', p)
            for i, l in enumerate(t.splitlines(), 1):
                if CHAVES.search(l) and len(l) < 400: print('%5d: %s' % (i, l.strip()[:300]))
if MODO != 'aplicar':
    print('\nMODO=ver: nada mudou.'); f.quit(); sys.exit(0)
sys.exit('aplicar: ainda por escrever, depois de ver os ficheiros')
