from flask import Flask, request, redirect, session, render_template_string
import sqlite3

app = Flask(__name__)
app.secret_key = "isabot2_secret"

# ================= BANCO DE DADOS =================
def conectar_db():
    return sqlite3.connect("isabot2.db")

def criar_tabelas():
    db = conectar_db()
    c = db.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        usuario TEXT PRIMARY KEY,
        senha TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS progresso (
        usuario TEXT PRIMARY KEY,
        pontos INTEGER,
        nivel INTEGER
    )
    """)

    db.commit()
    db.close()

criar_tabelas()

# ================= PERSONALIDADES =================
PERSONALIDADE_NORMAL = """
Você é a Isabot 2.0 🤖.
Converse de forma amigável e simples.
"""

PERSONALIDADE_ESTUDO = """
Você é a Isabot 2.0 🤖 no modo estudo.
Explique passo a passo, com exemplos simples.
Seja paciente.
"""

# ================= HTML LOGIN =================
HTML_LOGIN = """
<style>
body {
    background:#0f172a;
    color:white;
    font-family: Arial;
    text-align:center;
    padding-top:60px;
}
input, button {
    padding:10px;
    margin:5px;
    border-radius:8px;
    border:none;
}
button {
    background:#22c55e;
}
</style>

<h2>🤖 Isabot 2.0</h2>

<form method="POST">
<input name="usuario" placeholder="Usuário" required><br>
<input type="password" name="senha" placeholder="Senha" required><br>
<button>Entrar / Criar</button>
</form>

<p>{{ msg }}</p>
"""

# ================= HTML CHAT MODERNO =================
HTML_CHAT = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
<meta charset="UTF-8">
<title>Isabot 2.0 🤖</title>

<style>
* { box-sizing: border-box; }

body {
    margin: 0;
    background: #0f172a;
    font-family: Arial, sans-serif;
    color: white;
}

.app {
    max-width: 420px;
    margin: auto;
    height: 100vh;
    display: flex;
    flex-direction: column;
    background: #020617;
}

.header {
    padding: 15px;
    text-align: center;
    font-weight: bold;
    font-size: 18px;
    border-bottom: 1px solid #1e293b;
}

.chat {
    flex: 1;
    padding: 12px;
    overflow-y: auto;
}

.msg-user {
    max-width: 80%;
    background: #2563eb;
    padding: 10px;
    border-radius: 16px 16px 0 16px;
    margin: 8px 0 8px auto;
}

.msg-bot {
    max-width: 80%;
    background: #1e293b;
    padding: 10px;
    border-radius: 16px 16px 16px 0;
    margin: 8px auto 8px 0;
}

.digitando {
    font-size: 13px;
    color: #94a3b8;
    margin-left: 12px;
    animation: piscar 1.5s infinite;
}

@keyframes piscar {
    0% { opacity: 0.4; }
    50% { opacity: 1; }
    100% { opacity: 0.4; }
}

.form {
    display: flex;
    padding: 10px;
    border-top: 1px solid #1e293b;
}

.form input {
    flex: 1;
    padding: 12px;
    border-radius: 20px;
    border: none;
    font-size: 15px;
}

.form button {
    margin-left: 8px;
    width: 45px;
    height: 45px;
    border-radius: 50%;
    border: none;
    background: #22c55e;
    font-size: 18px;
}

.logout {
    text-align: center;
    font-size: 12px;
    padding-bottom: 5px;
}

.logout a {
    color: #94a3b8;
    text-decoration: none;
}
</style>
</head>

<body>
<div class="app">

<div class="header">🤖 Isabot 2.0</div>

<div class="chat">
{% if ultima %}
<div class="msg-user">{{ ultima }}</div>
{% endif %}

{% if resposta %}
<div class="msg-bot">{{ resposta|safe }}</div>
{% endif %}
</div>

<div id="digitando" class="digitando" style="display:none;">
Isabot 2.0 está digitando...
</div>

<form class="form" method="POST">
<input name="msg" placeholder="Digite sua mensagem..." required>
<button>➤</button>
</form>

<div class="logout">
<a href="/logout">Sair</a>
</div>

</div>

<script>
const form = document.querySelector("form");
const digitando = document.getElementById("digitando");
form.addEventListener("submit", () => {
    digitando.style.display = "block";
});
</script>

</body>
</html>
"""

# ================= FUNÇÕES =================
def pegar_progresso(usuario):
    db = conectar_db()
    c = db.cursor()
    c.execute("SELECT pontos, nivel FROM progresso WHERE usuario=?", (usuario,))
    dados = c.fetchone()

    if not dados:
        c.execute("INSERT INTO progresso VALUES (?, 0, 1)", (usuario,))
        db.commit()
        pontos, nivel = 0, 1
    else:
        pontos, nivel = dados

    db.close()
    return pontos, nivel

def atualizar_progresso(usuario):
    pontos, nivel = pegar_progresso(usuario)
    pontos += 5
    nivel = pontos // 20 + 1

    db = conectar_db()
    c = db.cursor()
    c.execute(
        "UPDATE progresso SET pontos=?, nivel=? WHERE usuario=?",
        (pontos, nivel, usuario)
    )
    db.commit()
    db.close()

    return pontos, nivel

# ================= ROTAS =================
@app.route("/", methods=["GET", "POST"])
def login():
    msg = ""
    if request.method == "POST":
        usuario = request.form["usuario"]
        senha = request.form["senha"]

        db = conectar_db()
        c = db.cursor()
        c.execute("SELECT * FROM usuarios WHERE usuario=?", (usuario,))
        user = c.fetchone()

        if user:
            if user[1] == senha:
                session["usuario"] = usuario
                session["modo"] = "normal"
                return redirect("/chat")
            else:
                msg = "Senha incorreta ❌"
        else:
            c.execute("INSERT INTO usuarios VALUES (?, ?)", (usuario, senha))
            db.commit()
            session["usuario"] = usuario
            session["modo"] = "normal"
            msg = "Conta criada ✅"

        db.close()

    return render_template_string(HTML_LOGIN, msg=msg)

@app.route("/chat", methods=["GET", "POST"])
def chat():
    if "usuario" not in session:
        return redirect("/")

    resposta = ""
    ultima = ""
    usuario = session["usuario"]

    if request.method == "POST":
        msg = request.form["msg"]
        ultima = msg

        if msg == "/estudo":
            session["modo"] = "estudo"
            resposta = "📘 Modo estudo ativado!"
        elif msg == "/conversa":
            session["modo"] = "normal"
            resposta = "💬 Modo conversa ativado!"
        else:
            resposta = "🤖 Estou aprendendo cada vez mais com você!"

        pontos, nivel = atualizar_progresso(usuario)
        resposta += f"<br><br>⭐ Pontos: {pontos} | 🧠 Nível: {nivel}"

    return render_template_string(
        HTML_CHAT,
        resposta=resposta,
        ultima=ultima
    )

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
