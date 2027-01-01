"""Independent, offline desktop development prototype. Point estimates, not reserves."""
import argparse
import csv
import io
import json
import math
import os
import tempfile
from pathlib import Path
from gb_data_fusion import FusionProject, read_text, save_fusion, load_fusion
from gb_drill import DrillBundle, save_drill, load_drill, project_schema
from gb_obj import read_obj, write_obj
from gb_mesh_view import mesh_edges
from gb_scene import drill_segments, clip_segment, inside, blend, layer_color

MAX_POINTS = 20000
MAX_WORK = 2000000


def validate(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_POINTS:
        raise ValueError('Expected 1..20000 sample rows')
    out = []
    for row in rows:
        if not isinstance(row, (tuple, list)) or len(row) != 4:
            raise ValueError('Expected X,Y,Z,Au')
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in row):
            raise ValueError('Expected numeric values')
        if not all(math.isfinite(v) and abs(v) <= 1e9 for v in row) or row[3] < 0:
            raise ValueError('Invalid coordinate or Au grade')
        out.append(tuple(map(float, row)))
    return out


def read_csv(text):
    reader = csv.reader(io.StringIO(text.lstrip('\ufeff')))
    if [v.strip().lower() for v in next(reader, [])] != ['x','y','z','au']:
        raise ValueError('Expected x,y,z,au CSV; do not mix sample supports')
    rows = []
    for r in reader:
        if not r: continue
        if len(r) != 4 or len(rows) >= MAX_POINTS:
            raise ValueError('Invalid CSV row or sample limit exceeded')
        rows.append(tuple(float(v) for v in r))
    return validate(rows)


def demo():
    return validate([[x,y,z,0.12+4*math.exp(-((x-0.45*z-12*math.sin(y/25))/10)**2)]
                     for x in range(-60,61,20) for y in range(-40,41,20)
                     for z in range(-80,1,10)])


def idw(rows, target, power=2, neighbors=12):
    near = sorted((math.dist(r[:3],target),r[3]) for r in rows)
    exact = [v for d,v in near if d == 0]
    if exact: return sum(exact)/len(exact)
    near = near[:neighbors]
    scale = near[0][0]
    weights = [(scale/d)**power for d,_ in near]
    return sum(w*v for w,(_,v) in zip(weights,near))/sum(weights)


def estimates(rows, size=20, power=2, neighbors=12):
    rows = validate(rows)
    if not math.isfinite(size) or not 1<=size<=100 or not 1<=power<=4 or not isinstance(neighbors,int) or not 1<=neighbors<=32:
        raise ValueError('Invalid grid or IDW settings')
    bounds = [(min(r[i] for r in rows),max(r[i] for r in rows)) for i in range(3)]
    counts = [max(1,math.ceil((hi-lo)/size)) for lo,hi in bounds]
    n = math.prod(counts)
    if n > 10000 or n*len(rows)>MAX_WORK:
        raise ValueError('Grid work limit: increase block size')
    axes = [[lo+i*size+min(size,hi-lo-i*size)/2 for i in range(count)]
            for (lo,hi),count in zip(bounds,counts)]
    return [(x,y,z,idw(rows,(x,y,z),power,neighbors)) for x in axes[0] for y in axes[1] for z in axes[2]]


def save_project(path, rows):
    """New point-preview schema only; never overwrite an existing project."""
    rows = validate(rows)
    data = json.dumps({'schema':'gb-point-preview-1','samples':rows},allow_nan=False)
    path=Path(path)
    with path.open('x',encoding='utf-8') as f:
        f.write(data)


def load_project(path):
    path=Path(path)
    if path.stat().st_size>8*1024*1024: raise ValueError('Project too large')
    data=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data,dict) or data.get('schema')!='gb-point-preview-1' or set(data)!={'schema','samples'}:
        raise ValueError('Unsupported point-preview schema; original project unchanged')
    return validate(data['samples'])


def self_test():
    rows=read_csv('x,y,z,au\n0,0,0,0\n10,0,0,2\n')
    assert abs(idw(rows,(5,0,0))-1)<1e-12
    assert len(estimates(rows))==1
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'synthetic.json'
        save_project(path,rows)
        assert load_project(path)==rows
    print('GeoBrainApp self-test OK')


