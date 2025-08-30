#!/usr/bin/env python3
# -- coding: utf-8 --
"""
SISTEMA ESTOQUE FARMA (com interface Tkinter)
---------------------------------------------
- Cadastro de medicamentos (com lote e validade)
- Movimentações (entrada/saída)
- Atualização de estoque
- Busca por nome/lote
- Alertas de validade
- Exclusão de medicamentos e movimentações
- Persistência em SQLite
- Interface gráfica Tkinter
"""

import sqlite3
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, messagebox

DB_NAME = "estoque_farma.db"

# ---------- BANCO DE DADOS ----------
def criar_bd():
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS medicamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            quantidade_atual INTEGER NOT NULL,
            lote TEXT,
            validade TEXT
        )""")
        cur.execute("""
        CREATE TABLE IF NOT EXISTS movimentacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_medicamento INTEGER NOT NULL,
            tipo TEXT CHECK(tipo IN ('Entrada','Saída')) NOT NULL,
            quantidade INTEGER NOT NULL,
            data_hora TEXT NOT NULL,
            destino TEXT,
            responsavel TEXT,
            FOREIGN KEY(id_medicamento) REFERENCES medicamentos(id)
        )""")
        conn.commit()

# ---------- FUNÇÕES PRINCIPAIS ----------
def cadastrar_medicamento(nome, qtd, lote, validade):
    try:
        qtd = int(qtd)
    except ValueError:
        messagebox.showerror("Erro", "Quantidade inválida.")
        return
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO medicamentos (nome, quantidade_atual, lote, validade) VALUES (?, ?, ?, ?)",
                    (nome, qtd, lote, validade))
        conn.commit()
    messagebox.showinfo("Sucesso", "Medicamento cadastrado!")
    atualizar_lista_meds()

def listar_medicamentos(filtro=""):
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        if filtro:
            cur.execute("SELECT id, nome, quantidade_atual, lote, validade FROM medicamentos WHERE nome LIKE ? OR lote LIKE ? ORDER BY nome",
                        (f"%{filtro}%", f"%{filtro}%"))
        else:
            cur.execute("SELECT id, nome, quantidade_atual, lote, validade FROM medicamentos ORDER BY nome")
        return cur.fetchall()

def registrar_movimentacao(id_med, tipo, qtd, destino, responsavel):
    data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("SELECT quantidade_atual FROM medicamentos WHERE id = ?", (id_med,))
        atual = cur.fetchone()
        if not atual:
            messagebox.showerror("Erro", "Medicamento não encontrado.")
            return
        qtd_atual = atual[0]
        qtd = int(qtd)
        if tipo == "Entrada":
            novo_qtd = qtd_atual + qtd
        else:
            if qtd > qtd_atual:
                messagebox.showerror("Erro", "Estoque insuficiente.")
                return
            novo_qtd = qtd_atual - qtd
        cur.execute("UPDATE medicamentos SET quantidade_atual = ? WHERE id = ?", (novo_qtd, id_med))
        cur.execute("""INSERT INTO movimentacoes 
                    (id_medicamento, tipo, quantidade, data_hora, destino, responsavel) 
                    VALUES (?, ?, ?, ?, ?, ?)""", (id_med, tipo, qtd, data_hora, destino, responsavel))
        conn.commit()
    messagebox.showinfo("Sucesso", "Movimentação registrada!")
    atualizar_lista_meds()

def consultar_movimentacoes():
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("""
        SELECT mv.id, m.nome, mv.tipo, mv.quantidade, mv.data_hora, mv.destino, mv.responsavel
        FROM movimentacoes mv
        JOIN medicamentos m ON m.id = mv.id_medicamento
        ORDER BY mv.data_hora DESC
        """)
        return cur.fetchall()

def excluir_medicamento(id_med):
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM medicamentos WHERE id = ?", (id_med,))
        conn.commit()
    messagebox.showinfo("Sucesso", "Medicamento excluído!")
    atualizar_lista_meds()

def excluir_movimentacao(id_mov):
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM movimentacoes WHERE id = ?", (id_mov,))
        conn.commit()
    messagebox.showinfo("Sucesso", "Movimentação excluída!")

def verificar_alertas_validade():
    hoje = datetime.now().date()
    alertas = []
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("SELECT nome, validade FROM medicamentos WHERE validade IS NOT NULL")
        for nome, validade in cur.fetchall():
            try:
                data_val = datetime.strptime(validade, "%Y-%m-%d").date()
                if data_val < hoje:
                    alertas.append(f"{nome} VENCIDO em {validade}")
                elif data_val <= hoje + timedelta(days=30):
                    alertas.append(f"{nome} vence em {validade}")
            except:
                pass
    return alertas

# ---------- INTERFACE ----------
def atualizar_lista_meds(filtro=""):
    for item in tree_meds.get_children():
        tree_meds.delete(item)
    for med in listar_medicamentos(filtro):
        tree_meds.insert("", "end", values=med)

def abrir_cadastro():
    win = tk.Toplevel(root)
    win.title("Cadastrar Medicamento")
    tk.Label(win, text="Nome").grid(row=0, column=0)
    tk.Label(win, text="Quantidade").grid(row=1, column=0)
    tk.Label(win, text="Lote").grid(row=2, column=0)
    tk.Label(win, text="Validade (AAAA-MM-DD)").grid(row=3, column=0)
    nome = tk.Entry(win); nome.grid(row=0, column=1)
    qtd = tk.Entry(win); qtd.grid(row=1, column=1)
    lote = tk.Entry(win); lote.grid(row=2, column=1)
    validade = tk.Entry(win); validade.grid(row=3, column=1)
    tk.Button(win, text="Salvar", command=lambda: [cadastrar_medicamento(nome.get(), qtd.get(), lote.get(), validade.get()), win.destroy()]).grid(row=4, column=0, columnspan=2)

def abrir_movimentacao():
    win = tk.Toplevel(root)
    win.title("Registrar Movimentação")
    tk.Label(win, text="ID Medicamento").grid(row=0, column=0)
    tk.Label(win, text="Tipo (Entrada/Saída)").grid(row=1, column=0)
    tk.Label(win, text="Quantidade").grid(row=2, column=0)
    tk.Label(win, text="Destino").grid(row=3, column=0)
    tk.Label(win, text="Responsável").grid(row=4, column=0)
    id_med = tk.Entry(win); id_med.grid(row=0, column=1)
    tipo = tk.Entry(win); tipo.grid(row=1, column=1)
    qtd = tk.Entry(win); qtd.grid(row=2, column=1)
    destino = tk.Entry(win); destino.grid(row=3, column=1)
    resp = tk.Entry(win); resp.grid(row=4, column=1)
    tk.Button(win, text="Salvar", command=lambda: [registrar_movimentacao(id_med.get(), tipo.get(), qtd.get(), destino.get(), resp.get()), win.destroy()]).grid(row=5, column=0, columnspan=2)

def abrir_movimentacoes():
    win = tk.Toplevel(root)
    win.title("Histórico de Movimentações")
    tree = ttk.Treeview(win, columns=("id", "med", "tipo", "qtd", "data", "destino", "resp"), show="headings")
    for col in ("id", "med", "tipo", "qtd", "data", "destino", "resp"):
        tree.heading(col, text=col)
    tree.pack(fill="both", expand=True)
    for mov in consultar_movimentacoes():
        tree.insert("", "end", values=mov)

def excluir_item():
    sel = tree_meds.selection()
    if not sel:
        return
    item = tree_meds.item(sel[0])
    med_id = item["values"][0]
    if messagebox.askyesno("Confirmar", "Deseja excluir este medicamento?"):
        excluir_medicamento(med_id)

# ---------- MAIN ----------
criar_bd()
root = tk.Tk()
root.title("Sistema Estoque Farma")

frame = tk.Frame(root)
frame.pack(fill="both", expand=True)

tk.Label(frame, text="Buscar:").pack(side="left")
entry_busca = tk.Entry(frame)
entry_busca.pack(side="left")
tk.Button(frame, text="Filtrar", command=lambda: atualizar_lista_meds(entry_busca.get())).pack(side="left")

tree_meds = ttk.Treeview(root, columns=("id", "nome", "qtd", "lote", "validade"), show="headings")
for col in ("id", "nome", "qtd", "lote", "validade"):
    tree_meds.heading(col, text=col)
tree_meds.pack(fill="both", expand=True)

btns = tk.Frame(root)
btns.pack(fill="x")
tk.Button(btns, text="Cadastrar", command=abrir_cadastro).pack(side="left")
tk.Button(btns, text="Movimentação", command=abrir_movimentacao).pack(side="left")
tk.Button(btns, text="Histórico", command=abrir_movimentacoes).pack(side="left")
tk.Button(btns, text="Excluir", command=excluir_item).pack(side="left")

# Alertas validade
alertas = verificar_alertas_validade()
if alertas:
    messagebox.showwarning("Alertas de Validade", "\n".join(alertas))

atualizar_lista_meds()
root.mainloop()
