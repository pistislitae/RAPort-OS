FROM fedora:45
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN dnf -y install \
    python3 python3-gobject python3-cairo python3-pillow python3-cairosvg \
    xfce4-session xfce4-panel xfce4-settings xfwm4 xfdesktop Thunar \
    xfce4-terminal xfce4-appfinder xfce4-screenshooter mousepad \
    /usr/bin/Xvfb /usr/bin/xauth /usr/bin/xdpyinfo /usr/bin/xprop /usr/bin/xwininfo \
    dbus-daemon xdotool wmctrl procps-ng fontconfig \
    dejavu-sans-fonts dejavu-sans-mono-fonts adwaita-icon-theme \
    picom mesa-dri-drivers /usr/bin/glxinfo desktop-file-utils \
    && dnf clean all
# Optional plugin availability is recorded; baseline uses only built-in plugins.
RUN for package in xfce4-docklike-plugin xfce4-pulseaudio-plugin gtk-murrine-engine nm-connection-editor pavucontrol xfce4-power-manager; do \
      if dnf -y install "$package"; then echo "$package=installed"; \
      else echo "$package=unavailable"; fi; \
    done > /opt/raport-optional-packages.log 2>&1; dnf clean all
RUN useradd --create-home --uid 1000 --shell /bin/bash tester
ENV LANG=C.UTF-8 XDG_CURRENT_DESKTOP=XFCE XDG_SESSION_TYPE=x11
WORKDIR /repo
ENV HOME=/home/tester
USER tester
