"""Local snapshots. The table and CSV share the same filtered rows."""
import csv
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QAbstractItemView,QComboBox,QDateEdit,QFileDialog,
    QHBoxLayout,QLineEdit,QTableWidget,QTableWidgetItem,QTextBrowser)
from checks import now
from incidents import local


def act(db, role, user, key, action, note):
    if role not in ('Admin','Technician'):
        raise ValueError('Sign in as an administrator or technician.')
    if action not in ('Acknowledge','Note','Close'):
        raise ValueError('Unknown action.')
    if action!='Acknowledge' and not note.strip():
        raise ValueError('Enter a note or describe the resolution first.')
    with db:
        found=db.execute('SELECT recovered FROM incidents WHERE id=?',(key,)).fetchone()
        if not found:
            raise ValueError('Choose an incident.')
        previous={x[0] for x in db.execute('SELECT action FROM incident_actions WHERE incident=?',(key,))}
        if 'Close' in previous:
            raise ValueError('Already closed.')
        if action=='Acknowledge' and action in previous:
            raise ValueError('Already acknowledged.')
        if action=='Close' and not found[0]:
            raise ValueError('Wait for monitoring to confirm recovery before closing.')
        db.execute('INSERT INTO incident_actions(incident,action,operator,stamp,note) VALUES(?,?,?,?,?)',
                   (key,action,user,now(),note.strip()))


