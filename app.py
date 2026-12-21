from pipeline import *
import os,sys,queue,threading,traceback,time
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from tkinter.scrolledtext import ScrolledText
home=HOME
if sys.stderr is None:sys.stderr=open(home/'diagnostics.log','a',encoding='utf8')
if sys.stdout is None:sys.stdout=sys.stderr
p=sys.modules[__name__]
root=tk.Tk()
root.title('LyricBatch 3.1.2   /   Synced lyrics')
root.geometry('980x740')
root.minsize(800,580)
root.configure(bg='#10273a')
style=ttk.Style()
style.theme_use('clam')
style.configure('TButton',padding=(11,7),font=('Segoe UI',10),background='#e8eff4',borderwidth=0)
style.configure('Go.TButton',background='#56dab9',foreground='#092d34',font=('Segoe UI',11,'bold'))
style.configure('TProgressbar',background='#129e89')
box=ttk.Frame(root,padding=16)
box.pack(fill='both',expand=True,padx=7,pady=7)
def row():
    r=ttk.Frame(box)
    r.pack(fill='x',pady=4)
    return r
events=queue.Queue()
stop=threading.Event()
songs={}
controls=[]
busy=False
stage_start=0
mode=tk.StringVar(value=p.MODES[0])
review=tk.BooleanVar()
counts=tk.StringVar()
status=tk.StringVar(value='Ready')
def button(panel,title,action,go=False):
    w=ttk.Button(panel,text=title,command=action,style='Go.TButton' if go else 'TButton')
    w.pack(side='left',padx=3)
    controls.append(w)
    return w
def add(items):
    for path in items:
        a=Path(path)
        if a.suffix.lower()=='.mp3' and a not in songs and a.is_file():
            songs[a]=None

    refresh()
def count(*args):
    counts.set(f'{len(songs):,} tracks   /   {len(listing.curselection())} selected')
def refresh():
    chosen=set(listing.curselection())
    top=listing.yview()[0]
    listing.delete(0,'end')
    for i,path in enumerate(songs):
        tag='LRC' if path.with_suffix('.lrc').is_file() else 'Missing'
        listing.insert('end',f'{tag:8}   {path.name}     |     {path.parent}')
        if i in chosen:listing.selection_set(i)
    listing.yview_moveto(top)
    count()
def preview(event):
    i=listing.nearest(event.y)
    if i<0 or not songs:return
    path=list(songs)[i].with_suffix('.lrc')
    if not path.is_file():return
    win=tk.Toplevel(root)
    win.title(path.name)
    view=ScrolledText(win,width=72,height=28,font=('Segoe UI',11))
    view.pack(fill='both',expand=True)
    view.insert('end',path.read_text('utf-8-sig',errors='replace'))
    view.configure(state='disabled')
def folder():
    path=filedialog.askdirectory(title='Choose music folder including subfolders')
    if path:add(Path(path).rglob('*.[mM][pP]3'))
def clear():
    songs.clear()
    listing.delete(0,'end')
    add([])
def remove():
    paths=list(songs)
    for i in reversed(listing.curselection()):
        songs.pop(paths[i],None)
        listing.delete(i)
    add([])
def launch():
    if not songs:return messagebox.showinfo('LyricBatch','Choose MP3s or a music folder first.')

    try:jobs=plan(list(songs),mode.get(),set(listing.curselection()))
    except Exception as ex:return messagebox.showerror('Scan failed',str(ex))
    if review.get():jobs=[j for j in jobs if not j[0].with_suffix('.review.lrc').exists()]
    if not jobs:return messagebox.showinfo('No matching songs','Check the mode and selection. Replacement requires existing LRCs. Existing review files are skipped.')
    if mode.get()!=MODES[0] and not review.get():
        names='\n'.join(str(j[0].with_suffix('.lrc')) for j in jobs[:5])
        if len(jobs)>5:names+=f'\n… and {len(jobs)-5} more'
        if not messagebox.askyesno(mode.get(),f'Replace {len(jobs)} existing lyric files?\n\n{names}\n\nOriginals will be saved under LyricBatch Backups beside each song.',default='no'):return
    settings=(jobs,review.get())
    stop.clear()
    progress['value']=0
    lock(True)
    def work():
        try:
            p.run_batch(*settings,events.put,stop,lambda i,n:events.put((i,n)))
        except Exception:events.put(traceback.format_exc())
        finally:events.put(None)
    threading.Thread(target=work).start()
