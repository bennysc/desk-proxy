# KDE Plasma, set up to behave like Windows 11: buttons on the right, no outline, Super+Left tiles.
export QT_QPA_PLATFORM=xcb KDE_FULL_SESSION=true KDE_SESSION_VERSION=5 XDG_CURRENT_DESKTOP=KDE LIBGL_ALWAYS_SOFTWARE=1
mkdir -p "$HOME/.config"
printf '[Compositing]\nEnabled=false\n' > "$HOME/.config/kwinrc"
printf '[Windeco]\nButtonSize=3\n[Common]\nOutlineIntensity=OutlineOff\n' > "$HOME/.config/breezerc"
printf '[kwin]\nWindow Quick Tile Left=Meta+Left,Meta+Left,Tile Left\n' > "$HOME/.config/kglobalshortcutsrc"
kglobalaccel5 &
sleep 1
kwin_x11 &
sleep 2
plasmashell &
wait
