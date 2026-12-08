"""Correct format text on original native RPM app-card badges only.
No replacement UI, ELF patch, global translation or automatic privilege grant.
"""
import json,os
from pathlib import Path
_authority=None
_installed=False
_changes=[]
SOURCES={'native Fedora RPM database','native Fedora DNF repository metadata'}

def verified_native_catalog(data):
    rows=data.get('packages',{})
    return bool(rows) and all(row.get('installed') or row.get('candidate') for row in rows.values()) and data.get('ubuntu_libraries_used') is False and data.get('available_catalog_loaded') is True and data.get('errors')==[] and data.get('backend','').startswith('Fedora native RPM/DNF') and all(value.get('source') in SOURCES for row in rows.values() for value in [row.get('installed'),row.get('candidate')] if value is not None)

def should_adapt(text,classes,parent_classes,authority):
    return authority is True and text=='DEB' and 'badge-apt' in classes and 'app-card' in parent_classes

def activate(data):
    global _authority,_installed
    if os.environ.get('DESERT_FEDORA_SOFTWARE_BACKEND')!='1' or os.environ.get('DESERT_NATIVE_RPM_BADGES')!='1':return False
    _authority={'backend':data.get('backend'),'native_package_count':len(data.get('packages',{})),'native_source_fields_verified':True} if verified_native_catalog(data) else None
    if _authority is None:return False
    if _installed:return True
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk,GLib
    def children(w):
        try:return w.get_children()
        except (AttributeError,TypeError):return []
    def sample():
        if _authority is None:return True
        stack=list(Gtk.Window.list_toplevels());seen=set();changed=False
        while stack and len(seen)<6000:
            widget=stack.pop()
            if widget in seen:continue
            seen.add(widget);stack+=children(widget)
            if not isinstance(widget,Gtk.Label):continue
            parent=widget.get_parent()
            if parent is None:continue
            classes=widget.get_style_context().list_classes();parent_classes=parent.get_style_context().list_classes()
            if not should_adapt(widget.get_text(),classes,parent_classes,True):continue
            # These exact classes and direct-parent relation were observed in
            # authenticated original Actions run48052780182, not invented UI.
            card_labels=[x.get_text() for x in children(parent) if isinstance(x,Gtk.Label) and x is not widget]
            widget.set_text('RPM')
            _changes.append({'before':'DEB','after':widget.get_text(),'original_CSS_classes':classes,'CSS_classes_after':widget.get_style_context().list_classes(),'original_parent_CSS_classes':parent_classes,'actual_card_labels':card_labels,'native_authority':_authority})
            del _changes[:-100];changed=True
        output=os.environ.get('DESERT_NATIVE_BADGE_AUDIT')
        if changed and output:Path(output).write_text(json.dumps({'original_ELF_modified':False,'replacement_UI_used':False,'only_badge_apt_inside_original_app_card':True,'changes':_changes},indent=2))
        return True
    GLib.timeout_add(500,sample);_installed=True;return True
