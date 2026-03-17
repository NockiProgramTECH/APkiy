[app]

# ─── Informations de base ───────────────────────────────────────────────────
title = Boutique Gestion
package.name = boutiquegestion
package.domain = org.boutique
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 1.0.0

# ─── Dépendances Python ─────────────────────────────────────────────────────
requirements = python3,kivy==2.3.0,kivymd==1.2.0,cython

# ─── Orientation & fenêtres ─────────────────────────────────────────────────
orientation = portrait
fullscreen = 0

# ─── Android ────────────────────────────────────────────────────────────────
android.permissions = WRITE_EXTERNAL_STORAGE, READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True
android.arch = arm64-v8a

# ─── Icône et splash (facultatif, à remplacer) ─────────────────────────────
# icon.filename = assets/icon.png
# presplash.filename = assets/splash.png

[buildozer]
log_level = 2
warn_on_root = 1
