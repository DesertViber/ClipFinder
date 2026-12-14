import requests, feedparser, re, html
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse, quote_plus
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
FEEDS={'Top news':[('BBC','https://feeds.bbci.co.uk/news/rss.xml'),('NPR','https://feeds.npr.org/1001/rss.xml'),('Guardian','https://www.theguardian.com/world/rss'),('PBS','https://www.pbs.org/newshour/feeds/rss/headlines')], 'World':[('BBC','https://feeds.bbci.co.uk/news/world/rss.xml'),('Guardian','https://www.theguardian.com/world/rss')], 'US':[('NPR','https://feeds.npr.org/1003/rss.xml'),('BBC','https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml')], 'Technology':[('BBC','https://feeds.bbci.co.uk/news/technology/rss.xml'),('Guardian','https://www.theguardian.com/technology/rss')], 'Entertainment':[('BBC','https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml'),('NPR','https://feeds.npr.org/1008/rss.xml')]}
def getfeed(url):
 r=requests.get(url,timeout=15,headers={'User-Agent':'ClipFinder/1.1 RSS reader'});r.raise_for_status();return feedparser.parse(r.content).entries

def news(category):
 def fetch(pair):
  name,url=pair
  try:return [(e.get('title',''),e.get('link',''),e.get('published',''),name,e.get('published_parsed') or (0,)*9) for e in getfeed(url)]
  except Exception:return []
 with ThreadPoolExecutor(max_workers=5) as ex: rows=sum(ex.map(fetch,FEEDS[category]),[])
 if not rows:raise RuntimeError('No news feeds responded. Try again later.')
 seen=set(); out=[]
 for t,u,d,s,_ in sorted(rows,key=lambda x:x[4],reverse=True):
  k=re.sub(r'\W+','',t.lower())
  if k and k not in seen and u:out.append((t,u,d,s));seen.add(k)
 return out[:100]
def date_fields(raw):
 if not raw:return ('Unknown','Unknown')
 raw=str(raw).strip()
 if re.fullmatch(r'\d{4}-\d{2}-\d{2}',raw):return (raw,'Unknown')
 try:
  try:dt=datetime.fromisoformat(raw.replace('Z','+00:00'))
  except ValueError:dt=parsedate_to_datetime(raw)
  if dt.tzinfo is None:return (dt.date().isoformat(),'Unknown')
  dt=dt.astimezone(timezone.utc);return (dt.date().isoformat(),dt.strftime('%H:%M UTC'))
 except (ValueError,TypeError,OverflowError):return ('Unknown','Unknown')

def article_search(q):
 # Google News RSS returns individual story links, not a search page.
 def google():
  entries=getfeed('https://news.google.com/rss/search?q='+quote_plus(q)+'&hl=en-US&gl=US&ceid=US:en')
  return [(e.get('title',''),e.get('link',''),e.get('source',{}).get('title','Google News'),'Article',*date_fields(e.get('published'))) for e in entries]
 def gdelt():
  r=requests.get('https://api.gdeltproject.org/api/v2/doc/doc',params={'query':q,'mode':'artlist','format':'json','maxrecords':50,'sort':'datedesc'},timeout=15);r.raise_for_status()
  data=r.json();return [(a.get('title',''),a.get('url',''),a.get('domain',''),'Article (date unavailable)','Unknown','Unknown') for a in data.get('articles',[])]
 def local():
  terms=set(re.findall(r'\w+',q.lower()))-{'the','a','of','and','in'}
  return [(t,u,src,'Article',*date_fields(d)) for t,u,d,src in news('Top news') if terms and terms <= set(re.findall(r'\w+',t.lower()))]
 def safe(fn):
  try:return fn(),None
  except Exception as e:return [],f'{fn.__name__}: {e}'
 with ThreadPoolExecutor(max_workers=3) as ex: responses=list(ex.map(safe,[google,gdelt,local]))
 rows=[];seen=set()
 for items,_ in responses:
  for row in items:
   key=re.sub(r'\W+','',row[0].lower())
   if key and row[1] and key not in seen:rows.append(row);seen.add(key)
 if not rows and all(err for _,err in responses):raise RuntimeError('News providers unavailable. '+ '; '.join(err for _,err in responses))
 return sorted(rows,key=lambda x:(x[4]!='Unknown',x[4],x[5] if x[5]!='Unknown' else ''),reverse=True)[:100]

