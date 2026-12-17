import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_preview import app,Window,open_database,save_device,QPushButton
from incidents import record
from diagnosis import store,review
from reports import act,snapshot,export,HEADERS,QTableWidget,QComboBox,QLineEdit


class ReportTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/'sample.sqlite'
        self.db=open_database(self.path)
        self.addCleanup(lambda:self.db.close())
        self.db.execute('DROP TABLE incident_actions')
        save_device(self.db,'Admin',('=Demo','127.0.0.1',8765,'Server',10))
        self.samples(0,0)
        run=store(self.db,1,1,'test','TCP failure',[['TCP','Refused','2026-12-16T10:00:00+00:00',1]])
        review(self.db,run,'test','Confirm','Service stopped')
        self.db.close()
        self.db=open_database(self.path)

    def samples(self,offset,tcp):
        with self.db:
            for i in (offset,offset+10):
                record(self.db,1,(f'2026-12-16T10:00:{i:02d}+00:00',5,5,1,tcp))

    def test_upgrade_lifecycle(self):
        act(self.db,'Technician','sam',1,'Acknowledge','')
        self.assertEqual(snapshot(self.db)[0][3],'Acknowledged')
        self.assertRaises(ValueError,act,self.db,'Admin','sam',1,'Close','Early')
        self.samples(20,1)
        self.assertEqual(snapshot(self.db)[0][10],20)
        with patch('reports.now',return_value='2026-12-16T10:00:55+00:00'):
            act(self.db,'Technician','sam',1,'Close','Restored')
        self.db.close()
        self.db=open_database(self.path)
        row=snapshot(self.db,state='Closed')[0]
        self.assertEqual(row[12],45)
        self.assertIn('Service stopped',row[14])
        self.assertIn('Acknowledge',row[15])
        self.assertEqual(row[16],'Restored')
        self.assertRaises(ValueError,act,self.db,'Admin','sam',1,'Close','Repeat')

    def test_filters_and_permissions(self):
        store(self.db,1,None,'test','',[])
        self.assertEqual(len(snapshot(self.db,state='Device check')),1)
        self.assertFalse(snapshot(self.db,device=9))
        self.assertFalse(snapshot(self.db,end='2001-01-01'))
        self.assertRaises(ValueError,act,self.db,'Guest','sam',1,'Note','test')
        self.assertRaises(ValueError,act,self.db,'Admin','sam',1,'Note',' ')

    def test_csv(self):
        act(self.db,'Admin','sam',1,'Note','සේවාව, "test"\nline two')
        path=self.path.with_suffix('.csv')
        rows=snapshot(self.db)
        export(path,rows)
        self.assertRaises(FileExistsError,export,path,rows)
        with path.open(encoding='utf-8-sig',newline='') as stream:
            headers,row=list(csv.reader(stream))
        self.assertEqual(headers,HEADERS)
        self.assertEqual(row[1],"'=Demo")
        self.assertEqual(row[2:],list(map(str,rows[0][2:])))

    def test_page(self):
        from PySide6.QtWidgets import QDateEdit
        from PySide6.QtCore import QDate
        w=Window(self.db)
        self.addCleanup(w.close)
        w.user='sam'
        w.role='Admin'
        w.page('Reports')
        w.show()
        app.processEvents()
        dates=w.findChildren(QDateEdit)
        dates[0].setDate(QDate(2026,12,15))
        dates[1].setDate(QDate(2026,12,17))
        table=w.findChild(QTableWidget)
        self.assertEqual(table.rowCount(),1)
        next(b for b in w.findChildren(QPushButton) if b.text()=='Save action').click()
        self.assertEqual(table.item(0,3).text(),'Acknowledged')
        w.page('Incidents')
        w.auth()