def lock(value):
    global busy
    busy=value
    for c in controls:c.configure(state='disabled' if value else 'normal')
    combo.configure(state='disabled' if value else 'readonly')
    cancel.configure(state='normal' if value else 'disabled')
    status.set('Running' if value else 'Idle')
def halt():
    stop.set()
    status.set('Stopping after active stage')
def reports():
    d=home/'Reports'
    d.mkdir(exist_ok=True)
    os.startfile(str(d))
def poll():
    global stage_start
    while not events.empty():
        msg=events.get()
        if msg is None:lock(False);refresh();mode.set(MODES[0])
        elif isinstance(msg,tuple):
            progress['value']=100*msg[0]/msg[1]
            if not stop.is_set():status.set(f'{msg[0]} / {msg[1]} processed')
        else:
            stage_start=time.monotonic()
            line=time.strftime('%H:%M:%S  ')+msg+'\n'
            log.configure(state='normal')
            log.insert('end',line)
            log.see('end')
            log.configure(state='disabled')
            with (home/'run.log').open('a',encoding='utf8') as f:f.write(line)
    if busy and stage_start and not stop.is_set():
        elapsed=int(time.monotonic()-stage_start)
        if elapsed>=5:status.set(f'Working • {elapsed//60}:{elapsed%60:02} since last update')
    root.after(150,poll)
r=row()
ttk.Label(r,text='LyricBatch  3.1.2',font=('Segoe UI',21,'bold'),foreground='#133247').pack(side='left')
ttk.Label(r,textvariable=counts,font=('Segoe UI',11)).pack(side='right')
r=row()
button(r,'Add MP3s',lambda:add(filedialog.askopenfilenames(filetypes=[('MP3 files','*.mp3')])))
button(r,'Add folder + subfolders',folder)
button(r,'Remove selected',remove)
button(r,'Clear',clear)
ttk.Button(r,text='Reports',command=reports).pack(side='right')
r=row()
ttk.Label(r,text='Ctrl-click to toggle songs    /    Shift-click for a range    /    Right-click to preview lyrics').pack(anchor='w')
listing=tk.Listbox(r,height=11,exportselection=False,selectmode='extended',font=('Segoe UI',10),borderwidth=0,selectbackground='#167e79')
listing.bind('<<ListboxSelect>>',count)
listing.bind('<Button-3>',preview)
scroll=ttk.Scrollbar(r,command=listing.yview)
listing.configure(yscrollcommand=scroll.set)
scroll.pack(side='right',fill='y')
listing.pack(fill='both',expand=True)
r=row()
ttk.Label(r,text='Process     ').pack(side='left')
combo=ttk.Combobox(r,textvariable=mode,values=p.MODES,state='readonly',width=24)
combo.pack(side='left')
ttk.Label(r,text='CPU Demucs   •   Vulkan Whisper   •   English').pack(side='right')
r=row()
check=ttk.Checkbutton(r,variable=review,text='Review mode  •  write .review.lrc even when .lrc exists')
check.pack(side='left')
controls.append(check)
ttk.Label(r,text='Review files never overwrite originals').pack(side='right')
r=row()
button(r,'Generate lyrics',launch,True)
cancel=ttk.Button(r,text='Stop after stage',command=halt,state='disabled')
cancel.pack(side='left',padx=8)
ttk.Label(r,textvariable=status).pack(side='right')
progress=ttk.Progressbar(box,maximum=100)
progress.pack(fill='x',pady=7)
log=ScrolledText(box,height=6,bg='#10273a',fg='#acf3de',font=('Consolas',10),wrap='word',state='disabled')
log.pack(fill='both',expand=True)
events.put('Replace all covers existing LRCs in the loaded list only. Missing only is the default.')
def close():
    if busy:halt()
    else:root.destroy()
root.protocol('WM_DELETE_WINDOW',close)
add([])
poll()
if '--smoke' in sys.argv:
    root.update()
    root.destroy()
else:root.mainloop()
