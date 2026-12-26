FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-tk xvfb xdotool wmctrl x11-utils imagemagick dbus-x11 procps fonts-dejavu-core libgl1-mesa-dri \
      kwin-x11 plasma-desktop plasma-workspace breeze \
      xfwm4 xfce4-panel xfdesktop4 xfconf plank arc-theme adwaita-icon-theme \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /desk-proxy
COPY desk_proxy desk_proxy
COPY profiles profiles
USER 1000
ENTRYPOINT ["python3", "-m", "desk_proxy.probe"]
