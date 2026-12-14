import os
os.environ['QT_QPA_PLATFORM']='offscreen'
import unittest
from app import QApplication, Window, QLineEdit, QPushButton, open_database, STYLE
from accounts import register, login, save_device

class Preview(unittest.TestCase):
    def setUp(self):
        self.db=open_database(':memory:')
        self.addCleanup(self.db.close)
        self.w=Window(self.db)
        self.w.show()
        self.addCleanup(self.w.close)

    def click(self,text):
        app.processEvents()
        next(b for b in self.w.findChildren(QPushButton) if b.isVisible() and b.text()==text).click()

    def test_ui(self):
        for w,v in zip(self.w.findChildren(QLineEdit),['tester','test password 99','test password 99']):
            w.setText(v)
        self.click('Create account')
        self.assertEqual(self.w.role,'Admin')
        self.click('Devices')
        self.click('Help')
        self.click('Overview')
        self.click('Sign out')
        self.assertIsNone(self.w.role)

    def test_permissions(self):
        register(self.db,'owner','temporary test password')
        self.assertRaises(ValueError,login,self.db,'owner','bad')
        self.assertRaises(ValueError,register,self.db,'other','temporary test password')
        register(self.db,'staff','temporary test password','Admin')
        self.assertEqual(login(self.db,'staff','temporary test password'),'Technician')
        data=('Test','test.invalid',0,'Computer',30)
        self.assertRaises(ValueError,save_device,self.db,'Technician',data)
        save_device(self.db,'Admin',data)
        self.assertRaises(ValueError,save_device,self.db,'Admin',data)
        self.assertRaises(ValueError,save_device,self.db,'Admin',('x','999.1.1.1',0,'Other',30))
        save_device(self.db,'Admin',('Edited','localhost',80,'Server',60),1)
        self.assertEqual(self.db.execute('select name from endpoints').fetchone()[0],'Edited')

app=QApplication.instance() or QApplication([])
app.setStyleSheet(STYLE)
if __name__=='__main__':
    unittest.main()
