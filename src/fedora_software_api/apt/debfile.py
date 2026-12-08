"""Do not mistake Debian binary packages for native Fedora RPMs."""
class DebPackage:
    def __init__(self,*args,**kw):
        raise ValueError('Local DEB installation has no native RPM equivalent. Use a Fedora repository/RPM or Flatpak; this action is not accepted yet.')