def desktop(gui_smoke=False):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    root=tk.Tk()
    root.title('GEO BRAIN Open | development preview')
    root.geometry('1050x700')
    root.configure(bg='#17212b')
    rows=demo(); blocks=[]; a=.65; b=.4; zoom=1.; drag=None
    exit_code=0
    fusion=None; drill_bundle=None
    scene_owner=None; scene=(); mesh=None; edges=()
    mesh_opacity=tk.DoubleVar(value=.8)
    layers={name:tk.BooleanVar(value=True) for name in ('samples','blocks','trajectory','lithology','fault','mesh')}
    section_axis=tk.StringVar(value='All'); section_center=tk.StringVar(value='0'); section_width=tk.StringVar(value='20')
    section=None; opacity=tk.DoubleVar(value=1.0)
    sample_kind=tk.StringVar(value='core')
    element=tk.StringVar(value='Au')
    fusion_status=tk.StringVar(value='')
    sidebar=tk.Frame(root,bg='#24313e',padx=12,pady=12); sidebar.pack(side='left',fill='y')
    canvas=tk.Canvas(root,bg='#101820',highlightthickness=0); canvas.pack(side='right',fill='both',expand=True)
    lang=tk.StringVar(value='RU')
    status=tk.StringVar()
    size=tk.StringVar(value='20')
    labels={}
    translations={
        'demo':('Синтетика','Synthetic demo'), 'csv':('Импорт CSV','Import CSV'),
        'open':('Открыть проект','Open project'), 'save':('Сохранить копию','Save copy'),
        'estimate':('Рассчитать IDW','Compute IDW'), 'reset':('Сброс вида','Reset view'),
        'size':('Размер сетки, м','Grid size, m'),
        'updates':('Проверить обновления','Check for updates'),
        'fusion':('Объединить базы CSV','Join assay + spatial CSV'),
        'drill':('Импорт скважин','Import drillholes'),
        'layers':('Слои и разрезы','Layers and sections'),
        'mesh':('Каркас OBJ','OBJ mesh')}
    def msg(ru,en): return ru if lang.get()=='RU' else en
    def draw(_=None):
        nonlocal scene_owner,scene
        canvas.delete('all')
        w,h=max(canvas.winfo_width(),1),max(canvas.winfo_height(),1)
        if scene_owner is not drill_bundle:
            scene=drill_segments(drill_bundle.drill) if drill_bundle is not None else ()
            scene_owner=drill_bundle
        extent=[r[:3] for r in rows]+[r[:3] for r in blocks]
        extent.extend(p for s in scene for p in (s.a,s.b))
        if mesh is not None:extent.extend(mesh[0])
        if not extent:
            canvas.create_text(w/2,h/2,fill='#e4edf5',text=msg('Нет измеренных привязанных проб','No linked measured samples'))
            status.set('0');return
        bounds=[(min(r[i] for r in extent),max(r[i] for r in extent)) for i in range(3)]
        center=[(lo+hi)/2 for lo,hi in bounds]
        scale=min(w,h)/max(10,*[(hi-lo)*1.6 for lo,hi in bounds])*zoom
        def project(r):
            x,y,z=[r[i]-center[i] for i in range(3)]
            u=x*math.cos(a)-y*math.sin(a); v=x*math.sin(a)+y*math.cos(a)
            return w/2+u*scale,h/2-(z*math.cos(b)-v*math.sin(b))*scale,v*math.cos(b)+z*math.sin(b)
        if layers['mesh'].get():
            for u,v in edges:
                clipped=clip_segment(u,v,section)
                if clipped is not None:
                    p,q=map(project,clipped)
                    canvas.create_line(p[0],p[1],q[0],q[1],fill=blend('#8ac8ef','#101820',mesh_opacity.get()),tags=('mesh',))
        visible=[]
        for s in scene:
            if not layers[s.layer].get():continue
            clipped=clip_segment(s.a,s.b,section)
            if clipped is not None:
                p,q=map(project,clipped)
                visible.append(((p[2]+q[2])/2,s,p,q))
        # Wide lithology, then narrower FZ, with trajectory behind both.
        for layer in ('trajectory','lithology','fault'):
            for _,s,p,q in sorted(visible,key=lambda v:v[0]):
                if s.layer!=layer:continue
                color=blend(layer_color(layer,s.label),'#101820',opacity.get())
                canvas.create_line(p[0],p[1],q[0],q[1],fill=color,width={'trajectory':2,'lithology':8,'fault':3}[layer],
                    dash=(3,3) if s.label in ('unknown','conflict') else (),tags=(layer,))
        if layers['blocks'].get():
            for r in sorted(blocks,key=lambda r:project(r)[2]):
                if not inside(r,section):continue
                x,y,_=project(r)
                color='#d3a33c' if r[3]>=1 else '#527c9c'
                canvas.create_rectangle(x-4,y-4,x+4,y+4,outline=blend(color,'#101820',opacity.get()),tags=('blocks',))
        if layers['samples'].get():
            for r in sorted(rows,key=lambda r:project(r)[2]):
                if not inside(r,section):continue
                x,y,_=project(r); color='#ffbf45' if r[3]>=3 else '#48d5ab' if r[3]>=1 else '#527c9c'
                canvas.create_oval(x-2,y-2,x+2,y+2,fill=blend(color,'#101820',opacity.get()),outline='',tags=('samples',))
        if section is not None:
            axis,lo,hi=section
            canvas.create_text(12,34,anchor='nw',fill='#e4edf5',text=f'{"XYZ"[axis]}: {lo:.2f} .. {hi:.2f} m')
        canvas.create_text(12,12,anchor='nw',fill='#e4edf5',text=element.get()+msg(', г/т | Точечные оценки, не запасы',', g/t | Point estimates, not reserves'))
        status.set(msg('Пробы: ','Samples: ')+str(len(rows))+msg(' | Узлы: ',' | Nodes: ')+str(len(blocks)))
    def replace(new):
        nonlocal rows,blocks,fusion,drill_bundle
        drill_bundle=None; fusion=None; element.set('Au'); fusion_status.set(''); rows=new;blocks=[];draw()
    def select_fusion(_=None):
        nonlocal rows,blocks
        if fusion is None:
            element.set('Au'); return
        rows=fusion.points(sample_kind.get(),element.get());blocks=[]
        counts=fusion.counts()
        fusion_status.set(msg('Привязано / всего: ','Linked / total: ')+str(counts['linked'])+'/'+str(len(fusion.assays))+'\n'+msg('Без привязки / конфликт: ','Unlinked / conflict: ')+str(counts['unlinked'])+' / '+str(counts['conflict']))
        draw()
    def join_files():
        nonlocal fusion,drill_bundle
        p=filedialog.askopenfilename(parent=root,title=msg('Анализы','Assays'),filetypes=[('CSV','*.csv')])
        if not p:return
        q=filedialog.askopenfilename(parent=root,title=msg('Координаты','Spatial data'),filetypes=[('CSV','*.csv')])
        if not q:return
        fusion=FusionProject.from_csv(read_text(p),read_text(q));drill_bundle=None;select_fusion()
    def import_drill():
        nonlocal drill_bundle,fusion
        texts=[]
        for ru,en in [('Анализы','Assays'),('Устья','Collars'),('Инклинометрия','Survey'),('Интервалы проб','Sample intervals'),('Литология','Lithology'),('Тектоника FZ','Fault logs')]:
            p=filedialog.askopenfilename(parent=root,title=msg(ru,en),filetypes=[('CSV','*.csv')])
            if not p:return
            texts.append(read_text(p))
        channel=None
        if messagebox.askyesno('GEO BRAIN',msg('Добавить координаты борозд и горстей?','Add channel and grab coordinates?'),parent=root):
            p=filedialog.askopenfilename(parent=root,filetypes=[('CSV','*.csv')])
            if not p:return
            channel=read_text(p)
        bundle=DrillBundle(*texts,channel_spatial=channel)
        drill_bundle=bundle;fusion=bundle.fusion;sample_kind.set('core');select_fusion()
    def guarded(fn):
        def run():
            try: fn()
            except (ValueError,OSError,csv.Error) as exc: messagebox.showerror('GEO BRAIN',str(exc),parent=root)
        return run
    def import_csv():
        p=filedialog.askopenfilename(parent=root,filetypes=[('CSV','*.csv')])
        if p:
            if Path(p).stat().st_size>8*1024*1024: raise ValueError('CSV too large')
            replace(read_csv(Path(p).read_text(encoding='utf-8-sig')))
    def open_file():
        nonlocal fusion,drill_bundle
        p=filedialog.askopenfilename(parent=root,filetypes=[('GEO BRAIN project','*.json')])
        if p:
            schema=project_schema(p)
            if schema=='gb-drill-1':
                bundle=load_drill(p);drill_bundle=bundle;fusion=bundle.fusion;select_fusion()
            elif schema=='gb-fusion-1':
                fusion=load_fusion(p);drill_bundle=None;select_fusion()
            else: replace(load_project(p))
    def save_file():
        base=Path(os.environ.get('GEO_BRAIN_DATA_DIR',str(Path.home())))
        p=filedialog.asksaveasfilename(parent=root,initialdir=str(base),defaultextension='.json')
        if p:
            if drill_bundle is not None: save_drill(p,drill_bundle)
            elif fusion is not None: save_fusion(p,fusion)
            else: save_project(p,rows)
    def mesh_dialog():
        nonlocal mesh,edges
        dialog=tk.Toplevel(root);dialog.title(msg('Каркас OBJ','OBJ mesh'));dialog.transient(root)
        panel=ttk.Frame(dialog,padding=12);panel.pack()
        info=tk.StringVar()
        def refresh():
            info.set(msg('Вершины / грани: ','Vertices / faces: ')+ (f'{len(mesh[0])} / {len(mesh[1])}' if mesh else '0 / 0'))
            draw()
        def load():
            nonlocal mesh,edges
            p=filedialog.askopenfilename(parent=dialog,filetypes=[('OBJ','*.obj')])
            if p:
                candidate=read_obj(read_text(p));candidate_edges=mesh_edges(candidate)
                mesh,edges=candidate,candidate_edges;refresh()
        def export():
            if mesh is None:raise ValueError('No mesh loaded')
            p=filedialog.asksaveasfilename(parent=dialog,defaultextension='.obj')
            if p:
                with Path(p).open('x',encoding='utf-8') as f:f.write(write_obj(mesh))
        def clear():
            nonlocal mesh,edges
            mesh=None;edges=();refresh()
        for ru,en,fn in [('Импорт','Import',load),('Экспорт новой копии','Export new copy',export),('Удалить из вида','Remove overlay',clear)]:
            ttk.Button(panel,text=msg(ru,en),command=guarded(fn)).pack(fill='x')
        ttk.Label(panel,textvariable=info).pack()
        ttk.Label(panel,text=msg('Яркость каркаса','Mesh brightness')).pack()
        ttk.Scale(panel,from_=0,to=1,variable=mesh_opacity,command=lambda _:draw()).pack(fill='x')
        ttk.Label(panel,text=msg('Временный слой, не сохраняется в проекте','Temporary overlay, not saved in project')).pack()
        refresh()
    def layer_dialog():
        nonlocal section
        dialog=tk.Toplevel(root);dialog.title(msg('Слои и разрезы','Layers and sections'));dialog.transient(root)
        panel=ttk.Frame(dialog,padding=14);panel.pack(fill='both',expand=True)
        for name,ru,en in [('trajectory','Траектории','Trajectories'),('lithology','Литология','Lithology'),('fault','FZ и статус описания','FZ and log status'),('samples','Пробы','Samples'),('blocks','Узлы IDW','IDW nodes'),('mesh','Каркас OBJ','OBJ mesh')]:
            ttk.Checkbutton(panel,text=msg(ru,en),variable=layers[name],command=draw).pack(anchor='w')
        ttk.Label(panel,text=msg('Яркость слоёв (имитация прозрачности)','Layer brightness (opacity approximation)')).pack(anchor='w',pady=(10,0))
        ttk.Scale(panel,from_=0,to=1,variable=opacity,command=lambda _:draw()).pack(fill='x')
        ttk.Label(panel,text=msg('Разрез: ось, центр и полная ширина, м','Section: axis, center and full width, m')).pack(anchor='w',pady=(10,0))
        ttk.Combobox(panel,textvariable=section_axis,values=['All','X','Y','Z'],state='readonly').pack(fill='x')
        ttk.Entry(panel,textvariable=section_center).pack(fill='x');ttk.Entry(panel,textvariable=section_width).pack(fill='x')
        def apply_section():
            nonlocal section
            try:
                if section_axis.get()=='All':section=None
                else:
                    center=float(section_center.get());width=float(section_width.get())
                    if not math.isfinite(center) or not math.isfinite(width) or width<=0:raise ValueError('Invalid section')
                    section=('XYZ'.index(section_axis.get()),center-width/2,center+width/2)
                draw()
            except ValueError as exc:messagebox.showerror('GEO BRAIN',str(exc),parent=dialog)
        ttk.Button(panel,text=msg('Применить разрез','Apply section'),command=apply_section).pack(fill='x',pady=4)
        ttk.Label(panel,text=msg('FZ: красный; нет FZ: зелёный; неизвестно: серый пунктир; конфликт: пурпурный пунктир','FZ: red; no FZ: green; unknown: dashed grey; conflict: dashed magenta'),wraplength=310).pack(pady=5)
    def request_updates():
        nonlocal exit_code
        if messagebox.askyesno('GEO BRAIN', msg('Приложение закроется. Несохранённые данные и расчёты будут потеряны. Продолжить?', 'The application will close. Unsaved data and calculations will be lost. Continue?'),parent=root):
            exit_code=42; root.destroy()
    def calculate():
        nonlocal blocks
        if not rows: raise ValueError('No measured linked samples for this selection')
        blocks=estimates(rows,float(size.get()));draw()
    def reset():
        nonlocal a,b,zoom
        a=.65;b=.4;zoom=1.;draw()
    def press(e):
        nonlocal drag
        drag=(e.x,e.y)
    def move(e):
        nonlocal a,b,drag
        if drag:
            a+=(e.x-drag[0])*.009;b=max(-1.5,min(1.5,b+(e.y-drag[1])*.009));drag=(e.x,e.y);draw()
    def release(_):
        nonlocal drag
        drag=None
    def wheel(e):
        nonlocal zoom
        direction=1 if (getattr(e,'delta',0)>0 or getattr(e,'num',0)==4) else -1
        zoom=max(.2,min(8,zoom*1.1**direction));draw()
    def translate(_=None):
        for key,widget in labels.items(): widget.config(text=msg(*translations[key]))
        draw()
    selector=ttk.Combobox(sidebar,textvariable=lang,values=['RU','EN'],state='readonly',width=7)
    selector.pack();selector.bind('<<ComboboxSelected>>',translate)
    for key,fn in [('demo',lambda:replace(demo())),('csv',import_csv),('fusion',join_files),('drill',import_drill),('open',open_file),('save',save_file),('layers',layer_dialog),('mesh',mesh_dialog),('reset',reset)]:
        labels[key]=ttk.Button(sidebar,command=guarded(fn));labels[key].pack(fill='x',pady=4)
    for variable,values in [(sample_kind,['core','channel']),(element,['Au','Ag'])]:
        choice=ttk.Combobox(sidebar,textvariable=variable,values=values,state='readonly',width=10)
        choice.pack(pady=3);choice.bind('<<ComboboxSelected>>',select_fusion)
    ttk.Label(sidebar,textvariable=fusion_status,wraplength=230).pack(pady=3)
    labels['size']=ttk.Label(sidebar);labels['size'].pack(pady=(15,2))
    ttk.Entry(sidebar,textvariable=size,width=10).pack()
    labels['estimate']=ttk.Button(sidebar,command=guarded(calculate));labels['estimate'].pack(fill='x',pady=6)
    labels['updates']=ttk.Button(sidebar,command=request_updates)
    labels['updates'].pack(fill='x',pady=6)
    if os.environ.get('GEO_BRAIN_MANAGED')!='1': labels['updates'].config(state='disabled')
    ttk.Label(sidebar,textvariable=status).pack(pady=8)
    ttk.Label(sidebar,text='REAKTIV | Apache-2.0').pack(pady=8)
    canvas.bind('<Configure>',draw);canvas.bind('<ButtonPress-1>',press);canvas.bind('<B1-Motion>',move);canvas.bind('<ButtonRelease-1>',release)
    for event in ('<MouseWheel>','<Button-4>','<Button-5>'): canvas.bind(event,wheel)
    translate()
    if gui_smoke:
        root.update();calculate();root.update()
        if not canvas.find_all() or not blocks: raise RuntimeError('Empty desktop')
        fusion=FusionProject.from_csv('sample_id,kind,au,ag\n001,core,0,2\n002,core,<0.2,3\n001,channel,4,\nP,core,5,6\n','sample_id,kind,x,y,z\n001,core,0,0,0\n002,core,10,0,0\n001,channel,20,0,0\n')
        select_fusion();calculate();root.update()
        if rows!=[(0,0,0,0)] or blocks[0][3]!=0: raise RuntimeError('Core Au mismatch')
        element.set('Ag');select_fusion();calculate();root.update()
        if len(rows)!=2 or not blocks: raise RuntimeError('Core Ag mismatch')
        sample_kind.set('channel');select_fusion();root.update()
        if rows or blocks: raise RuntimeError('Missing channel Ag leaked into model')
        element.set('Au');select_fusion();calculate();root.update()
        if rows!=[(20,0,0,4)] or blocks[0][3]!=4: raise RuntimeError('Channel Au mismatch')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'fusion.json';save_fusion(path,fusion)
            if load_fusion(path)!=fusion: raise RuntimeError('Fusion roundtrip mismatch')
        drill_bundle=DrillBundle('sample_id,kind,au,ag\nA,core,2,3\n','hole_id,x,y,z\nH,0,0,0\n','hole_id,md,azimuth,dip\nH,0,0,-90\nH,20,0,-90\n','sample_id,hole_id,from,to\nA,H,0,10\n','hole_id,from,to,lithology\nH,0,10,sandstone\n','hole_id,from,to,state\nH,0,3,fz\n')
        fusion=drill_bundle.fusion;sample_kind.set('core');element.set('Au');select_fusion();calculate();root.update()
        if len(rows)!=1 or abs(rows[0][2]+5)>1e-8 or blocks[0][3]!=2:raise RuntimeError('Drill midpoint view mismatch')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'drill.json';save_drill(path,drill_bundle)
            if load_drill(path).data()!=drill_bundle.data():raise RuntimeError('Drill bundle roundtrip mismatch')
        for tag in ('trajectory','lithology','fault','samples','blocks'):
            if not canvas.find_withtag(tag):raise RuntimeError('Missing layer '+tag)
        layers['fault'].set(False);draw()
        if canvas.find_withtag('fault'):raise RuntimeError('Hidden fault layer still visible')
        layers['fault'].set(True);section=(2,-4,-1);draw()
        if canvas.find_withtag('samples') or not canvas.find_withtag('trajectory'):raise RuntimeError('Section filtering mismatch')
        section=None;draw()
        mesh=read_obj('v 0 0 0\nv 10 0 0\nv 0 10 0\nf 1 2 3\n');edges=mesh_edges(mesh);draw()
        if len(canvas.find_withtag('mesh'))!=3:raise RuntimeError('Mesh overlay mismatch')
        layers['mesh'].set(False);draw()
        if canvas.find_withtag('mesh'):raise RuntimeError('Mesh visibility mismatch')
        root.destroy();print('Desktop render smoke OK');print('Fusion view smoke OK');print('Drill view smoke OK');print('Layer and section smoke OK');return
    root.mainloop()
    return exit_code


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--self-test',action='store_true')
    mode.add_argument('--gui-smoke',action='store_true')
    args=p.parse_args()
    if args.self_test: self_test()
    else: raise SystemExit(desktop(args.gui_smoke) or 0)
