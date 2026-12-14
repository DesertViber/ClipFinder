import traceback
import os, sys, json, threading, queue, wave, time, webbrowser, subprocess, shutil, re
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from visual import theme, button as styled_button, stripe, logo, BG, HEADER, ACCENT, FIELD, FG
VERSION='1.3.2 Beta 3'
ROOT=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'ClipFinder'; ROOT.mkdir(parents=True,exist_ok=True)
LIB=ROOT/'Library'; LIB.mkdir(exist_ok=True)
SETTINGS=ROOT/'settings.json'
from discovery import FEEDS, news, search, live_search, date_fields
def page(fn):
 def wrapped(self,*args,**kwargs):
  if not self.restoring:
   self.history=self.history[:self.history_index+1]
   self.history.append((fn,args,kwargs,{}));self.history_index+=1
  self.page_state=self.history[self.history_index][3]
  self.nav_update()
  return fn(self,*args,**kwargs)
 return wrapped

class App:
 def __init__(self,r):
  self.r=r; r.title('Clip Finder '+VERSION); r.geometry('1080x760'); r.minsize(860,620)
  self.player=None
  self.history=[];self.history_index=-1;self.restoring=False;self.page_state={}
  self.events=queue.Queue(); self.busy=False; self.stop=threading.Event(); self.recording=False; self.source=''; self.path=None; self.results=[]; self.news=[]; self.recwin=None
  try: self.settings=json.loads(SETTINGS.read_text(encoding='utf-8'))
  except (OSError,ValueError): self.settings={}
  self.record_dir=Path(self.settings.get('record_dir',str(LIB))); self.export_dir=Path(self.settings.get('export_dir',str(self.record_dir))); self.ask_save=bool(self.settings.get('ask_save',False))
  self.record_format=self.settings.get('record_format','MP3'); self.record_format=self.record_format if self.record_format in ('MP3','WAV') else 'MP3'
  self.status=tk.StringVar(value='Ready'); self.url=tk.StringVar(); self.category=tk.StringVar(value='Top news')
  theme(r); self.brand=logo(r); self.nav_buttons={}
  top=ttk.Frame(r,padding=12,style='Header.TFrame'); top.pack(fill='x'); ttk.Label(top,image=self.brand,style='Header.TLabel').pack(side='left',padx=(0,8)) if self.brand else None; brand=ttk.Frame(top,style='Header.TFrame');brand.pack(side='left');ttk.Label(brand,text='CLIP FINDER',style='Brand.TLabel',font=('Segoe UI',18,'bold')).pack(anchor='w');ttk.Label(brand,text=VERSION+'  |  Find • Record • Edit',style='HeaderMuted.TLabel',font=('Segoe UI',9)).pack(anchor='w')
  for name,fn in [('Home',self.home),('My clips',self.library),('Record',self.recorder),('Save locations',self.locations)]: self.nav_buttons[name]=styled_button(top,text=name,command=fn);self.nav_buttons[name].pack(side='right',padx=3)
  nav=ttk.Frame(r);nav.pack(fill='x',padx=12);self.back_button=styled_button(nav,text='← Back',command=lambda:self.navigate(-1));self.back_button.pack(side='left');self.forward_button=styled_button(nav,text='Forward →',command=lambda:self.navigate(1));self.forward_button.pack(side='left',padx=5)
  self.init_ticker()
  self.body=ttk.Frame(r,padding=18); self.body.pack(fill='both',expand=True); ttk.Label(r,textvariable=self.status,padding=10,style='Status.TLabel').pack(fill='x'); self.home(); r.after(100,self.poll); r.protocol('WM_DELETE_WINDOW',self.close)
 def init_ticker(self):
  self.ticker_items=[];self.ticker_index=0;self.ticker_paused=False;self.ticker_x=0;self.ticker_loading=False
  try:self.ticker_speed=max(10,min(200,int(self.settings.get('ticker_speed',50))))
  except (ValueError,TypeError):self.ticker_speed=50
  self.ticker_save_job=None;self.ticker_pending=None
  bar=ttk.Frame(self.r);bar.pack(fill='x',padx=12,pady=4)
  ttk.Label(bar,text='TOP NEWS',style='Live.TLabel',font=('Segoe UI',10,'bold')).pack(side='left',padx=5)
  self.ticker=tk.Canvas(bar,height=32,bg=FIELD,highlightthickness=0);self.ticker.pack(side='left',fill='x',expand=True)
  self.ticker_text=self.ticker.create_text(8,16,anchor='w',fill=ACCENT,font=('Segoe UI',11,'underline'),text='Loading headlines…')
  self.ticker.tag_bind(self.ticker_text,'<Button-1>',lambda e:self.ticker_open());self.ticker.tag_bind(self.ticker_text,'<Enter>',lambda e:self.ticker.configure(cursor='hand2'));self.ticker.tag_bind(self.ticker_text,'<Leave>',lambda e:self.ticker.configure(cursor=''));self.ticker.bind('<Enter>',lambda e:setattr(self,'ticker_hover',True));self.ticker.bind('<Leave>',lambda e:setattr(self,'ticker_hover',False));self.ticker_hover=False
  self.ticker_button=styled_button(bar,text='Pause',command=self.ticker_toggle);self.ticker_button.pack(side='left')
  styled_button(bar,text='Find media',command=self.ticker_search).pack(side='left')
  controls=ttk.Frame(self.r);controls.pack(fill='x',padx=12)
  self.ticker_link=styled_button(controls,text='Open story ↗',command=self.ticker_open,state='disabled');self.ticker_link.pack(side='left')
  ttk.Label(controls,text='Scroll speed').pack(side='left',padx=(12,4))
  self.speed_label=tk.StringVar(value=f'{self.ticker_speed} px/s')
  ttk.Scale(controls,from_=10,to=200,value=self.ticker_speed,command=self.ticker_speed_changed,length=130).pack(side='left')
  ttk.Label(controls,textvariable=self.speed_label,width=10).pack(side='left',padx=4)
  feeds=ttk.Menubutton(controls,text='RSS feeds ↗');feeds.pack(side='left',padx=4);menu=tk.Menu(feeds,tearoff=False,background=FIELD,foreground=FG,activebackground='#2563b8',activeforeground='white')
  for name,url in FEEDS['Top news']:menu.add_command(label=name,command=lambda u=url:webbrowser.open(u))
  feeds.configure(menu=menu)
  self.ticker_status=tk.StringVar(value='Updating…');ttk.Label(self.r,textvariable=self.ticker_status,font=('Segoe UI',9)).pack(anchor='e',padx=15)
  self.ticker_refresh();self.r.after(40,self.ticker_tick)
 def ticker_speed_changed(self,value):
  self.ticker_speed=round(float(value));self.speed_label.set(f'{self.ticker_speed} px/s');self.settings['ticker_speed']=self.ticker_speed
  if self.ticker_save_job is not None:self.r.after_cancel(self.ticker_save_job)
  self.ticker_save_job=self.r.after(350,self.ticker_save_speed)
 def ticker_save_speed(self):
  self.ticker_save_job=None
  try:self.persist_settings()
  except OSError as e:self.status.set('Unable to save ticker speed: '+str(e))
 def ticker_toggle(self):
  self.ticker_paused=not self.ticker_paused;self.ticker_button.configure(text='Resume' if self.ticker_paused else 'Pause')
 def ticker_refresh(self):
  if not self.ticker_loading:
   self.ticker_loading=True
   def work():
    try:self.events.put(('ticker',news('Top news'),None))
    except Exception as e:self.events.put(('ticker',[],str(e)))
   threading.Thread(target=work,daemon=True).start()
  self.r.after(300000,self.ticker_refresh)
 def ticker_show(self):
  if not self.ticker_items:return
  t,u,d,src=self.ticker_items[self.ticker_index];date,clock=date_fields(d)
  self.ticker_link.configure(state='normal')
  self.ticker.itemconfigure(self.ticker_text,text=f'{src}  |  {t}  |  {date} {clock}');self.ticker_x=max(8,self.ticker.winfo_width());self.ticker.coords(self.ticker_text,self.ticker_x,16)
 def ticker_tick(self):
  if self.ticker_items and not self.ticker_paused and not self.ticker_hover:
   self.ticker_x-=self.ticker_speed*0.04;self.ticker.coords(self.ticker_text,self.ticker_x,16)
   bounds=self.ticker.bbox(self.ticker_text)
   if bounds and bounds[2]<0:
    if self.ticker_pending is not None:self.ticker_items=self.ticker_pending;self.ticker_pending=None;self.ticker_index=0
    else:self.ticker_index=(self.ticker_index+1)%len(self.ticker_items)
    self.ticker_show()
  self.r.after(40,self.ticker_tick)
 def ticker_open(self):
  if self.ticker_items:
   url=self.ticker_items[self.ticker_index][1]
   if url.startswith(('https://','http://')):webbrowser.open(url)
 def ticker_search(self):
  if self.ticker_items:self.search_page(self.ticker_items[self.ticker_index][0], 'All multimedia')
 def nav_update(self):
  self.back_button.configure(state='normal' if self.history_index>0 else 'disabled');self.forward_button.configure(state='normal' if self.history_index<len(self.history)-1 else 'disabled')
 def navigate(self,delta):
  index=self.history_index+delta
  if not 0<=index<len(self.history):return
  self.history_index=index;fn,args,kwargs,self.page_state=self.history[index];self.restoring=True
  try:fn(self,*args,**kwargs)
  finally:self.restoring=False;self.nav_update()
 def close(self):
  if self.recording or self.busy: messagebox.showinfo('Please wait','Stop recording and wait for processing before closing.'); return
  if self.ticker_save_job is not None:self.r.after_cancel(self.ticker_save_job);self.ticker_save_speed()
  if self.player:self.player.close()
  self.r.destroy()
 def clear(self,title):
  if self.player:self.player.close();self.player=None
  active={'What would you like to do?':'Home','My clips':'My clips','Where should audio be saved?':'Save locations'}.get(title)
  for name,b in self.nav_buttons.items():b.configure(style=('Active' if name==active else 'Record' if name=='Record' else 'Neutral')+'.TButton')
  for w in self.body.winfo_children(): w.destroy()
  ttk.Label(self.body,text=title,style='PageTitle.TLabel',font=('Segoe UI',22,'bold')).pack(anchor='w',pady=(0,15))
 def button(self,text,fn,parent=None): styled_button(parent or self.body,text=text,command=fn).pack(side='left' if parent else 'top',anchor='w',padx=4,pady=5)
 @page
 def home(self):
  self.clear('What would you like to do?'); self.button('1. Browse today’s news',self.news_page); self.button('2. Find a video or interview',self.search_page); self.button('3. Record computer audio',self.recorder); self.button('4. Open an audio or video file',self.import_file); self.button('5. My saved clips',self.library)
  ttk.Label(self.body,text='Already have a link?').pack(anchor='w',pady=(24,4)); row=ttk.Frame(self.body); row.pack(fill='x'); ttk.Entry(row,textvariable=self.url).pack(side='left',fill='x',expand=True); self.button('Open source',lambda:self.open_source(self.url.get()),row)
 def persist_settings(self):
  data=dict(self.settings,record_dir=str(self.record_dir),export_dir=str(self.export_dir),ask_save=self.ask_save,record_format=self.record_format)
  temp=SETTINGS.with_suffix('.tmp'); temp.write_text(json.dumps(data),encoding='utf-8'); temp.replace(SETTINGS)
 @page
 def locations(self):
  self.clear('Where should audio be saved?')
  for label,attr in [('Original recordings','record_dir'),('Finished clips','export_dir')]:
   ttk.Label(self.body,text=label,font=('Segoe UI',13,'bold')).pack(anchor='w',pady=(12,2))
   ttk.Label(self.body,text=str(getattr(self,attr)),wraplength=700).pack(anchor='w')
   self.button('Choose folder…',lambda a=attr:self.choose_folder(a))
  flag=tk.BooleanVar(value=self.ask_save)
  def toggle():
   self.ask_save=flag.get(); self.persist_settings()
  ttk.Checkbutton(self.body,text='Ask for a filename and folder before every recording',variable=flag,command=toggle).pack(anchor='w',pady=15)
  self.button('Open recordings folder',lambda:self.open_folder(self.record_dir))
  self.button('Open finished clips folder',lambda:self.open_folder(self.export_dir))
 def choose_folder(self,attr):
  path=filedialog.askdirectory(initialdir=str(getattr(self,attr)),mustexist=True)
  if path:
   try:
    setattr(self,attr,Path(path)); self.persist_settings(); self.locations()
   except OSError as e:messagebox.showerror('Unable to save settings',str(e))
 def open_folder(self,path):
  try:path.mkdir(parents=True,exist_ok=True); os.startfile(str(path))
  except OSError as e:messagebox.showerror('Unable to open folder',str(e))
 def open_source(self,url):
  if not url.startswith(('https://','http://')): messagebox.showerror('Link needed','Paste a complete web link starting with https://.'); return
  self.source=url; webbrowser.open(url); self.recorder()
 @page
 def search_page(self,initial='',initial_kind='All multimedia'):
  self.clear('Find a clip'); state=self.page_state; q=tk.StringVar(value=state.get('query',initial)); kind=tk.StringVar(value=state.get('kind',initial_kind)); row=ttk.Frame(self.body);row.pack(fill='x'); entry=ttk.Entry(row,textvariable=q);entry.pack(side='left',fill='x',expand=True);ttk.Combobox(row,textvariable=kind,values=['All multimedia','News & videos','News articles','News videos','Podcast episodes','Archive videos','Official sources'],state='readonly',width=18).pack(side='left')
  q.trace_add('write',lambda *_:state.update(query=q.get()));kind.trace_add('write',lambda *_:state.update(kind=kind.get()))
  progress=tk.StringVar();ttk.Label(self.body,textvariable=progress).pack(anchor='w')
  tree=ttk.Treeview(self.body,columns=('title','source','type','date','time'),show='headings');tree.pack(fill='both',expand=True)
  for k,w in [('title',340),('source',150),('type',140),('date',105),('time',95)]:tree.heading(k,text=k.title(),command=lambda c=k:sort_column(c));tree.column(k,width=w,minwidth=70)
  def sort_column(c,reverse=None):
   if reverse is None:reverse=not state.get('sort',('',True))[1] if state.get('sort',('',True))[0]==c else False
   ids=list(tree.get_children()); known=[i for i in ids if tree.set(i,c)!='Unknown']; unknown=[i for i in ids if i not in known]
   for pos,i in enumerate(sorted(known,key=lambda i:tree.set(i,c).casefold(),reverse=reverse)+unknown):tree.move(i,'',pos)
   state['sort']=(c,reverse)
  def display():
   if not tree.winfo_exists():return
   tree.delete(*tree.get_children())
   for i,(t,u,src,typ,date,clock) in enumerate(state.get('rows',[])):tree.insert('', 'end',iid=str(i),values=(t,src,typ,date,clock))
   stripe(tree)
   if state.get('sort'):sort_column(*state['sort'])
   sel=state.get('selected')
   if sel is not None and tree.exists(sel):tree.selection_set(sel);tree.see(sel)
   progress.set(f"{len(state.get('rows',[]))} results | {state.get('progress','Source dates/times (UTC)')}")
  state['display']=display
  def go():
   query=q.get().strip();mode=kind.get()
   if not query:return
   if state.get('cancel'):state['cancel'].set()
   cancel=threading.Event();state.update(cancel=cancel,rows=[],selected=None,progress='Searching…',errors=[],seen=set());display()
   def work():
    for provider,rows,error in live_search(query,mode):
     if cancel.is_set():return
     self.events.put(('live',state,cancel,provider,rows,error))
    self.events.put(('live_end',state,cancel))
   threading.Thread(target=work,daemon=True).start()
  def cancel_search():
   if state.get('cancel'):state['cancel'].set();state['progress']='Stopped';display()
  self.button('Stop search',cancel_search,row)
  self.button('Search',go,row);entry.bind('<Return>',lambda e:go())
  def open_selected():
   if tree.selection():self.open_source(state['rows'][int(tree.selection()[0])][1])
  tree.bind('<<TreeviewSelect>>',lambda e:state.update(selected=tree.selection()[0]) if tree.selection() else None)
  self.button('Open selected source and recorder',open_selected);tree.bind('<Double-1>',lambda e:open_selected())
  from urllib.parse import quote_plus
  self.button('More videos on YouTube (optional)',lambda:webbrowser.open('https://www.youtube.com/results?search_query='+quote_plus(q.get())))
  if 'rows' in state:display()
  elif initial and not self.restoring:go()
 def run(self,fn,done,error_event='error'):
  if self.busy: messagebox.showinfo('Busy','Please wait for the current task.'); return
  self.busy=True
  def work():
   try: self.events.put(('done',done,fn()))
   except Exception as e: self.log_error(); self.events.put((error_event,str(e)))
  threading.Thread(target=work,daemon=True).start()
 def log_error(self):
  with (ROOT/'errors.log').open('a',encoding='utf-8') as f:f.write(datetime.now().isoformat()+'\n'+traceback.format_exc()+'\n')
 def save_meta(self,meta):
  import hashlib
  key=hashlib.sha256(os.path.normcase(str(Path(meta['path']).resolve())).encode('utf-8')).hexdigest(); target=LIB/(key+'.json'); temp=target.with_suffix('.tmp'); temp.write_text(json.dumps(meta,ensure_ascii=False),encoding='utf-8'); temp.replace(target)
 def poll(self):
  try:
   while True:
    event=self.events.get_nowait()
    if event[0]=='done': self.busy=False; self.status.set('Ready'); event[1](event[2])
    elif event[0]=='error': self.busy=False; self.status.set('Ready'); messagebox.showerror('Something went wrong',event[1])
    elif event[0]=='ticker':
     self.ticker_loading=False
     if event[1]:
      if self.ticker_items:self.ticker_pending=event[1][:30]
      else:self.ticker_items=event[1][:30];self.ticker_index=0;self.ticker_show()
      self.ticker_status.set('Headlines updated '+datetime.now().strftime('%H:%M')+' local | refresh every 5 min')
     else:self.ticker_status.set('News refresh failed — showing cached headlines' if self.ticker_items else 'News unavailable — retry in 5 min')
    elif event[0] in ('live','live_end'):
     state,cancel=event[1:3]
     if cancel.is_set() or state.get('cancel') is not cancel:continue
     if event[0]=='live':
      provider,rows,error=event[3:];seen=state['seen']
      for item in rows:
       if item[1] and item[1] not in seen:state['rows'].append(item);seen.add(item[1])
      if error:state['errors'].append(provider)
      state['progress']=provider+(' unavailable' if error else ' completed')+' — searching…'
     else:state['progress']='Complete'+(' | unavailable: '+', '.join(state['errors']) if state['errors'] else '')
     if self.page_state is state:state['display']()
    elif event[0]=='status': self.status.set(event[1])
    elif event[0]=='recorded':
     self.recording=False; self.status.set('Recording saved'); self.library()
    elif event[0]=='recerror': self.recording=False; self.status.set('Ready'); messagebox.showerror('Recording failed',event[1])
  except queue.Empty: pass
  finally: self.r.after(100,self.poll)
 @page
 def news_page(self):
  self.clear('Today’s news'); row=ttk.Frame(self.body); row.pack(fill='x'); ttk.Combobox(row,textvariable=self.category,values=list(FEEDS),state='readonly').pack(side='left'); self.button('Refresh news',self.refresh,row)
  self.tree=ttk.Treeview(self.body,columns=('headline','date','source'),show='headings'); self.tree.heading('headline',text='Headline'); self.tree.heading('date',text='Published'); self.tree.heading('source',text='Source'); self.tree.column('source',width=100); self.tree.column('headline',width=550); self.tree.column('date',width=190); self.tree.pack(fill='both',expand=True,pady=10)
  row=ttk.Frame(self.body); row.pack(fill='x'); self.button('Open selected story',self.open_news,row); self.button('Find related media',self.find_news,row); state=self.page_state
  if 'news' in state:
   self.news=state['news'];self.category.set(state['category'])
   for i,(title,link,date,source) in enumerate(self.news):self.tree.insert('', 'end',iid=str(i),values=(title,date,source))
   stripe(self.tree)
  else:self.refresh()
 def refresh(self):
  if self.busy:return
  category=self.category.get(); tree=self.tree; state=self.page_state; self.status.set('Loading news…')
  def done(items):
   state.update(news=items,category=category)
   if not tree.winfo_exists():return
   self.news=items; tree.delete(*tree.get_children())
   for i,(title,link,date,source) in enumerate(items):tree.insert('', 'end',iid=str(i),values=(title,date,source))
   stripe(tree)
  self.run(lambda:news(category),done)
 def selected_news(self):
  sel=self.tree.selection(); return self.news[int(sel[0])] if sel else None
 def open_news(self):
  item=self.selected_news();
  if item:self.open_source(item[1])
 def find_news(self):
  from urllib.parse import quote_plus
  item=self.selected_news();
  if item:self.search_page(item[0])
 def recorder(self):
  if self.recwin and self.recwin.winfo_exists():self.recwin.lift();return
  w=tk.Toplevel(self.r); w.configure(bg=BG); self.recwin=w; w.title('Clip Finder Recorder'); w.attributes('-topmost',True); w.geometry('420x290'); ttk.Label(w,text='Record computer audio',font=('Segoe UI',15,'bold')).pack(pady=12); ttk.Label(w,text='Play the source, then press Record.').pack(); fmt=ttk.Frame(w); fmt.pack(pady=6); ttk.Label(fmt,text='Save recording as:').pack(side='left'); self.format_choice=ttk.Combobox(fmt,values=['MP3','WAV'],state='readonly',width=8); self.format_choice.set(self.record_format); self.format_choice.pack(side='left',padx=6); self.format_choice.bind('<<ComboboxSelected>>',lambda e:self.set_record_format(self.format_choice.get())); self.timer=ttk.Label(w,text='00:00'); self.timer.pack(pady=8); row=ttk.Frame(w); row.pack(); self.button('● Record',self.start_record,row); self.button('■ Stop',self.stop_record,row); w.protocol('WM_DELETE_WINDOW',lambda:self.stop_record() if self.recording else w.destroy())
 def set_record_format(self,value):
  self.record_format=value
  try:self.persist_settings()
  except OSError as e:self.status.set(str(e))
 def start_record(self):
  if self.recording or self.busy:return
  ext='.'+self.format_choice.get().lower()
  name=datetime.now().strftime('%Y%m%d_%H%M%S_%f')+ext
  try:self.record_dir.mkdir(parents=True,exist_ok=True)
  except OSError as e:messagebox.showerror('Cannot open recordings folder',str(e));return
  path=self.record_dir/name
  if self.ask_save:
   chosen=filedialog.asksaveasfilename(parent=self.recwin,initialdir=str(self.record_dir),initialfile=name,defaultextension=ext,filetypes=[('MP3 audio','*.mp3'),('WAV audio','*.wav')] if ext=='.mp3' else [('WAV audio','*.wav'),('MP3 audio','*.mp3')])
   if not chosen:return
   path=Path(chosen)
   if path.suffix.lower() not in ('.wav','.mp3'):messagebox.showerror('Choose audio format','Use .mp3 or .wav.');return
  if path.exists():messagebox.showerror('File already exists','Choose a new filename to protect the existing recording.');return
  capture=path if path.suffix.lower()=='.wav' else path.with_name(path.stem+'_capture_'+str(time.time_ns())+'.wav')
  self.stop.clear(); self.recording=True; self.started=time.monotonic(); self.tick(); source=self.source
  def work():
   try:
    import pyaudiowpatch as p
    with p.PyAudio() as audio:
     dev=audio.get_default_wasapi_loopback(); rate=int(dev['defaultSampleRate']); channels=int(dev['maxInputChannels']); stream=audio.open(format=p.paInt16,channels=channels,rate=rate,input=True,input_device_index=dev['index'],frames_per_buffer=1024)
     try:
      with capture.open('xb') as raw, wave.open(raw,'wb') as out:
       out.setnchannels(channels); out.setsampwidth(2); out.setframerate(rate)
       while not self.stop.is_set():out.writeframes(stream.read(1024,exception_on_overflow=False))
     finally:stream.stop_stream(); stream.close()
    with wave.open(str(capture),'rb') as check:
     if not check.getnframes():raise RuntimeError('No audio captured. Play audio and record for several seconds.')
    if capture!=path:
     from smart_audio import render
     if path.exists():raise FileExistsError(str(path))
     render(capture,path,0,None,[])
    self.save_meta(dict(path=str(path),source=source,created=datetime.now().isoformat()))
    if capture!=path:capture.unlink()
    self.events.put(('recorded',(path,source)))
   except Exception as e:
    self.log_error(); self.events.put(('recerror',str(e)+(f'\nCaptured WAV retained at: {capture}' if capture.exists() else '')))
  threading.Thread(target=work,daemon=True).start()
 def tick(self):
  if self.recording and self.recwin and self.recwin.winfo_exists():
   s=int(time.monotonic()-self.started); self.timer.config(text=f'{s//60:02}:{s%60:02}'); self.r.after(250,self.tick)
 def stop_record(self):
  if self.recording:self.stop.set(); self.status.set('Saving recording…'); self.recwin.destroy(); self.recwin=None
 def import_file(self):
  if self.busy or self.recording:return
  path=filedialog.askopenfilename(filetypes=[('Media','*.wav *.mp3 *.mp4 *.m4a *.mkv *.webm *.flac *.ogg'),('All files','*.*')]);
  if path:
   meta=dict(path=path,source='',created=datetime.now().isoformat())
   try:
    # Preserve existing source metadata and any legacy data.
    for side in LIB.glob('*.json'):
     try:
      old=json.loads(side.read_text(encoding='utf-8'))
      if Path(old['path']).resolve()==Path(path).resolve():meta=old;break
     except (OSError,ValueError,KeyError):continue
    self.save_meta(meta)
   except OSError as e:messagebox.showerror('Unable to register file',str(e));return
   self.editor(meta)
 def delete_audio(self,items):
  if self.busy or self.recording:
   messagebox.showinfo('Please wait','Finish recording or processing before deleting audio.');return
  if not items:return
  paths=list(dict.fromkeys(Path(m['path']).resolve() for m in items))
  names='\n'.join(str(p) for p in paths[:8])
  if len(paths)>8:names+=f'\n…and {len(paths)-8} more'
  if not messagebox.askyesno('Delete audio?',f'Move {len(paths)} selected audio file(s) to the Recycle Bin?\n\n{names}\n\nAssociated library metadata will also be removed. Imported files are deleted from their original location. Other exports and source recordings are not deleted.'):return
  from send2trash import send2trash
  errors=[]; count=0
  for path in paths:
   try:
    if path.exists():
     if not path.is_file():raise ValueError('Not a regular file')
     send2trash(str(path))
    count+=1
   except Exception as e:
    errors.append(f'{path.name}: {e}');continue
   for side in LIB.glob('*.json'):
    try:
     m=json.loads(side.read_text(encoding='utf-8'))
     if 'path' in m and Path(m['path']).resolve()==path:send2trash(str(side))
    except Exception as e:errors.append(f'{side.name}: {e}')
   side=Path(str(path)+'.json')
   if side.is_file():
    try:
     m=json.loads(side.read_text(encoding='utf-8'))
     if 'original' in m and 'source' in m:send2trash(str(side))
    except Exception as e:errors.append(f'{side.name}: {e}')
  self.library();self.status.set(f'{count} audio file(s) removed from library')
  if errors:messagebox.showwarning('Some items could not be removed','\n'.join(errors))
 @page
 def library(self):
  self.clear('My clips'); entries=[]; lb=tk.Listbox(self.body,font=('Segoe UI',11),selectmode='extended'); lb.pack(fill='both',expand=True)
  seen=set()
  for p in sorted(LIB.glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True):
   try:
    m=json.loads(p.read_text(encoding='utf-8')); key=str(Path(m['path']).resolve());
    if key in seen or not Path(key).is_file():continue
    seen.add(key); entries.append(m); lb.insert('end',Path(m['path']).name)
   except Exception:pass
  for folder in {LIB,self.record_dir,self.export_dir}:
   for p in sorted(folder.glob('*')):
    if not p.is_file() or p.suffix.lower() not in ('.wav','.mp3','.m4a','.flac','.ogg'):continue
    key=str(p.resolve())
    if key in seen:continue
    seen.add(key); entries.append(dict(path=str(p),source='')); lb.insert('end',p.name)
  def selected():return entries[lb.curselection()[0]] if len(lb.curselection())==1 else None
  def delete():self.delete_audio([entries[i] for i in lb.curselection()])
  ttk.Label(self.body,text='Select one file, or hold Ctrl / Shift to select several for deletion.').pack(anchor='w')
  row=ttk.Frame(self.body); row.pack(fill='x'); self.button('Edit selected audio',lambda:self.editor(selected()) if selected() else None,row); self.button('Play original recording',lambda:self.editor(selected(),autoplay=True) if selected() else None,row)
  row=ttk.Frame(self.body); row.pack(fill='x'); self.button('Save as MP3…',lambda:self.save_original(selected(),'.mp3') if selected() else None,row); self.button('Save as WAV…',lambda:self.save_original(selected(),'.wav') if selected() else None,row)
  row=ttk.Frame(self.body); row.pack(fill='x'); self.button('Delete selected audio…',delete,row); self.button('Open recordings folder',lambda:self.open_folder(self.record_dir),row); self.button('Open finished clips folder',lambda:self.open_folder(self.export_dir),row)
  lb.bind('<Delete>',lambda e:delete())
 @page
 def editor(self,meta,autoplay=False):
  from smart_audio import TOOLS, PRESET, render
  if self.busy or self.recording:return
  self.clear('Smart audio editor')
  from player import Player
  player=self.player=Player(self.body)
  ttk.Label(self.body,text=Path(meta['path']).name,wraplength=700).pack(anchor='w')
  ttk.Label(self.body,text='Your original audio stays unchanged. Preview before saving.').pack(anchor='w')
  row=ttk.Frame(self.body); row.pack(fill='x',pady=6)
  start=tk.StringVar(value='0'); end=tk.StringVar(value='')
  for label,var in [('Start (seconds)',start),('End (blank = full file)',end)]:
   ttk.Label(row,text=label).pack(side='left',padx=4); ttk.Entry(row,textvariable=var,width=12).pack(side='left')
  flags={k:tk.BooleanVar(value=False) for k in TOOLS}; fade=tk.BooleanVar(value=False)
  row=ttk.Frame(self.body); row.pack(fill='x')
  def preset():
   for k,v in flags.items():v.set(k in PRESET)
  self.button('Podcast Enhance',preset,row)
  self.button('Reset tools',lambda:[v.set(False) for v in list(flags.values())+[fade]],row)
  panel=ttk.Frame(self.body,style='Panel.TFrame',padding=8); panel.pack(fill='x',pady=5)
  for i,(k,v) in enumerate(flags.items()):ttk.Checkbutton(panel,style='Panel.TCheckbutton',text=k,variable=v).grid(row=i//2,column=i%2,sticky='w',padx=8,pady=5)
  ttk.Checkbutton(panel,style='Panel.TCheckbutton',text='Smooth fade in / out',variable=fade).grid(row=3,column=1,sticky='w',padx=8,pady=5)
  ttk.Label(self.body,text='Pause removal changes timing. Review the result before sharing.',wraplength=700).pack(anchor='w')
  def apply(mode,ext='.mp3'):
   if self.busy or self.recording:return
   try:a=float(start.get()); b=float(end.get()) if end.get().strip() else None
   except ValueError:messagebox.showerror('Check times','Enter times in seconds.');return
   if mode=='original':a,b=0,None
   enabled=[k for k,v in flags.items() if v.get()] if mode!='original' else []; f=fade.get() if mode!='original' else False
   if mode=='save':
    path=filedialog.asksaveasfilename(initialdir=str(self.export_dir),initialfile=Path(meta['path']).stem+'_edited'+ext,defaultextension=ext,filetypes=[('MP3 audio','*.mp3')] if ext=='.mp3' else [('WAV audio','*.wav')])
    if not path:return
    if Path(path).suffix.lower()!=ext:messagebox.showerror('Choose audio format','Use the '+ext+' extension.');return
   else:path=str(ROOT/('preview_'+str(time.time_ns())+'.wav'))
   self.status.set('Preparing audio…')
   def work():
    render(meta['path'],path,a,b,enabled,f)
    if mode!='save':
     import imageio_ffmpeg
     try:subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-v','error','-y','-i',path,'-c:a','libvorbis',str(Path(path).with_suffix('.ogg'))],check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
     except Exception:
      Path(path).unlink(missing_ok=True);Path(path).with_suffix('.ogg').unlink(missing_ok=True);raise
    if mode=='save':Path(path+'.json').write_text(json.dumps(dict(source=meta.get('source',''),original=meta['path'],start=a,end=b,tools=enabled,fade=f)),encoding='utf-8')
    return path
   def finished(p):
    if mode=='save':messagebox.showinfo('Saved','Edited audio saved to '+p)
    elif self.player is player:player.load(p,'Original audio' if mode=='original' else 'Edited preview')
    else:Path(p).unlink(missing_ok=True);Path(p).with_suffix('.ogg').unlink(missing_ok=True)
   if mode!='save':player.stop()
   self.run(work,finished)
  row=ttk.Frame(self.body); row.pack(fill='x',pady=5)
  self.button('Listen to original',lambda:apply('original'),row); self.button('Preview edited audio',lambda:apply('preview'),row); self.button('Save as MP3…',lambda:apply('save','.mp3'),row); self.button('Save as WAV…',lambda:apply('save','.wav'),row)
  if autoplay:apply('original')
 def save_original(self,meta,ext='.mp3'):
  from smart_audio import render
  if self.busy or self.recording:return
  src=Path(meta['path']); dest=filedialog.asksaveasfilename(initialdir=str(self.export_dir),initialfile=src.stem+ext,defaultextension=ext,filetypes=[('MP3 audio','*.mp3')] if ext=='.mp3' else [('WAV audio','*.wav')])
  if not dest:return
  if Path(dest).suffix.lower()!=ext:messagebox.showerror('Choose audio format','Use the '+ext+' extension.');return
  if src.resolve()==Path(dest).resolve():messagebox.showerror('Choose another filename','The original recording must not be overwritten.');return
  self.status.set('Saving audio…')
  def work():
   if src.suffix.lower()==ext:shutil.copy2(src,dest)
   else:render(src,dest,0,None,[])
   Path(dest+'.json').write_text(json.dumps(dict(source=meta.get('source',''),original=str(src)),ensure_ascii=False),encoding='utf-8')
   return dest
  self.run(work,lambda p:messagebox.showinfo('Saved','Audio saved to '+p))
if __name__=='__main__':
 r=tk.Tk()
 def report(exc,value,tb):
  with (ROOT/'errors.log').open('a',encoding='utf-8') as f:f.write(''.join(traceback.format_exception(exc,value,tb)))
  messagebox.showerror('Clip Finder error',str(value)+'\nDetails: '+str(ROOT/'errors.log'))
 r.report_callback_exception=report
 try:App(r); r.mainloop()
 except Exception as e:report(type(e),e,e.__traceback__)
