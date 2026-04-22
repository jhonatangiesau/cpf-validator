from flask import Flask, render_template, request, redirect, session
import requests
import re
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)
app.secret_key = "segredo_sistema_123"

SENHA_ACESSO = "nossosegredinho"

API_KEY = "c183794b0a776d3e56e8b194689cdb0f60cc1a9757b2cfcf15cfe0eb218f2bb5"
API_URL = "https://apicpf.com/api/consulta"


def limpar_cpf(cpf):
    return re.sub(r"\D", "", cpf)


def normalizar_data(data):
    return data.replace("-", "/")


def formatar_nome(nome):
    return " ".join(p.capitalize() for p in nome.lower().split())


def consultar_cpf(registro):

    cpf_digitado = limpar_cpf(registro["cpf"])
    nascimento_digitado = normalizar_data(registro["nascimento"])

    try:

        headers = {
            "X-API-KEY": API_KEY
        }

        r = requests.get(
            f"{API_URL}?cpf={cpf_digitado}",
            headers=headers,
            timeout=10
        )

        data = r.json()

        if "nome" not in data:

            return (
                f"Nome: ---\n"
                f"CPF: {registro['cpf']} (CPF INCORRETO)\n"
                f"Data Nascimento: {registro['nascimento']}\n"
                f"Parentesco: {registro['parentesco']}"
            )

        nome = formatar_nome(data["nome"])
        cpf_api = limpar_cpf(data.get("cpf", cpf_digitado))
        nascimento_api = data.get("data_nascimento", "").replace("-", "/")

        erro_cpf = ""
        erro_data = ""

        if cpf_api != cpf_digitado:
            erro_cpf = " (CPF INCORRETO)"

        if nascimento_api and nascimento_api != nascimento_digitado:
            erro_data = " (DATA INCORRETA)"

        return (
            f"Nome: {nome}\n"
            f"CPF: {cpf_digitado}{erro_cpf}\n"
            f"Data Nascimento: {registro['nascimento']}{erro_data}\n"
            f"Parentesco: {registro['parentesco'].capitalize()}"
        )

    except:

        return (
            f"Nome: ---\n"
            f"CPF: {registro['cpf']} (ERRO CONSULTA)\n"
            f"Data Nascimento: {registro['nascimento']}\n"
            f"Parentesco: {registro['parentesco']}"
        )


def processar_bloco(texto):

    linhas = [l.strip() for l in texto.split("\n") if l.strip()]

    registros = []

    for i in range(0, len(linhas), 3):

        if i + 2 < len(linhas):

            registros.append({
                "cpf": linhas[i],
                "nascimento": linhas[i+1],
                "parentesco": linhas[i+2]
            })

    registros = registros[:15]

    with ThreadPoolExecutor(max_workers=15) as executor:
        resultados = list(executor.map(consultar_cpf, registros))

    return "\n\n".join(resultados)


@app.route("/login", methods=["GET", "POST"])
def login():

    erro = ""

    if request.method == "POST":

        if request.form["senha"] == SENHA_ACESSO:

            session["logado"] = True
            return redirect("/")

        else:
            erro = "Senha incorreta"

    return render_template("login.html", erro=erro)


@app.route("/", methods=["GET", "POST"])
def index():

    if not session.get("logado"):
        return redirect("/login")

    resultado = ""
    dados = ""

    if request.method == "POST":

        dados = request.form["dados"]
        resultado = processar_bloco(dados)

    return render_template("index.html", resultado=resultado, dados=dados)


@app.route("/logout")
def logout():

    session.clear()
    return redirect("/login")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)