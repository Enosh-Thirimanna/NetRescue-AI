import unittest
import socket
import time
import tempfile
from pathlib import Path
from test_preview import app,Window,open_database,save_device
from checks import explain,ranked
from diagnosis import Guide
from incidents import record


def evaluate(kind='',**values):
    return explain(kind,[[k,v,None,0] for k,v in values.items()])[0]


class DiagnosisTests(unittest.TestCase):
    def test_dns(self):
        values={'Name lookup':'Lookup failed','Known IP 127.0.0.1':'Open'}
        self.assertEqual(evaluate(**values),'Name resolution issue')
        self.assertEqual(evaluate(**{'Name lookup':'Lookup failed'}),'Inconclusive')

    def test_conflict(self):
        self.assertEqual(evaluate(Adapter='0 up',TCP='Open'),'Inconclusive')
        self.assertEqual(evaluate(Ping='No reply'),'Inconclusive')
        self.assertIn('reachable',evaluate(TCP='Open',Ping='No reply'))

    def test_paths(self):
        self.assertIn('local',evaluate(Adapter='0 up',TCP='Timeout'))
        self.assertIn('endpoint',evaluate(Gateway='1 ms',Ping='No reply',TCP='Timeout'))
        self.assertIn('High latency',evaluate('High latency',Ping='7 ms'))
        self.assertIn('Packet loss',evaluate('Packet loss',Ping='1 ms'))

    def test_ranking(self):
        title=evaluate(TCP='Refused')
        self.assertEqual(len(ranked(title,[['TCP','Refused']])),2)
        self.assertEqual(ranked('Inconclusive',[]),[])

    def test_live_review_restart(self):
        with tempfile.TemporaryDirectory() as folder, socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
            path=Path(folder)/'demo.sqlite'
            db=open_database(path)
            save_device(db,'Admin',('Demo','127.0.0.1',port,'Server',10))
            with db:
                for _ in range(2):
                    record(db,1,('2026-12-16T00:00:00+00:00',5,5,1,0))
            w=Window(db)
            w.user='tester'
            w.role='Technician'
            g=Guide(w,1,1)
            for expected in ['Service unavailable','Symptom not reproduced']:
                g.run()
                deadline=time.monotonic()+10
                while not g.start.isEnabled() and time.monotonic()<deadline:
                    app.processEvents()
                    time.sleep(.02)
                self.assertIn(expected,g.report.toPlainText(),g.status.text())
                if expected=='Service unavailable':
                    g.note.setText('Stopped service')
                    g.submit()
                    sock.listen()
            g.reject()
            w.close()
            db.close()
            db=open_database(path)
            self.assertEqual(db.execute('SELECT count(*) FROM diagnoses').fetchone()[0],2)
            self.assertEqual(db.execute('SELECT note FROM reviews').fetchone()[0],'Stopped service')
            self.assertIsNone(db.execute('SELECT recovered FROM incidents').fetchone()[0])
            db.close()
