import csv
import io
import os
from collections import Counter, defaultdict

from flask import Flask, Response, render_template

app = Flask(__name__)


def brl(valor):
    try:
        numero = float(valor)
    except Exception:
        numero = 0.0
    texto = f"{numero:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    return f"R$ {texto}"


app.jinja_env.globals['brl'] = brl


def ler_csv(nome):
    caminho = os.path.join(os.path.dirname(__file__), nome)
    if not os.path.exists(caminho):
        return []
    with open(caminho, newline='', encoding='utf-8') as arquivo:
        return list(csv.DictReader(arquivo))


def montar_dados():
    pedidos = []
    total = 0.0
    por_dia = defaultdict(lambda: {'pedidos': 0, 'total': 0.0})
    totais_cliente = Counter()
    qtd_cliente = Counter()
    qtd_produto = Counter()
    for item in ler_csv('pedidos_exemplo.csv'):
        try:
            valor = float(item.get('valor') or 0)
        except ValueError:
            valor = 0.0
        try:
            quantidade = int(item.get('quantidade') or 1)
        except ValueError:
            quantidade = 1
        situacao = (item.get('situacao') or item.get('status') or '').lower()
        if 'entregue' in situacao:
            status = 'entregue'
            rotulo = 'Entregue'
        elif 'confirmar' in situacao or 'pendente' in situacao:
            status = 'pendente'
            rotulo = 'Falta confirmar'
        else:
            status = 'confirmado'
            rotulo = 'Confirmado'
        pedido = {
            'data': item.get('data', ''),
            'cliente': item.get('cliente', ''),
            'produto': item.get('produto', ''),
            'quantidade': quantidade,
            'valor': valor,
            'total': valor,
            'status': status,
            'situacao': rotulo,
        }
        pedidos.append(pedido)
        total += valor
        info_dia = por_dia[pedido['data']]
        info_dia['pedidos'] += 1
        info_dia['total'] += valor
        totais_cliente[pedido['cliente']] += valor
        qtd_cliente[pedido['cliente']] += 1
        qtd_produto[pedido['produto']] += quantidade
    estoque = []
    for item in ler_csv('estoque_exemplo.csv'):
        try:
            atual = int(float(item.get('quantidade') or 0))
        except ValueError:
            atual = 0
        estoque.append({'produto': item.get('produto', ''), 'estoque_atual': atual})
    baixo = [e for e in estoque if e['estoque_atual'] <= 3]
    pendentes = [p for p in pedidos if p['status'] == 'pendente']
    ticket = total / len(pedidos) if pedidos else 0.0
    top_clientes = [(nome, qtd_cliente[nome], valor) for nome, valor in totais_cliente.most_common(5)]
    dados = {
        'total': total,
        'ticket': ticket,
        'n': len(pedidos),
        'pendentes': pendentes,
        'baixo': baixo,
        'por_dia': dict(sorted(por_dia.items())),
        'top_clientes': top_clientes,
        'por_produto': [{'produto': nome, 'qtd': qtd} for nome, qtd in qtd_produto.most_common()],
    }
    return pedidos, estoque, dados


@app.route('/')
def index():
    pedidos, estoque, dados = montar_dados()
    return render_template('index.html', pedidos=pedidos, estoque=estoque, dados=dados)


@app.route('/download')
def download():
    pedidos, estoque, dados = montar_dados()
    saida = io.StringIO()
    escritor = csv.writer(saida)
    escritor.writerow(['Data', 'Cliente', 'Produto', 'Quantidade', 'Valor', 'Situacao'])
    for pedido in pedidos:
        escritor.writerow([pedido['data'], pedido['cliente'], pedido['produto'], pedido['quantidade'], f"{pedido['valor']:.2f}", pedido['situacao']])
    return Response(saida.getvalue(), mimetype='text/csv; charset=utf-8', headers={'Content-Disposition': 'attachment; filename=pedidos-organizados.csv'})


if __name__ == '__main__':
    porta = int(os.environ.get('PORT', '5000'))
    app.run(host='0.0.0.0', port=porta)
