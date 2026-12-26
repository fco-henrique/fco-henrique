"""Gera cards SVG de dados públicos do GitHub sem serviços de renderização."""
import json
import os
from collections import Counter
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import quote

USUARIO = "fco-henrique"
API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
TEMAS = {
    "": ("#ffffff", "#24292f", "#866500", "#d0d7de", "#57606a"),
    "-dark": ("#0d1117", "#f0f6fc", "#f6ca46", "#30363d", "#abb6c5"),
}
CORES = ["#e3b341", "#56a8e6", "#56b87e", "#b39ddb", "#e78885", "#8795a1"]


def api(path):
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "perfil-fco-henrique"}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    try:
        with urlopen(Request(API + path, headers=headers), timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        # Se o token de Actions não puder ler outro repositório público,
        # tenta a mesma consulta pública sem credenciais.
        if TOKEN and error.code in (403, 404):
            headers.pop("Authorization", None)
            with urlopen(Request(API + path, headers=headers), timeout=30) as response:
                return json.load(response)
        raise


def coletar():
    perfil = api(f"/users/{USUARIO}")
    repos = []
    pagina = 1
    while True:
        lote = api(f"/users/{USUARIO}/repos?type=owner&per_page=100&page={pagina}")
        repos.extend(r for r in lote if not r.get("private") and not r.get("fork"))
        if len(lote) < 100:
            break
        pagina += 1
    linguagens = Counter()
    for repo in repos:
        nome = quote(repo["name"], safe="")
        linguagens.update(api(f"/repos/{USUARIO}/{nome}/languages"))
    return {
        "Repositórios próprios": len(repos),
        "Estrelas recebidas": sum(r["stargazers_count"] for r in repos),
        "Forks recebidos": sum(r["forks_count"] for r in repos),
        "Seguidores": perfil["followers"],
    }, linguagens


def texto(x, y, valor, cor, tamanho=14, extra=""):
    return (f'<text x="{x}" y="{y}" fill="{cor}" font-size="{tamanho}" {extra}>'
            f'{escape(str(valor))}</text>')


def card(titulo, conteudo, tema):
    fundo, tinta, destaque, borda, suave = tema
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="440" height="216" '
        'viewBox="0 0 440 216" role="img">'
        f'<title>{escape(titulo)}</title>'
        f'<rect x="1" y="1" width="438" height="214" rx="10" fill="{fundo}" stroke="{borda}"/>'
        '<g font-family="Arial, Helvetica, sans-serif">'
        + texto(22, 34, titulo, destaque, 19, 'font-weight="700"')
        + conteudo + '</g></svg>'
    )


def estatisticas(dados, tema):
    _, tinta, destaque, borda, suave = tema
    conteudo = ""
    for i, (rotulo, valor) in enumerate(dados.items()):
        y = 66 + i * 34
        conteudo += texto(22, y, rotulo, suave, 15)
        conteudo += texto(418, y, f"{valor:,}".replace(",", "."), tinta, 17,
                          'text-anchor="end" font-weight="700"')
    conteudo += texto(22, 203, "Dados públicos · sem repositórios de terceiros (forks)", suave, 10)
    return card("Estatísticas", conteudo, tema)


def linguagens_svg(dados, tema):
    _, tinta, destaque, borda, suave = tema
    total = sum(dados.values())
    if not total:
        return card("Linguagens mais usadas", texto(22, 85, "Nenhuma linguagem identificada.", suave), tema)
    lista = dados.most_common(5)
    restantes = total - sum(n for _, n in lista)
    if restantes > 0:
        lista.append(("Outras", restantes))
    conteudo = ""
    x = 22.0
    for i, (nome, bytes_) in enumerate(lista):
        largura = 396 * bytes_ / total
        conteudo += f'<rect x="{x:.3f}" y="52" width="{largura:.3f}" height="12" fill="{CORES[i]}"/>'
        x += largura
        col, linha = i % 2, i // 2
        px, py = 22 + col * 204, 89 + linha * 35
        legenda = nome if len(nome) <= 15 else nome[:14] + "…"
        conteudo += f'<circle cx="{px+4}" cy="{py-4}" r="4" fill="{CORES[i]}"/>'
        conteudo += texto(px+14, py, legenda, tinta, 12)
        percentual = f"{100*bytes_/total:.1f}%".replace(".", ",")
        conteudo += texto(px+190, py, percentual, suave, 12, 'text-anchor="end"')
    conteudo += texto(22, 203, "Distribuição por bytes em repositórios públicos próprios", suave, 10)
    return card("Linguagens mais usadas", conteudo, tema)


def gerar(dados, linguagens, destino):
    destino.mkdir(parents=True, exist_ok=True)
    for sufixo, tema in TEMAS.items():
        (destino / f"estatisticas{sufixo}.svg").write_text(estatisticas(dados, tema), encoding="utf-8")
        (destino / f"linguagens{sufixo}.svg").write_text(linguagens_svg(linguagens, tema), encoding="utf-8")


if __name__ == "__main__":
    gerar(*coletar(), Path("dist"))
