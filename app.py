import csv
import os

from flask import Flask, render_template

app = Flask(__name__)


def ler_csv(nome):
    caminho = os.path.join(os.path.dirname(__file__), nome)
    if not os.path.exists(caminho):
        return []
    with open(caminho, newline='', encoding='utf-8') as arquivo:
        return list(csv.DictReader(arquivo))


@app.route('/')
def index():
    pedidos = ler_csv('pedidos_exemplo.csv')
    estoque = ler_csv('estoque_exemplo.csv')
    return render_template('index.html', pedidos=pedidos, estoque=estoque)


if __name__ == '__main__':
    porta = int(os.environ.get('PORT', '5000'))
    app.run(host='0.0.0.0', port=porta)
