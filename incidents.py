"""Evaluate each stored measurement once, in the same SQLite transaction."""
from datetime import datetime
from PySide6.QtWidgets import (QTableWidget,QTableWidgetItem,QAbstractItemView,
                               QComboBox,QSpinBox,QHBoxLayout)
from PySide6.QtGui import QColor

PING, TCP, RTT, LOSS = 'No ping reply', 'TCP failure', 'High latency', 'Packet loss'


def limits(db):
    return db.execute('SELECT latency,loss FROM alert_limits').fetchone()


def configure(db, role, latency, loss):
    if role != 'Admin':
        raise PermissionError('Administrator required')
    with db:
        for kind, old, new in zip((RTT, LOSS), limits(db), (latency, loss)):
            if old != new:
                db.execute('''DELETE FROM streaks WHERE kind=? AND endpoint NOT IN
                    (SELECT endpoint FROM incidents WHERE kind=? AND recovered IS NULL)''',(kind,kind))
        db.execute('UPDATE alert_limits SET latency=?,loss=?',(latency,loss))


def record(db, key, row):
    stamp, sent, replies, avg, tcp = row
    sample = db.execute('''INSERT INTO measurements
        (endpoint_id,observed_utc,sent,replies,mean_ms,tcp_ok) VALUES(?,?,?,?,?,?)''',
        (key,*row)).lastrowid
    latency, loss = limits(db)
    port = db.execute('SELECT port FROM endpoints WHERE id=?',(key,)).fetchone()[0]
    if sent != 5:
        db.execute('INSERT INTO skipped_checks VALUES(?,?,?)',(sample,'Ping',f'{sent}/5 valid attempts'))
    if port and tcp is None:
        db.execute('INSERT INTO skipped_checks VALUES(?,?,?)',(sample,'TCP','No usable service result'))
    # Complete silence is handled by the ping rule alone. It cannot confirm
    # recovery of a partial-loss or latency incident.
    valid = sent == 5
    rules = [(PING, int(not replies) if valid else None,1),
             (TCP, 1-tcp if port and tcp is not None else None,1),
             (RTT, avg if valid else None, latency),
             (LOSS, 20*(5-replies) if valid and replies else None,loss)]
    for kind, value, limit in rules:
        pair = (key,kind)
        active = db.execute('SELECT id,threshold FROM incidents WHERE endpoint=? AND kind=? AND recovered IS NULL',pair).fetchone()
        if active:
            limit = active[1]
        prior = db.execute('SELECT previous FROM streaks WHERE endpoint=? AND kind=?',pair).fetchone()
        db.execute('DELETE FROM streaks WHERE endpoint=? AND kind=?',pair)
        if value is None:
            continue
        bad = value >= limit
        if active and bad:
            db.execute('UPDATE incidents SET latest=?, failures=failures+1 WHERE id=?',(sample,active[0]))
        elif bad != bool(active):
            if not prior:
                db.execute('INSERT INTO streaks VALUES(?,?,?)',(*pair,sample))
            elif active:
                db.execute('UPDATE incidents SET recovered=?,latest=? WHERE id=?',(stamp,sample,active[0]))
            else:
                severity = 'Critical' if kind in (PING,TCP) else 'Warning'
                db.execute('''INSERT INTO incidents
                    (endpoint,kind,severity,threshold,opened,first_sample,latest)
                    VALUES(?,?,?,?,?,?,?)''',(*pair,severity,limit,stamp,prior[0],sample))


def count(db):
    return db.execute('SELECT count(*) FROM incidents WHERE recovered IS NULL').fetchone()[0]


def local(stamp):
    return datetime.fromisoformat(stamp).astimezone().strftime('%Y-%m-%d %H:%M:%S') if stamp else '—'


