import tkinter as tk
from tkinter import ttk
from pathlib import Path
BG='#17283b'; PANEL='#223b50'; FG='#eef6fc'; FIELD='#101e2d'; HEADER='#102031'; ACCENT='#78d9e9'; STRIPE='#1c3043'
PALETTE={'Search':'#2563b8','Record':'#c83242','Save':'#16835d','Edit':'#7954b3','Stop':'#ad691b','Neutral':'#475569','Delete':'#8e2935','Active':'#087c91'}
def role(text):
 t=text.lower()
 if 'delete' in t:return 'Delete'
 if 'stop' in t or 'pause' in t or 'cancel' in t:return 'Stop'
 if 'record' in t and not any(x in t for x in ('folder','play','save','original')):return 'Record'
 if 'save as' in t or 'save edited' in t or 'export' in t:return 'Save'
 if any(x in t for x in ('edit','enhance','preview')):return 'Edit'
 if any(x in t for x in ('search','find','news','open source','open story','refresh')):return 'Search'
 return 'Neutral'
def button(parent,**kw):
 kw.setdefault('style',role(kw.get('text',''))+'.TButton')
 return ttk.Button(parent,**kw)
def theme(root):
 s=ttk.Style(root);s.theme_use('clam');root.configure(bg=BG)
 root.option_add('*Toplevel.background',BG);root.option_add('*Listbox.background',FIELD);root.option_add('*Listbox.foreground',FG);root.option_add('*Listbox.selectBackground','#2563b8');root.option_add('*Listbox.selectForeground','white')
 s.configure('.',background=BG,foreground=FG,font=('Segoe UI',10))
 s.configure('TFrame',background=BG);s.configure('Header.TFrame',background=HEADER);s.configure('Header.TLabel',background=HEADER,foreground=FG);s.configure('Brand.TLabel',background=HEADER,foreground=ACCENT);s.configure('HeaderMuted.TLabel',background=HEADER,foreground='#b5c9da');s.configure('Panel.TFrame',background=PANEL);s.configure('Panel.TCheckbutton',background=PANEL,foreground=FG);s.map('Panel.TCheckbutton',background=[('active',STRIPE)]);s.configure('Status.TLabel',background=HEADER,foreground='#b5c9da');s.configure('PageTitle.TLabel',foreground=ACCENT);s.configure('TLabel',background=BG,foreground=FG,font=('Segoe UI',10));s.configure('TButton',padding=(10,7),font=('Segoe UI',10,'bold'),borderwidth=0)
 for name,color in PALETTE.items():
  hover='#'+''.join(f'{min(255,int(color[i:i+2],16)+24):02x}' for i in (1,3,5));key=name+'.TButton'
  s.configure(key,background=color,foreground='white',bordercolor=color,lightcolor=color,darkcolor=color,focuscolor='#c4eaff')
  s.map(key,background=[('disabled','#303b48'),('pressed',color),('active',hover)],foreground=[('disabled','#8997a7'),('!disabled','white')])
 for k in ('TEntry','TCombobox'):
  s.configure(k,fieldbackground=FIELD,foreground=FG,insertcolor=FG,selectbackground='#2563b8',selectforeground='white',padding=5)
  s.map(k,fieldbackground=[('readonly',FIELD)],foreground=[('readonly',FG)])
 root.option_add('*TCombobox*Listbox.background',FIELD);root.option_add('*TCombobox*Listbox.foreground',FG)
 s.configure('Treeview',background=FIELD,fieldbackground=FIELD,foreground=FG,rowheight=29,font=('Segoe UI',10));s.map('Treeview',background=[('selected','#2563b8')],foreground=[('selected','white')]);s.configure('Treeview.Heading',background=PANEL,foreground=FG,font=('Segoe UI',10,'bold'));s.map('Treeview.Heading',background=[('active','#36495c')])
 s.configure('Horizontal.TScale',background=BG,troughcolor=FIELD);s.configure('TScrollbar',background=PANEL,troughcolor=FIELD);s.configure('Live.TLabel',background='#a92332',foreground='white',padding=(9,7));s.configure('Muted.TLabel',foreground='#a9b9ca')
 s.map('TCheckbutton',background=[('active',PANEL)]);s.configure('TMenubutton',background=PANEL,foreground=FG,padding=6)
 return s
def stripe(tree):
 tree.tag_configure('even',background=FIELD);tree.tag_configure('odd',background=STRIPE)
 for i,item in enumerate(tree.get_children()):tree.item(item,tags=('odd' if i%2 else 'even',))
def logo(root):
 try:
  image=tk.PhotoImage(file=str(Path(__file__).with_name('assets')/'logo.png'));root.iconphoto(True,image);root._brand_icon=image
  return image.subsample(4,4)
 except (OSError,tk.TclError):return None