def news_video_search(q):
 # YouTube public search metadata via yt-dlp, plus archived news footage.
 def youtube():
  from yt_dlp import YoutubeDL
  with YoutubeDL({'quiet':True,'no_warnings':True,'extract_flat':True,'skip_download':True,'socket_timeout':12,'retries':0}) as ydl:
   data=ydl.extract_info('ytsearch25:'+q+' news',download=False)
  rows=[]
  for e in data.get('entries') or []:
   if not e or not e.get('id'):continue
   raw=e.get('upload_date') or ''
   if re.fullmatch(r'\d{8}',raw):raw=raw[:4]+'-'+raw[4:6]+'-'+raw[6:]
   if e.get('timestamp') is not None:raw=datetime.fromtimestamp(e['timestamp'],timezone.utc).isoformat()
   rows.append((e.get('title') or e['id'],'https://www.youtube.com/watch?v='+e['id'],e.get('channel') or e.get('uploader') or 'YouTube','Video',*date_fields(raw)))
  return rows
 def archive():
  return search(q+' news','Archive videos')
 return combine_sources([youtube,archive])

def combine_sources(providers):
 def safe(fn):
  try:return fn(),None
  except Exception as e:return [],str(e)
 with ThreadPoolExecutor(max_workers=len(providers)) as ex:responses=list(ex.map(safe,providers))
 if all(err for _,err in responses):raise RuntimeError('Search providers unavailable: '+'; '.join(err for _,err in responses))
 rows=[];seen=set()
 for items,_ in responses:
  for row in items:
   if row[1] not in seen:rows.append(row);seen.add(row[1])
 return rows

def multimedia_news(q):
 rows=combine_sources([lambda:article_search(q),lambda:news_video_search(q)])
 return sorted(rows,key=lambda x:(x[4]!='Unknown',x[4],x[5] if x[5]!='Unknown' else ''),reverse=True)

def search(q,kind):
 if kind=='News articles':return article_search(q)
 if kind=='News & videos':return multimedia_news(q)
 if kind=='News videos':return news_video_search(q)
 if kind=='Podcast episodes':
  r=requests.get('https://itunes.apple.com/search',params={'term':q,'media':'podcast','entity':'podcast','limit':15},timeout=20);r.raise_for_status(); shows=r.json().get('results',[])
  terms=set(re.findall(r'\w+',q.lower()))-{'the','a','of','and','in'}
  def episodes(s):
   try:
    out=[]
    for e in getfeed(s['feedUrl'])[:40]:
     title=e.get('title',''); summary=re.sub('<[^>]+>',' ',e.get('summary','')); score=len(terms & set(re.findall(r'\w+', (title+' '+summary).lower())))
     audio=next((x.get('href') for x in e.get('enclosures',[]) if x.get('type','').startswith('audio/') or x.get('href','').split('?')[0].endswith('.mp3')),None)
     if score and (audio or e.get('link')):out.append((score,title,audio or e['link'],s.get('collectionName','Podcast'),'Episode audio' if audio else 'Episode page',*date_fields(e.get('published'))))
    return out
   except Exception:return []
  with ThreadPoolExecutor(max_workers=5) as ex: rows=sum(ex.map(episodes,shows),[])
  return [x[1:] for x in sorted(rows,reverse=True)[:60]]
 r=requests.get('https://archive.org/advancedsearch.php',params={'q':q+' AND mediatype:movies','fl[]':['identifier','title','date','publicdate'],'rows':40,'output':'json'},timeout=25);r.raise_for_status();return [(x.get('title',x['identifier']),'https://archive.org/details/'+x['identifier'],'Internet Archive','Video page',*date_fields(x.get('date'))) for x in r.json()['response']['docs']]

def live_search(q,kind):
 """Yield each independent provider as it completes, including failures."""
 from concurrent.futures import as_completed
 providers={'News articles':article_search,'News videos':news_video_search,'Podcast episodes':lambda q:search(q,'Podcast episodes'),'Archive videos':lambda q:search(q,'Archive videos'),'Official sources':lambda q: official_search(q)}
 names=list(providers) if kind=='All multimedia' else ['News articles','News videos'] if kind=='News & videos' else [kind]
 with ThreadPoolExecutor(max_workers=len(names)) as pool:
  futures={pool.submit(providers[n],q):n for n in names}
  for f in as_completed(futures):
   try: rows=f.result()
   except Exception as e: yield futures[f],[],str(e)
   else: yield futures[f],rows,None

def official_search(q):
 entries=getfeed('https://news.google.com/rss/search?q='+quote_plus(q+' (site:gov OR site:mil)')+'&hl=en-US&gl=US&ceid=US:en')
 return [(e.get('title',''),e.get('link',''),e.get('source',{}).get('title','Google News'),'Official search',*date_fields(e.get('published'))) for e in entries if e.get('link')]