def dashboard(w, box, label, button):
    db = w.db
    bar = QHBoxLayout()
    box.addLayout(bar)
    summary = label(bar,'')
    mode = QComboBox()
    mode.addItems(['Open','Recovered','All'])
    bar.addWidget(mode)
    table = QTableWidget(0,7)
    table.setHorizontalHeaderLabels(['ID','Device','Condition','Severity','State','Failures','Opened'])
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    box.addWidget(table,1)
    detail = label(box,'','muted')
    rows = []

    def describe():
        i = table.currentRow()
        if not 0 <= i < len(rows):
            detail.setText('Select an incident to inspect evidence.' if rows else 'No matching incidents.')
            return
        ident,name,kind,level,end,n,start,limit,first,last,host,port = rows[i]
        target = host + (f'  •  port {port}' if port else '')
        rule = {RTT:f'RTT ≥ {limit} ms',LOSS:f'Loss ≥ {limit}%',PING:'0/5 replies',TCP:'TCP failed'}[kind]
        text = [f'{target}  •  {rule}  •  Recovered: {local(end)}']
        for title,sid in [('First failure',first),('Latest evidence',last)]:
            t,r,a,c = db.execute('SELECT observed_utc,replies,mean_ms,tcp_ok FROM measurements WHERE id=?',(sid,)).fetchone()
            value = {TCP:{0:'Failed',1:'Open',None:'Unknown'}[c],PING:f'{r}/5 replies',
                     RTT:f'{a} ms',LOSS:f'{20*(5-r)}% loss'}[kind]
            text.append(f'{title}   {local(t)}   •   {value}')
        detail.setText('\n'.join(text))

    def refresh():
        current = table.currentRow()
        keep = rows[current][0] if 0 <= current < len(rows) else None
        where = ['i.recovered IS NULL','i.recovered IS NOT NULL','1'][mode.currentIndex()]
        rows[:] = db.execute('''SELECT i.id,e.name,i.kind,i.severity,i.recovered,i.failures,i.opened,
            i.threshold,i.first_sample,i.latest,e.host,e.port FROM incidents i
            JOIN endpoints e ON e.id=i.endpoint WHERE '''+where+' ORDER BY i.id DESC').fetchall()
        summary.setText(f'{count(db)} open   •   {len(rows)} shown')
        table.blockSignals(True)
        table.setRowCount(len(rows))
        selected = 0
        for i,(ident,name,kind,level,end,n,start,*_) in enumerate(rows):
            if ident == keep:
                selected = i
            for j,v in enumerate([ident,name,kind,level,'Recovered' if end else 'Open',n,local(start)]):
                item = QTableWidgetItem(str(v))
                if j in (3,4):
                    item.setForeground(QColor('#087257' if end else '#b42332' if level=='Critical' else '#995100'))
                table.setItem(i,j,item)
        table.resizeColumnsToContents()
        if rows:
            table.selectRow(selected)
        table.blockSignals(False)
        describe()

    table.itemSelectionChanged.connect(describe)
    mode.currentIndexChanged.connect(refresh)
    w.monitor.refresh = refresh
    refresh()
    options = QHBoxLayout()
    box.addLayout(options)
    fields = []
    for title,value,maximum in zip(['Latency ≥ ms','Loss ≥ %'],limits(db),[60000,80]):
        label(options,title)
        spin = QSpinBox()
        spin.setRange(1,maximum)
        spin.setValue(value)
        spin.setEnabled(w.role=='Admin')
        options.addWidget(spin)
        fields.append(spin)
    hint = label(box,'Two consecutive failures open an incident. Two healthy samples mark recovery. No ping reply alone does not prove a device is offline.','muted')
    if w.role=='Admin':
        def save():
            configure(db,w.role,*(f.value() for f in fields))
            hint.setText('Saved. Open incidents retain their original thresholds.')
        button(options,'Save limits',save)
    def diagnose():
        from diagnosis import show
        if table.currentRow()<0:
            return detail.setText('Choose an incident first.')
        key=rows[table.currentRow()][0]
        device=db.execute('SELECT endpoint FROM incidents WHERE id=?',(key,)).fetchone()[0]
        show(w,device,key)
    button(box,'Guided diagnosis  •  selected incident',diagnose)
