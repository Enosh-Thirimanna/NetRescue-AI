import incidents
import os, re, socket, subprocess, threading, time, sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QTableWidget,QTableWidgetItem,QAbstractItemView

def parse(data):
    match=re.search(rb'time[=<]([0-9.]+)\s*ms',data,re.I)
    if match:
        return float(match[1])
    if re.search(rb'timed out|100% packet loss|destination .*unreachable',data,re.I):
        return None
    raise ValueError('Unknown ping format')

def ping(host):
    args=['ping.exe','-n','1','-w','1000',host] if os.name=='nt' else ['ping','-c','1','-W','1',host]
    return parse(subprocess.run(args,capture_output=True,timeout=4,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).stdout)

def measure(host,port,cancel):
    tcp=None
    if port:
        try:
            with socket.create_connection((host,port),timeout=2):
                tcp=1
        except socket.gaierror:
            pass
        except OSError:
            tcp=0
    times=[]
    sent=0
    for n in range(5):
        if cancel.is_set():
            return
        try:
            value=ping(host)
        except (ValueError,OSError,subprocess.TimeoutExpired):
            break
        sent+=1
        if value is not None:
            times.append(value)
        if n<4:
            cancel.wait(.25)
    return datetime.now(timezone.utc).isoformat(timespec='seconds'),sent,len(times),sum(times)/len(times) if times else None,tcp

def format_row(stamp,sent,replies,avg,tcp):
    if not stamp:
        return ['Unknown']+['—']*5
    state='Unknown'
    if replies:
        state='Degraded' if replies<sent or tcp==0 else 'Reachable'
    elif tcp==1:
        state='Service up'
    elif sent:
        state='No reply'
    return [state,f'{replies}/{sent}',f'{avg:.1f} ms' if replies else '—',
        f'{100*(sent-replies)/sent:.0f}%' if sent else '—',
        {None:'—',0:'Failed',1:'Open'}[tcp],datetime.fromisoformat(stamp).astimezone().strftime('%m-%d %H:%M:%S')]

class Monitor:
    def __init__(self,w):
        self.db=w.db
        self.pool=ThreadPoolExecutor(2)
        self.timer=QTimer(w)
        self.timer.timeout.connect(self.tick)
        self.refresh=None
        self.cancel=threading.Event()
        self.jobs={}
        self.due={}
        self.error=''

    def stop(self):
        self.timer.stop()
        self.cancel.set()
        for job,_ in self.jobs.values():
            job.cancel()
        self.jobs.clear()
        self.due.clear()

    def start(self):
        self.cancel=threading.Event()
        self.error=''
        self.timer.start(500)
        self.tick()

    def tick(self):
        try:
            targets={i:(h,p,s) for i,h,p,s in self.db.execute('SELECT id,host,port,interval_s FROM endpoints WHERE paused=0')}
            for key,(job,target) in list(self.jobs.items()):
                if not job.done():
                    continue
                del self.jobs[key]
                if targets.get(key)!=target:
                    continue
                row=job.result()
                if row:
                    with self.db:
                        incidents.record(self.db,key,row)
                    if hasattr(self,"badge") and self.badge:
                        self.badge.setText(f"Incidents ({incidents.count(self.db)})")
                    if self.refresh:
                        self.refresh()
            now=time.monotonic()
            for key in sorted(targets,key=lambda i:self.due.get(i,0)):
                if len(self.jobs)>=2:
                    break
                if key not in self.jobs and self.due.get(key,0)<=now:
                    h,p,s=targets[key]
                    self.jobs[key]=(self.pool.submit(measure,h,p,self.cancel),targets[key])
                    self.due[key]=now+s
        except Exception as exc:
            self.stop()
            self.error=str(exc)
            if self.refresh:
                self.refresh()

def show_monitor(w,box,label,button,history):
    m=w.monitor
    note=label(box,'','muted')
    table=QTableWidget(0,7)
    table.setHorizontalHeaderLabels(['Device','Last result','Replies','Avg RTT','Loss','TCP','Local time'])
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    box.addWidget(table)
    keys=[]
    def refresh():
        sql='SELECT e.id,e.name,e.paused,m.observed_utc,m.sent,m.replies,m.mean_ms,m.tcp_ok FROM endpoints e '
        sql+=('JOIN measurements m ON m.endpoint_id=e.id ORDER BY m.id DESC LIMIT 100' if history else
              'LEFT JOIN measurements m ON m.id=(SELECT max(id) FROM measurements WHERE endpoint_id=e.id) ORDER BY e.id')
        rows=w.db.execute(sql).fetchall()
        keys.clear()
        table.setRowCount(len(rows))
        for i,(key,name,paused,*sample) in enumerate(rows):
            keys.append(key)
            values=format_row(*sample)
            if paused and not history:
                values[0]='Paused'
            for j,text in enumerate([name]+values):
                table.setItem(i,j,QTableWidgetItem(text))
        table.resizeColumnsToContents()
        note.setText(m.error or ('Latest 100 samples • reopen to refresh' if history else
            ('Monitoring active' if m.timer.isActive() else 'Stopped')+' • Last saved results'))
    refresh()
    if not history:
        m.refresh=refresh
        def toggle():
            if m.timer.isActive():
                m.stop()
            else:
                m.start()
            w.page('Live monitoring')
        button(box,'Stop monitoring' if m.timer.isActive() else 'Start monitoring',toggle)
        def diagnose():
            from diagnosis import show
            if table.currentRow()<0:
                return note.setText("Select a device first.")
            show(w,keys[table.currentRow()])
        button(box,"Guided diagnosis  •  selected device",diagnose)
        def pause():
            if table.currentRow()<0:
                return note.setText('Select a device first.')
            key=keys[table.currentRow()]
            with w.db:
                w.db.execute('UPDATE endpoints SET paused=1-paused WHERE id=?',(key,))
            m.jobs.pop(key,None)
            m.due.pop(key,None)
            refresh()
        if w.role=='Admin':
            button(box,'Pause / resume selected',pause)
    label(box,'Five ping attempts per sample. No reply may mean ICMP is blocked. Unknown means insufficient data. Windows <1 ms counts as 1 ms. TCP requires a configured port.','muted')
