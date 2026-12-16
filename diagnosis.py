"""Incident-specific review dialog shared with Live monitoring."""
import ipaddress
import json
import sqlite3
import sys
from pathlib import Path
from PySide6.QtCore import QProcess,QTimer
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QComboBox,
                                QTextBrowser,QLineEdit,QLabel,QPushButton)
from checks import now,explain,ranked
from incidents import local


def store(db,device,incident,user,kind,events):
    result=explain(kind,events)
    result.append(ranked(result[0],events))
    with db:
        return db.execute('INSERT INTO diagnoses(device,incident,checked,operator,evidence,result) VALUES(?,?,?,?,?,?)',
            (device,incident,now(),user,json.dumps(events),json.dumps(result))).lastrowid


def review(db,key,user,decision,note):
    if not note.strip():
        raise ValueError('Enter your observation before saving.')
    with db:
        db.execute('INSERT INTO reviews(diagnosis,reviewed,operator,decision,note) VALUES(?,?,?,?,?)',
                   (key,now(),user,decision,note.strip()))


class Guide(QDialog):
    def __init__(self,w,device,incident=None):
        super().__init__(w)
        self.db,self.user,self.device,self.incident=w.db,w.user,device,incident
        name,self.host,self.port,self.paused=self.db.execute(
            'SELECT name,host,port,paused FROM endpoints WHERE id=?',(device,)).fetchone()
        self.kind=''
        self.setWindowTitle('NetRescue AI  •  Guided diagnosis')
        self.resize(780,560)
        box=QVBoxLayout(self)
        title=QLabel('Guided diagnosis')
        title.setObjectName('heading')
        box.addWidget(title)
        self.target=f'{name}   •   {self.host}   •   TCP {self.port or "off"}'
        if incident:
            self.kind,opened=self.db.execute('SELECT kind,opened FROM incidents WHERE id=? AND endpoint=?',
                                              (incident,device)).fetchone()
            self.target+=f'   •   #{incident} {self.kind}   •   {local(opened)}'
        heading=QLabel()
        from PySide6.QtCore import Qt
        heading.setTextFormat(Qt.PlainText)
        heading.setText(self.target)
        heading.setWordWrap(True)
        box.addWidget(heading)
        choices=QHBoxLayout()
        box.addLayout(choices)
        self.direct=QComboBox()
        self.peer=QComboBox()
        self.direct.addItem('Same service IP (optional)', '')
        self.peer.addItem('Reference service (optional)',None)
        try:
            ipaddress.ip_address(self.host)
            named=False
        except ValueError:
            named=True
        for host,p in self.db.execute('SELECT host,port FROM endpoints WHERE paused=0 AND port>0 AND id!=?',(device,)):
            self.peer.addItem(f'{host}  •  {p}',(host,p))
            try:
                ipaddress.ip_address(host)
            except ValueError:
                continue
            if named and p==self.port:
                self.direct.addItem(host,host)
        if named and self.port:
            choices.addWidget(self.direct)
        choices.addWidget(self.peer)
        self.start=QPushButton('Run checks')
        self.start.setEnabled(not self.paused)
        choices.addWidget(self.start)
        box.addWidget(QLabel('Only select authorized devices. Choose a comparison IP only for the same service.'))
        self.history=QComboBox()
        box.addWidget(self.history)
        self.report=QTextBrowser()
        self.report.setStyleSheet('background:white; border:1px solid #ccd9e8; padding:8px')
        box.addWidget(self.report,1)
        bottom=QHBoxLayout()
        box.addLayout(bottom)
        self.vote=QComboBox()
        self.vote.addItems(['Confirm','Reject','Unsure'])
        self.note=QLineEdit()
        self.note.setMaxLength(500)
        self.note.setPlaceholderText('What did you observe? Leave out passwords.')
        self.save=QPushButton('Save review')
        for widget in (self.vote,self.note,self.save):
            bottom.addWidget(widget)
        self.status=QLabel()
        self.status.setWordWrap(True)
        box.addWidget(self.status)
        self.process=QProcess(self)
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.timeout)
        self.process.finished.connect(self.finished_run)
        self.process.errorOccurred.connect(self.error)
        self.start.clicked.connect(self.run)
        self.history.currentIndexChanged.connect(self.display)
        self.save.clicked.connect(self.submit)
        self.cancelled=False
        self.reload()

    def reload(self):
        self.history.blockSignals(True)
        self.history.clear()
        for key,t,who,incident in self.db.execute('''SELECT id,checked,operator,incident FROM diagnoses
                WHERE device=? AND (? IS NULL OR incident=?) ORDER BY id DESC''',
                (self.device,self.incident,self.incident)):
            scope=f'Incident #{incident}' if incident else 'Device check'
            self.history.addItem(f'Run {key}   •   {local(t)}   •   {scope}   •   {who}',key)
        self.history.blockSignals(False)
        self.display()

    def display(self):
        key=self.history.currentData()
        self.note.clear()
        self.vote.setCurrentIndex(2)
        self.save.setEnabled(bool(key))
        if not key:
            self.report.setPlainText('No previous checks here.\n\nRun checks to collect fresh evidence. The app does not change network settings or restart services.')
            return
        events,result=self.db.execute('SELECT evidence,result FROM diagnoses WHERE id=?',(key,)).fetchone()
        title,why,step,causes=json.loads(result)
        lines=['FINDING   •   '+title,why,'','POSSIBLE CAUSES IN CHECK ORDER', *([f'{i}. {c}' for i,c in enumerate(causes,1)] or ['Insufficient evidence to rank causes.']),'','NEXT STEPS',step,'','EVIDENCE   •   local time']
        linked=self.db.execute('SELECT incident FROM diagnoses WHERE id=?',(key,)).fetchone()[0]
        if linked:
            kind,t,sent,replies,avg,tcp=self.db.execute("""SELECT i.kind,m.observed_utc,m.sent,m.replies,m.mean_ms,m.tcp_ok
                FROM incidents i JOIN measurements m ON m.id=i.first_sample WHERE i.id=?""",(linked,)).fetchone()
            lines.append(f"{local(t)}   |   First failure • {kind} • {replies}/{sent} replies • RTT {avg if avg is not None else '—'} ms • TCP { {0:'Failed',1:'Open',None:'—'}[tcp] }")
        for name,value,t,duration in json.loads(events):
            lines.append(f'{local(t)}   |   {name}   •   {value}   ({duration} ms elapsed)')
        for t,user,decision,note in self.db.execute('SELECT reviewed,operator,decision,note FROM reviews WHERE diagnosis=? ORDER BY id',(key,)):
            lines.extend(['',f'{local(t)}   •   {user}   •   {decision}',note])
        self.report.setPlainText('\n'.join(lines))

    def submit(self):
        try:
            review(self.db,self.history.currentData(),self.user,self.vote.currentText(),self.note.text())
            self.display()
            self.status.setText('Review saved with this run.')
        except (ValueError,sqlite3.Error) as exc:
            self.status.setText(str(exc))

    def run(self):
        if self.paused or self.process.state()!=QProcess.NotRunning:
            return
        self.cancelled=False
        self.start.setEnabled(False)
        self.status.setText('Checking now…  Up to 30 seconds. Close this window to cancel.')
        args=[self.host,self.port,self.direct.currentData(),self.peer.currentData()]
        self.timer.start(30000)
        self.process.start(sys.executable,[str(Path(__file__).with_name('checks.py')),json.dumps(args)])

    def timeout(self):
        self.cancelled=True
        self.process.kill()
        self.status.setText('Deadline reached. No diagnosis saved. Review the target and retry.')

    def error(self,code):
        if code==QProcess.FailedToStart:
            self.timer.stop()
            self.start.setEnabled(True)
            self.status.setText('Unable to start the Python check process.')

    def finished_run(self,code,status):
        self.timer.stop()
        self.start.setEnabled(not self.paused)
        raw=bytes(self.process.readAllStandardOutput())
        if self.cancelled:
            return
        if code:
            self.status.setText('Check process failed. Verify checks.py and the Python environment.')
            return
        try:
            store(self.db,self.device,self.incident,self.user,self.kind,json.loads(raw))
            self.reload()
            self.status.setText('Saved locally. A check does not close an incident.')
        except (ValueError,sqlite3.Error) as exc:
            self.status.setText('Could not save results. '+str(exc))

    def done(self,result):
        self.cancelled=True
        self.timer.stop()
        if self.process.state()!=QProcess.NotRunning:
            self.process.kill()
            self.process.waitForFinished(1000)
        super().done(result)


def show(w,device,incident=None):
    dialog=Guide(w,device,incident)
    dialog.exec()
    dialog.deleteLater()
