import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/fedora_software_api'))
from native_badge_adapter import should_adapt,verified_native_catalog
class NativeRPMBadgeContract(unittest.TestCase):
 def test_only_original_apt_card_badge_with_verified_authority_is_adapted(self):
  self.assertTrue(should_adapt('DEB',['badge-apt'],['vertical','app-card'],True))
  for args in [('DEB',['badge-apt'],['app-card'],False),('DEB',['badge-apt'],['dialog'],True),('Flatpak',['badge-flatpak'],['app-card'],True),('DEB',[],['app-card'],True),('DEB import',['badge-apt'],['app-card'],True)]:self.assertFalse(should_adapt(*args))
 def test_catalog_requires_real_native_source_metadata_and_no_errors(self):
  data={'backend':'Fedora native RPM/DNF; original labels','ubuntu_libraries_used':False,'available_catalog_loaded':True,'errors':[],'packages':{'mousepad':{'installed':{'source':'native Fedora RPM database'},'candidate':{'source':'native Fedora DNF repository metadata'}}}}
  self.assertTrue(verified_native_catalog(data))
  for field,value in [('packages',{}),('backend','APT'),('ubuntu_libraries_used',True),('available_catalog_loaded',False),('errors',['broken'])]:
   broken=copy.deepcopy(data);broken[field]=value;self.assertFalse(verified_native_catalog(broken))
  data['packages']['mousepad']['candidate']['source']='Ubuntu apt archive';self.assertFalse(verified_native_catalog(data))
 def test_empty_version_rows_do_not_count_as_native_package_authority(self):
  data={'backend':'Fedora native RPM/DNF','ubuntu_libraries_used':False,'available_catalog_loaded':True,'errors':[],'packages':{'fake':{'installed':None,'candidate':None}}}
  self.assertFalse(verified_native_catalog(data))
