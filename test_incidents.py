import unittest
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from test_preview import app, Window, open_database
from incidents import record, count, configure, limits, QTableWidget, QComboBox, QSpinBox


class Alerts(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/'demo.sqlite'
        old = sqlite3.connect(self.path)
        old.executescript(Path(__file__).with_name('schema.sql').read_text().split('CREATE TABLE IF NOT EXISTS alert_limits')[0])
        old.execute("INSERT INTO endpoints(name,host,port,category,interval_s) VALUES('Local','127.0.0.1',8765,'Computer',30)")
        old.execute("INSERT INTO measurements(endpoint_id,observed_utc,sent,replies) VALUES(1,'2026-12-15T00:00:00Z',5,0)")
        old.commit()
        old.close()
        self.db = open_database(self.path)
        self.addCleanup(lambda:self.db.close())

    def sample(self, replies=5, avg=10, tcp=1, sent=5):
        with self.db:
            record(self.db,1,('2026-12-16T12:00:00+00:00',sent,replies,avg,tcp))

    def test_upgrade_repeat_restart_recovery(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM measurements').fetchone()[0],1)
        self.sample(0,None,0)
        self.assertEqual(count(self.db),0)
        self.sample(0,None,0)
        self.sample(0,None,0)
        self.assertEqual(count(self.db),2)
        self.assertEqual(self.db.execute('SELECT failures FROM incidents').fetchall(),[(3,),(3,)])
        self.db.close()
        self.db = open_database(self.path)
        self.sample()
        self.assertEqual(count(self.db),2)
        self.sample()
        self.assertEqual(count(self.db),0)
        self.sample(0,None)
        self.sample(0,None)
        self.assertEqual(count(self.db),1)

    def test_boundaries(self):
        configure(self.db,'Admin',150,40)
        for _ in range(2):
            self.sample(4,149)
        self.assertEqual(count(self.db),0)
        self.sample(3,150)
        self.sample(2,151)
        self.assertEqual(count(self.db),2)
        configure(self.db,'Admin',200,60)
        self.sample(3,150)
        self.sample(3,150)
        self.assertEqual(count(self.db),2)

    def test_unknown_breaks_run(self):
        self.sample(0,None,0)
        self.sample(0,None,None,0)
        self.sample(0,None,0)
        self.assertEqual(count(self.db),0)
        self.assertEqual(self.db.execute('SELECT count(*) FROM skipped_checks').fetchone()[0],2)

    def test_rules_and_access(self):
        self.assertRaises(PermissionError,configure,self.db,'Technician',1,1)
        self.assertRaises(sqlite3.IntegrityError,configure,self.db,'Admin',0,0)
        self.assertEqual(limits(self.db),(150,20))

    def test_dashboard(self):
        w=Window(self.db)
        self.addCleanup(w.close)
        w.user='tester'
        w.role='Technician'
        w.page('Incidents')
        w.show()
        app.processEvents()
        self.assertFalse(w.findChild(QSpinBox).isEnabled())
        table=w.findChild(QTableWidget)
        self.sample(4)
        self.sample(4)
        w.monitor.refresh()
        self.assertEqual(table.rowCount(),1)
        self.sample()
        self.sample()
        w.monitor.refresh()
        self.assertEqual(table.rowCount(),0)
        w.findChild(QComboBox).setCurrentIndex(1)
        self.assertEqual(table.item(0,4).text(),'Recovered')
        w.auth()
