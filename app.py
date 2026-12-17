import incidents
import os
import sqlite3
import sys
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFormLayout, QDialog, QComboBox, QSpinBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QAbstractItemView)
from PySide6.QtCore import Qt
from monitor import Monitor, show_monitor
from storage import open_database
from accounts import initialize, register, login, save_device

STYLE = """
QWidget {font: 14px 'Segoe UI'; color:#183350; background:#f3f7fc}
QWidget#rail, #rail QLabel {background:#102540; color:white}
QLabel#brand {font-size:22px;font-weight:bold;color:#46deeb}
QLabel#heading {font-size:26px;font-weight:bold}
QLabel#muted {color:#526982}
QLabel#error {color:#b62c35}
QWidget#card {background:white;border-radius:14px}
#card QLabel {background:transparent}
QPushButton {background:#1262cf;color:white;padding:11px 16px;border:none;border-radius:7px;font-weight:bold}
QPushButton:hover {background:#174ea3}
QPushButton#nav {background:#1c3859;text-align:left}
QPushButton#nav:hover {background:#26527d}
QLineEdit,QSpinBox,QComboBox {background:white;border:1px solid #c8d5e6;border-radius:6px;padding:9px}
QLineEdit:focus {border:1px solid #1262cf}
QTableWidget {background:white;border:0;selection-background-color:#d8edff;selection-color:#14305a}
QHeaderView::section {background:#e3edf9;border:0;padding:10px;font-weight:bold}
"""

def panel(layout, name='card', horizontal=False):
    w = QWidget()
    w.setObjectName(name)
    layout.addWidget(w)
    box = (QHBoxLayout if horizontal else QVBoxLayout)(w)
    box.setContentsMargins(22,22,22,22)
    box.setSpacing(14)
    return box


def label(box, text, style=''):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(style)
    w.setWordWrap(True)
    box.addWidget(w)
    return w


def button(box, title, action, style=''):
    w = QPushButton(title)
    w.setObjectName(style)
    w.clicked.connect(lambda: action())
    box.addWidget(w)
    return w


