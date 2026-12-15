import unittest,time,socket,threading
from unittest.mock import patch
from test_preview import app,Window,open_database,save_device
from monitor import measure,parse,format_row

class Tests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse(b'time<1ms'),1)
        self.assertIsNone(parse(b'Request timed out.'))
        self.assertRaises(ValueError,parse,b'unknown')
    def test_service(self):
        with socket.socket() as s, patch('monitor.ping',side_effect=OSError):
            s.bind(('127.0.0.1',0))
            s.listen()
            self.assertEqual(measure(*s.getsockname(),threading.Event())[-1],1)
    def test_live(self):
        db=open_database(':memory:')
        w=Window(db)
        w.user='test'
        w.role='Admin'
        save_device(db,'Admin',('Test','127.0.0.1',0,'Computer',30))
        w.page('Live monitoring')
        with patch('monitor.ping',side_effect=[2,None,4,2,4]):
            w.monitor.start()
            end=time.monotonic()+5
            while w.monitor.jobs and time.monotonic()<end:
                app.processEvents()
                time.sleep(.02)
            row=db.execute('SELECT observed_utc,sent,replies,mean_ms,tcp_ok FROM measurements').fetchone()
            self.assertEqual(format_row(*row)[1:4],['4/5','3.0 ms','20%'])
        w.page('History')
        w.auth()
        self.assertFalse(w.monitor.timer.isActive())
        w.close()
        db.close()
