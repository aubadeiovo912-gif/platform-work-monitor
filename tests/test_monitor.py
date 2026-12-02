import unittest
from datetime import datetime,timezone
from monitor import identify,parse_rss,parse_atom,parse_feed,normalize_url,date_iso

class TestMonitor(unittest.TestCase):
 def test_relevant(self):
  topic,score=identify('Delivery riders push for labor insurance and higher wages','')
  self.assertTrue(topic)
  self.assertGreater(score,0)
 def test_irrelevant(self):
  self.assertEqual(identify('ASEAN leaders debate sea security and energy','')[0],None)
 def test_feed_parse(self):
  sample=b'<rss><channel><item><title>Delivery riders seek labor protection</title><link>https://example.org/a</link><pubDate>Mon, 16 Nov 2026 04:00:00 GMT</pubDate><description>Labour rights</description><source>Example News</source></item></channel></rss>'
  items=parse_rss(sample)
  self.assertEqual(len(items),1)
  self.assertEqual(items[0]['source']['title'],'Example News')
  self.assertEqual(date_iso(items[0]),'2026-11-16T04:00:00+00:00')
 def test_atom_parse(self):
  sample=b'''<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
  <entry><title>Platform workers social protection</title><link href="https://example.org/atom/1"/>
  <updated>2026-11-20T08:00:00Z</updated><summary>Labour and social security</summary>
  <author><name>ILO</name></author></entry></feed>'''
  items=parse_atom(sample)
  self.assertEqual(len(items),1)
  self.assertEqual(items[0]['link'],'https://example.org/atom/1')
  self.assertEqual(items[0]['source']['title'],'ILO')
  self.assertEqual(parse_feed(sample)[0]['title'],'Platform workers social protection')
 def test_tracking_params(self):
  self.assertEqual(normalize_url('https://EXAMPLE.com/news/?utm_source=foo&id=4'),'https://example.com/news?id=4')
if __name__=='__main__':unittest.main()