def seconds(start,end):
    if not end:
        return ''
    return int((datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds())


def runs(db,incident=None,run=None):
    lines=[]
    for key,t,user,ev,result in db.execute('''SELECT id,checked,operator,evidence,result FROM diagnoses
            WHERE incident=? OR id=? ORDER BY id''',(incident,run)):
        title,why,step,causes=json.loads(result)
        lines.extend([f'Run {key} • {local(t)} • {user}',title,why,*causes,'Next steps: '+step])
        for name,value,stamp,elapsed in json.loads(ev):
            lines.append(f'{local(stamp)} • {name} • {value} ({elapsed} ms elapsed)')
        for stamp,who,vote,note in db.execute('SELECT reviewed,operator,decision,note FROM reviews WHERE diagnosis=? ORDER BY id',(key,)):
            lines.append(f'{local(stamp)} • {who} • {vote} • {note}')
    return '\n'.join(lines)


HEADERS=['ID','Device','Problem','State','Opened (local)','Severity','Address','Port','Failures',
         'Recovered (local)','Seconds to recovery','Closed (local)','Seconds to closure',
         'First evidence','Diagnosis and reviews','Actions','Resolution']


def snapshot(db,device=None,state='All',start='',end='9999-12-31'):
    rows=[]
    def included(dev,t):
        return (device is None or dev==device) and start<=local(t)[:10]<=end
    sql='''SELECT i.id,e.id,e.name,i.kind,i.opened,i.recovered,i.severity,e.host,e.port,i.failures,
           m.observed_utc,m.sent,m.replies,m.mean_ms,m.tcp_ok
           FROM incidents i JOIN endpoints e ON e.id=i.endpoint
           JOIN measurements m ON m.id=i.first_sample ORDER BY i.id DESC'''
    for key,dev,name,kind,t,recovered,level,host,port,n,obs,sent,rtt_count,avg,tcp in db.execute(sql):
        if not included(dev,t):
            continue
        actions=list(db.execute('SELECT stamp,operator,action,note FROM incident_actions WHERE incident=? ORDER BY id',(key,)))
        closed=next((a for a in actions if a[2]=='Close'),None)
        ack=any(a[2]=='Acknowledge' for a in actions)
        status='Closed' if closed else 'Recovered' if recovered else 'Acknowledged' if ack else 'Open'
        if state!='All' and state!=status:
            continue
        trail='\n'.join(f'{local(s)} • {u} • {a} • {msg}' for s,u,a,msg in actions)
        stamp=closed[0] if closed else None
        service={1:'Open',0:'Failed',None:'Unknown'}[tcp]
        evidence=f'{local(obs)} • {rtt_count}/{sent} replies • RTT {avg if avg is not None else "—"} ms • TCP {service}'
        rows.append([key,name,kind,status,local(t),level,host,port,n,local(recovered),seconds(t,recovered),
                     local(stamp),seconds(t,stamp),evidence,runs(db,incident=key),trail,closed[3] if closed else ''])
    if state in ('All','Device check'):
        for key,dev,name,t,host,port in db.execute('''SELECT d.id,e.id,e.name,d.checked,e.host,e.port FROM diagnoses d
              JOIN endpoints e ON e.id=d.device WHERE d.incident IS NULL'''):
            if included(dev,t):
                rows.append([f'Run {key}',name,'Manual check','Device check',local(t),'',host,port,
                             '','','','','','',runs(db,run=key),'',''])
    return sorted(rows,key=lambda r:r[4],reverse=True)


def export(path,rows):
    def safe(value):
        if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@')):
            return "'"+value
        return value
    with open(path,'x',encoding='utf-8-sig',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(HEADERS)
        writer.writerows([safe(v) for v in row] for row in rows)


def dashboard(w,box,label,button):
    db=w.db
    bar=QHBoxLayout()
    box.addLayout(bar)
    devices=QComboBox()
    devices.addItem('All devices',None)
    for key,name,host,port in db.execute('SELECT id,name,host,port FROM endpoints ORDER BY name'):
        devices.addItem(f'{name} ({host} • {port})',key)
    devices.setMaximumWidth(220)
    states=QComboBox()
    states.addItems(['All','Open','Acknowledged','Recovered','Closed','Device check'])
    bar.addWidget(devices)
    bar.addWidget(states)
    label(bar,'From')
    dates=[]
    for value in (QDate.currentDate().addMonths(-1),QDate.currentDate()):
        if dates:
            label(bar,'To')
        edit=QDateEdit(value)
        edit.setDisplayFormat('yyyy-MM-dd')
        edit.setCalendarPopup(True)
        bar.addWidget(edit)
        dates.append(edit)
    summary=label(box,'')
    table=QTableWidget(0,6)
    table.setHorizontalHeaderLabels(HEADERS[:6])
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setMinimumHeight(85)
    box.addWidget(table,1)
    detail=QTextBrowser()
    detail.setStyleSheet('background:white; border:1px solid #cad8e8; padding:6px')
    detail.setMinimumHeight(95)
    box.addWidget(detail,1)
    editbar=QHBoxLayout()
    box.addLayout(editbar)
    choice=QComboBox()
    choice.addItems(['Acknowledge','Note','Close'])
    editbar.addWidget(choice)
    note=QLineEdit()
    note.setMaxLength(500)
    note.setPlaceholderText('Observation or resolution • omit secrets')
    editbar.addWidget(note)
    status=label(box,'','muted')
    rows=[]

    def current():
        i=table.currentRow()
        return rows[i] if 0<=i<len(rows) else None

    def describe():
        note.clear()
        choice.setCurrentIndex(0)
        row=current()
        enabled=bool(row and row[3] not in ('Closed','Device check'))
        for control in (note,choice,submit):
            control.setEnabled(enabled)
        detail.setPlainText('\n'.join(f'{k}   {v}' for k,v in zip(HEADERS,row) if v!='') if row else 'No records in this selection.')

    def refresh(*args):
        old=current()
        start,end=[d.date().toString('yyyy-MM-dd') for d in dates]
        rows.clear()
        try:
            rows.extend(snapshot(db,devices.currentData(),states.currentText(),start,end))
            status.setText('Filter by local opening date or manual check date. Refresh before exporting.' if start<=end else 'From must be on or before To.')
        except (sqlite3.Error,ValueError) as exc:
            status.setText('Report unavailable. '+str(exc))
        active=sum(r[3] in ('Open','Acknowledged') for r in rows)
        closed=sum(r[3]=='Closed' for r in rows)
        recovered=sum(r[3]=='Recovered' for r in rows)
        summary.setText(f'{len(rows)} records   •   {active} active   •   {recovered} recovered   •   {closed} closed   •   {len(rows)-active-closed-recovered} manual')
        table.blockSignals(True)
        table.setRowCount(len(rows))
        selected=0
        for i,row in enumerate(rows):
            if old and old[0]==row[0]:
                selected=i
            for j,v in enumerate(row[:6]):
                table.setItem(i,j,QTableWidgetItem(str(v)))
        table.resizeColumnsToContents()
        if rows:
            table.selectRow(selected)
        table.blockSignals(False)
        describe()
        download.setEnabled(bool(rows))

    def save():
        row=current()
        if not row:
            return
        try:
            act(db,w.role,w.user,row[0],choice.currentText(),note.text())
            refresh()
            status.setText(f'Action saved for incident #{row[0]}.')
        except (sqlite3.Error,ValueError) as exc:
            status.setText(str(exc))

    def download_csv():
        dest,_=QFileDialog.getSaveFileName(w,'Private report • choose a new filename',
                 str(Path.home()/'NetRescue-report.csv'),'CSV (*.csv)')
        if dest:
            try:
                export(dest if dest.lower().endswith('.csv') else dest+'.csv',rows)
                status.setText(f'Exported {len(rows)} records. Keep device addresses and technician notes private.')
            except FileExistsError:
                status.setText('Choose a new filename. Existing reports are preserved.')
            except OSError as exc:
                status.setText(str(exc))

    submit=button(editbar,'Save action',save)
    footer=QHBoxLayout()
    box.addLayout(footer)
    button(footer,'Refresh',refresh)
    download=button(footer,'Export filtered CSV',download_csv)
    table.itemSelectionChanged.connect(describe)
    for control in (devices,states):
        control.currentIndexChanged.connect(refresh)
    for d in dates:
        d.dateChanged.connect(refresh)
    refresh()
