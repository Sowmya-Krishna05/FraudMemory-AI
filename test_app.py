import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import app
from replay import cases

class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        settings=patch.multiple(app,DB=Path(t.name)/'db',LIVE=False,MODE='Local')
        settings.start()
        self.addCleanup(settings.stop)
    def call(self,i=0,label=None,**fields):
        x=dict(zip(app.FIELDS,cases[i]))
        return app.handle(dict(action='retain' if label else 'review',case=dict(x,**fields),label=label))
    def test_repeat(self):
        self.assertEqual(self.call(1)['score'],35)
        self.call(0,'Fraud')
        self.assertEqual(self.call(1)['score'],90)
        self.assertEqual(self.call(2)['score'],0)
    def test_conflict(self):
        self.call(0,'Fraud')
        self.call(1,'Genuine',amount=200)
        self.assertTrue(self.call(1)['conflict'])
        self.assertEqual(self.call(1)['score'],75)
    def test_duplicate(self):
        self.call(0,'Fraud')
        with self.assertRaises(ValueError): self.call(0,'Fraud')
    def test_inputs(self):
        for field in [dict(amount=-1),dict(device='<script>'),dict(new='no'),dict(amount=True)]:
            with self.assertRaises(ValueError): self.call(**field)
    def test_cap(self):
        self.call(0,'Fraud')
        self.call(0,'Fraud',amount=300)
        self.assertEqual(self.call(0,amount=40000)['score'],100)
    @patch.object(app,'LIVE',True)
    @patch.object(app,'remote')
    def test_remote(self,remote):
        remote.return_value={'success':True}
        uid=self.call(0,'Fraud')['saved']
        self.assertEqual(remote.call_args.args[1]['items'][0]['metadata']['case_id'],uid)
        remote.return_value={'results':[]}
        self.assertEqual(self.call(1)['score'],35)
        remote.return_value={'results':[{'metadata':{'case_id':uid}},{'document_id':uid}]}
        self.assertEqual(len(self.call(1)['matches']),1)
        self.assertEqual(self.call(1)['score'],90)
        self.assertEqual(remote.call_args.args[0],'/recall')
    @patch.object(app,'LIVE',True)
    @patch.object(app,'remote',side_effect=TimeoutError)
    def test_failure(self,remote):
        with self.assertRaises(TimeoutError): self.call(0,'Fraud')
        self.assertFalse(app.handle({'action':'list'})['rows'])
    @patch.object(app,'LIVE',True)
    @patch.object(app,'remote')
    def test_recall_error(self,remote):
        for code in [401,403,404,429,502]:
            remote.side_effect=app.HTTPError('endpoint',code,'error',{},None)
            response=self.call(1)
            self.assertEqual(response['base'],35)
            self.assertIsNone(response['retrieved'])
            self.assertIn(str(code),response['warning'])
    @patch.object(app,'LIVE',True)
    @patch.object(app,'remote')
    def test_reference_provenance(self,remote):
        remote.return_value={'success':True}
        uid=self.call(0,'Fraud')['saved']
        for hit in [{'text':uid}, {'document_id':'unrelated','text':uid},
                    {'document_id':'unrelated','metadata':{'case_id':uid}},
                    {'document_id':uid,'metadata':{'case_id':'another'}}]:
            remote.return_value={'results':[hit]}
            r=self.call(1)
            self.assertEqual((r['score'],r['matches']),(35,[]))
        for hit in [{'metadata':{'case_id':uid}}, {'document_id':uid},
                    {'document_id':uid,'metadata':{'case_id':uid}}]:
            remote.return_value={'results':[hit]}
            r=self.call(1)
            self.assertEqual((r['score'],r['action']),(90,'Escalate'))

    def test_conflicting_instructions(self):
        self.call(0,'Fraud')
        self.call(1,'Genuine',amount=200)
        for fields,expected in [({},75),({'device':'other','new':False,'rush':False},0)]:
            r=self.call(1,**fields)
            self.assertTrue(r['conflict'])
            self.assertEqual(r['score'],expected)
            self.assertEqual(r['action'],'Manual review')
            self.assertIn('Resolve conflicting evidence',r['guidance'])
if __name__=='__main__': unittest.main()
