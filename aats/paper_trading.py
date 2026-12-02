"""Local paper-only ledger. Prices and amounts are EUR; no wallet or RPC writes."""
import sqlite3
import math
from datetime import datetime, timezone
from contextlib import contextmanager

class PaperEngine:
    def __init__(self, path='paper.sqlite3'):
        self.path = path
        with self.tx() as c:
            c.execute('CREATE TABLE IF NOT EXISTS account (id INTEGER PRIMARY KEY, cash REAL, halted INTEGER)')
            c.execute('INSERT OR IGNORE INTO account VALUES (1,100,0)')
            c.execute('CREATE TABLE IF NOT EXISTS positions (mint TEXT PRIMARY KEY, quantity REAL, cost REAL, entry REAL)')
            c.execute('CREATE TABLE IF NOT EXISTS trades (id INTEGER PRIMARY KEY, time TEXT, mint TEXT, side TEXT, quantity REAL, price REAL, fee REAL, pnl REAL)')
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.path, timeout=15)
        c.row_factory=sqlite3.Row
        try:
            c.execute('BEGIN IMMEDIATE')
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()
    @staticmethod
    def positive(v):
        v=float(v)
        if not math.isfinite(v) or v<=0: raise ValueError('Invalid positive value')
        return v
    @staticmethod
    def now(): return datetime.now(timezone.utc).isoformat()
    def halt(self, enabled=True):
        with self.tx() as c: c.execute('UPDATE account SET halted=? WHERE id=1',(int(enabled),))
    def buy(self, mint, price_eur, amount_eur, *, approved=False):
        price=self.positive(price_eur)*1.005
        amount=self.positive(amount_eur)
        if not isinstance(mint,str) or not mint.strip(): raise ValueError('Missing mint')
        if approved is not True: raise ValueError('Agent approval required')
        with self.tx() as c:
            a=c.execute('SELECT * FROM account').fetchone()
            n,exposure=c.execute('SELECT COUNT(*),COALESCE(SUM(cost),0) FROM positions').fetchone()
            pnl=c.execute("SELECT COALESCE(SUM(pnl),0) FROM trades WHERE side='SELL' AND substr(time,1,10)=?",(self.now()[:10],)).fetchone()[0]
            if a['halted'] or amount>10 or amount>a['cash'] or n>=3 or exposure+amount>30 or pnl<=-3: raise ValueError('Risk limit or emergency stop')
            if c.execute('SELECT 1 FROM positions WHERE mint=?',(mint,)).fetchone(): raise ValueError('Duplicate position')
            fee=amount*.003
            qty=(amount-fee)/price
            self.positive(qty)
            c.execute('INSERT INTO positions VALUES (?,?,?,?)',(mint,qty,amount,price))
            c.execute('UPDATE account SET cash=cash-? WHERE id=1',(amount,))
            c.execute('INSERT INTO trades(time,mint,side,quantity,price,fee,pnl) VALUES (?,?,?,?,?,?,?)',(self.now(),mint,'BUY',qty,price,fee,0))
    def sell(self,mint,price_eur):
        price=self.positive(price_eur)*.995
        with self.tx() as c:
            p=c.execute('SELECT * FROM positions WHERE mint=?',(mint,)).fetchone()
            if p is None: raise ValueError('No position')
            gross=self.positive(p['quantity']*price)
            fee=gross*.003
            net=gross-fee
            pnl=net-p['cost']
            c.execute('DELETE FROM positions WHERE mint=?',(mint,))
            c.execute('UPDATE account SET cash=cash+? WHERE id=1',(net,))
            c.execute('INSERT INTO trades(time,mint,side,quantity,price,fee,pnl) VALUES (?,?,?,?,?,?,?)',(self.now(),mint,'SELL',p['quantity'],price,fee,pnl))
            return pnl
    def snapshot(self):
        with self.tx() as c:
            return {'account':dict(c.execute('SELECT * FROM account').fetchone()),'positions':[dict(r) for r in c.execute('SELECT * FROM positions')],'history':[dict(r) for r in c.execute('SELECT * FROM trades ORDER BY id DESC')]}