class Window(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        initialize(db)
        self.monitor = Monitor(self)
        QApplication.instance().aboutToQuit.connect(self.monitor.stop)
        self.setWindowTitle('NetRescue AI   •   Desktop preview 0.6')
        self.resize(1010, 625)
        self.root = QHBoxLayout(self)
        self.root.setContentsMargins(0,0,0,0)
        self.auth()

    def clear(self):
        self.monitor.refresh = None
        self.monitor.badge = None
        while self.root.count():
            w = self.root.takeAt(0).widget()
            w.hide()
            w.deleteLater()

    def auth(self, technician=False):
        self.clear()
        if not technician:
            self.monitor.stop()
            self.role = None
        first = not self.db.execute('SELECT 1 FROM users').fetchone()
        create = first or technician
        left = panel(self.root,'rail')
        label(left,'NetRescue AI','brand')
        left.addStretch()
        label(left,'Your local network workspace','heading')
        label(left,'Register the devices you manage. Your inventory stays on this computer.')
        left.addStretch()
        label(left,'DESKTOP   /   0.3')
        box = panel(self.root)
        box.addStretch()
        label(box,'Add technician' if technician else 'Create administrator' if first else 'Welcome back','heading')
        label(box,'Choose a local username and a password of at least 12 characters.' if create else 'Sign in with your local account.','muted')
        fields = []
        for title in ['Username','Password','Repeat password'][:3 if create else 2]:
            w = QLineEdit()
            w.setPlaceholderText(title)
            w.setAccessibleName(title)
            if fields:
                w.setEchoMode(QLineEdit.Password)
            box.addWidget(w)
            fields.append(w)
        error = label(box,'','error')

        def submit():
            name, password = [w.text() for w in fields[:2]]
            try:
                if create:
                    if fields[2].text() != password:
                        raise ValueError('Passwords do not match.')
                    register(self.db,name,password,self.role)
                    if technician:
                        return self.page()
                self.role = login(self.db,name,password)
                self.user = name.strip()
                self.page()
            except (ValueError,sqlite3.Error) as exc:
                error.setText(str(exc))
        fields[-1].returnPressed.connect(submit)
        button(box,'Create account' if create else 'Sign in', submit)
        if technician:
            button(box,'Cancel',self.page)
        box.addStretch()
        fields[0].setFocus()

    def page(self, section='Overview'):
        self.clear()
        nav = panel(self.root,'rail')
        nav.setSpacing(4)
        nav.parentWidget().setFixedWidth(215)
        label(nav,'NetRescue AI','brand')
        for item in ['Overview','Devices','Live monitoring','Incidents','History','Reports','Help']:
            link = button(nav,item,lambda s=item:self.page(s),'nav' if section!=item else '')
            if item == "Incidents":
                self.monitor.badge = link
                link.setText(f"Incidents ({incidents.count(self.db)})")
        nav.addStretch()
        label(nav,self.user+'  /  '+self.role)
        if self.role=='Admin':
            button(nav,'Add technician',lambda:self.auth(True),'nav')
        button(nav,'Sign out',self.auth,'nav')
        box = panel(self.root,'main')
        label(box,section,'heading')
        rows = self.db.execute('SELECT id,name,host,port,category,interval_s FROM endpoints ORDER BY name').fetchall()
        if section=='Overview':
            stats = panel(box,'card',True)
            label(stats,str(len(rows))+' registered','heading')
            label(stats,str(self.db.execute('SELECT COUNT(*) FROM measurements').fetchone()[0])+' measurements','heading')
            info = panel(box)
            label(info,'Monitoring active' if self.monitor.timer.isActive() else 'Monitoring stopped','heading')
            button(info,'Live monitoring',lambda:self.page('Live monitoring'))
            if self.role=='Admin':
                button(info,'Add a device',self.edit)
            button(info,'View devices',lambda:self.page('Devices'))
            box.addStretch()
        elif section in ('Live monitoring','History'):
            show_monitor(self,box,label,button,section=='History')
        elif section=="Incidents":
            incidents.dashboard(self,box,label,button)
        elif section=='Reports':
            from reports import dashboard
            dashboard(self,box,label,button)
        elif section=='Help':
            label(box,'Getting started','heading')
            label(box,'Select an incident or a live device, then choose Guided diagnosis. Run checks, inspect evidence and save a review. Paused devices allow history only.')
            label(box,'1. An administrator registers an authorized device by IP address or hostname.\n\n2. Leave the port unset unless you need a specific TCP service. Choose Live monitoring and press Start monitoring.\n\n3. Technicians can view and search devices. Only administrators can change records.\n\n4. Keep your administrator password safe. This preview has no password reset.')
            label(box,'Local database: '+self.db.execute('PRAGMA database_list').fetchone()[2],'muted')
            box.addStretch()
        else:
            search = QLineEdit()
            search.setPlaceholderText('Search by name, address or category')
            box.addWidget(search)
            table = QTableWidget(len(rows),5)
            table.setHorizontalHeaderLabels(['Name','Address','Port','Type','Interval'])
            table.verticalHeader().hide()
            table.verticalHeader().setDefaultSectionSize(40)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            table.setSelectionBehavior(QAbstractItemView.SelectRows)
            table.setSelectionMode(QAbstractItemView.SingleSelection)
            table.setEditTriggers(QAbstractItemView.NoEditTriggers)
            table.setShowGrid(False)
            box.addWidget(table)
            for i,(_,name,host,port,kind,seconds) in enumerate(rows):
                for j,val in enumerate([name,host,port or '—',kind,str(seconds)+' s']):
                    cell = QTableWidgetItem(str(val))
                    cell.setToolTip(str(val))
                    table.setItem(i,j,cell)
            hint = label(box,'','muted')
            def filter_rows(term):
                count = 0
                for i,row in enumerate(rows):
                    match = term.lower() in ' '.join(map(str,row[1:])).lower()
                    table.setRowHidden(i,not match)
                    count += int(match)
                table.clearSelection()
                hint.setText(f'{count} devices shown' if rows else 'No devices yet. An administrator can add the first device.')
            search.textChanged.connect(filter_rows)
            filter_rows('')
            def selected(remove=False):
                if not table.selectedItems():
                    return hint.setText('Select a device first.')
                row = rows[table.currentRow()]
                if not remove:
                    return self.edit(row)
                if QMessageBox.question(self,'Remove device','Remove this device from the inventory?') == QMessageBox.Yes:
                    try:
                        with self.db:
                            self.monitor.jobs.pop(row[0],None)
                            self.db.execute('DELETE FROM endpoints WHERE id=?',(row[0],))
                        self.page('Devices')
                    except sqlite3.Error:
                        hint.setText('Cannot remove this record. Check stored history and database access.')
            if self.role=='Admin':
                actions = panel(box,'card',True)
                button(actions,'Add device',self.edit)
                button(actions,'Edit selected',selected)
                button(actions,'Remove',lambda:selected(True))

    def edit(self,row=None):
        dialog = QDialog(self)
        dialog.setWindowTitle('Edit device' if row else 'Add device')
        dialog.setMinimumWidth(400)
        box = QVBoxLayout(dialog)
        form = QFormLayout()
        box.addLayout(form)
        name,host = QLineEdit(),QLineEdit()
        port,interval = QSpinBox(),QSpinBox()
        port.setRange(0,65535)
        port.setSpecialValueText('Not set')
        interval.setRange(5,3600)
        interval.setValue(30)
        kind = QComboBox()
        kind.addItems(['Computer','Router','Phone','Server','Other'])
        for caption,w in zip(['Device name','IP or hostname','TCP port','Category','Interval (seconds)'],[name,host,port,kind,interval]):
            form.addRow(caption,w)
        if row:
            name.setText(row[1])
            host.setText(row[2])
            port.setValue(row[3])
            kind.setCurrentText(row[4])
            interval.setValue(row[5])
        error = label(box,'Only register devices you are authorized to manage.','muted')
        def save():
            try:
                if row and (host.text().strip().lower()!=row[2] or port.value()!=row[3]) and self.db.execute('SELECT 1 FROM measurements WHERE endpoint_id=? UNION ALL SELECT 1 FROM diagnoses WHERE device=?',(row[0],row[0])).fetchone():
                    raise ValueError('Pause this device and add a separate address to preserve history.')
                if row:
                    self.monitor.jobs.pop(row[0],None)
                    self.monitor.due.pop(row[0],None)
                save_device(self.db,self.role,(name.text(),host.text(),port.value(),kind.currentText(),interval.value()),row[0] if row else None)
                dialog.accept()
            except (ValueError,sqlite3.Error) as exc:
                error.setText(str(exc))
        button(box,'Save device',save)
        if dialog.exec():
            self.page('Devices')
        dialog.deleteLater()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet(STYLE)
    folder = Path(os.environ.get('LOCALAPPDATA',Path.home())) / 'NetRescueAI'
    try:
        folder.mkdir(parents=True,exist_ok=True)
        db = open_database(folder/'network.sqlite')
        window = Window(db)
        window.show()
        app.exec()
        db.close()
    except (OSError,sqlite3.Error) as exc:
        QMessageBox.critical(None,'Storage unavailable',str(exc))
