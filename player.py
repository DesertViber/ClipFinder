"""Embedded transport using Windows-compatible SDL audio via pygame."""
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
import wave
from visual import button

class Player:
 def __init__(self,parent):
  self.frame=ttk.Frame(parent); self.frame.pack(fill='x',pady=4)
  self.path=None; self.duration=0; self.offset=0; self.state='stopped'; self.mixer=None; self.job=None; self.drag=False
  self.label=tk.StringVar(value='No preview loaded'); self.position=tk.DoubleVar(value=0); self.volume=tk.DoubleVar(value=80); self.clock=tk.StringVar(value='00:00 / 00:00')
  ttk.Label(self.frame,textvariable=self.label).pack(anchor='w')
  row=ttk.Frame(self.frame); row.pack(fill='x')
  for text,fn in [('Play / Resume',self.play),('Pause',self.pause),('Stop',self.stop)]:button(row,text=text,command=fn).pack(side='left',padx=3)
  ttk.Label(row,text='Volume').pack(side='left',padx=(12,3)); ttk.Scale(row,from_=0,to=100,variable=self.volume,command=self.set_volume,length=100).pack(side='left')
  ttk.Label(row,textvariable=self.clock).pack(side='right')
  self.scale=ttk.Scale(self.frame,from_=0,to=1,variable=self.position); self.scale.pack(fill='x',pady=3)
  self.scale.bind('<ButtonPress-1>',lambda e:setattr(self,'drag',True)); self.scale.bind('<ButtonRelease-1>',self.seek_release)
  self.scale.bind('<KeyRelease>',self.seek_release)
  self.tick()
 def load(self,path,label):
  self.release(); self.path=Path(path)
  try:
   with wave.open(str(path),'rb') as w:self.duration=w.getnframes()/w.getframerate()
   ogg=self.path.with_suffix(".ogg")

   import pygame
   self.mixer=pygame.mixer
   if not self.mixer.get_init():self.mixer.init(frequency=48000,size=-16,channels=2)
   self.mixer.music.load(str(ogg)); self.set_volume(self.volume.get()); self.scale.configure(to=max(.001,self.duration)); self.label.set(label); self.play()
  except Exception as e:self.release();messagebox.showerror('Playback failed',str(e))
 def set_volume(self,value):
  if self.mixer and self.mixer.get_init():self.mixer.music.set_volume(float(value)/100)
 def play(self):
  if not self.path or not self.mixer:return
  try:
   if self.state=='paused':self.mixer.music.unpause()
   elif self.state!='playing':
    if self.offset>=self.duration:self.offset=0
    self.mixer.music.play(start=self.offset)
   self.state='playing'
  except Exception as e:messagebox.showerror('Playback failed',str(e))
 def pause(self):
  if self.state=='playing':self.mixer.music.pause();self.state='paused'
 def stop(self):
  if self.mixer and self.mixer.get_init():self.mixer.music.stop()
  self.state='stopped';self.offset=0;self.position.set(0)
 def seek_release(self,event=None):
  self.drag=False
  if not self.path:return
  target=min(float(self.position.get()),max(0,self.duration-.01)); old=self.state
  self.stop();self.offset=target;self.position.set(target)
  if old in ('playing','paused'):
   self.play()
   if old=='paused':self.pause()
 def tick(self):
  if self.state=='playing':
   if not self.mixer.music.get_busy():self.state='stopped';self.offset=0;self.position.set(0)
   elif not self.drag:self.position.set(min(self.duration,self.offset+max(0,self.mixer.music.get_pos())/1000))
  def fmt(t):return f'{int(t)//60:02d}:{int(t)%60:02d}'
  self.clock.set(fmt(self.position.get())+' / '+fmt(self.duration));self.job=self.frame.after(100,self.tick)
 def release(self):
  self.stop()
  if self.mixer and self.mixer.get_init():self.mixer.music.unload()
  if self.path:
   try:self.path.unlink(missing_ok=True);self.path.with_suffix(".ogg").unlink(missing_ok=True)
   except OSError:pass
  self.path=None;self.duration=0
 def close(self):
  if self.job is not None:self.frame.after_cancel(self.job);self.job=None
  self.release()
