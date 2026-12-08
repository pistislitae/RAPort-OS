"""Read-only original GTK badge diagnostics. Does not relabel or replace any UI."""
import json,os
from pathlib import Path

def install():
    output=os.environ.get('DESERT_NATIVE_BADGE_DIAGNOSTICS')
    if not output:return
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk,GLib
    ticks=[0]
    def children(widget):
        try:return widget.get_children()
        except (AttributeError,TypeError):return []
    def labels(widget,depth=0):
        found=[]
        if isinstance(widget,Gtk.Label):found.append(widget.get_text())
        if depth<2:
            for child in children(widget):found+=labels(child,depth+1)
        return found[:40]
    def sample():
        ticks[0]+=1;rows=[];stack=list(Gtk.Window.list_toplevels());visited=set()
        while stack and len(visited)<3000:
            widget=stack.pop()
            if widget in visited:continue
            visited.add(widget);stack+=children(widget)
            if isinstance(widget,Gtk.Label) and widget.get_text().strip() in ['DEB','RPM','Flatpak']:
                chain=[];current=widget
                for _ in range(5):
                    if current is None:break
                    chain.append({'GTK_type':type(current).__name__,'widget_name':current.get_name(),'CSS_classes':current.get_style_context().list_classes(),'nearby_labels':labels(current)})
                    current=current.get_parent()
                rows.append({'actual_text':widget.get_text(),'ancestors':chain})
        Path(output).write_text(json.dumps({'read_only':True,'labels_changed':0,'sample':ticks[0],'visited_GTK_widgets':len(visited),'toplevel_windows':len(Gtk.Window.list_toplevels()),'actual_badges':rows},indent=2))
        return ticks[0]<100
    GLib.timeout_add(1000,sample)
