# Desktop development prototype / Прототип Windows

Run `python gb_app.py` in Python with Tk. Native offline window with a rotating point cloud, synthetic demo, x,y,z,au CSV, point-preview JSON (new schema, not a legacy project reader), IDW grid centers and RU/EN basic controls. The original browser preview is not replaced; this is a parallel native proof of concept. No network calls. Do not mix core and channel samples; this preliminary CSV format cannot distinguish them. Censored grades are rejected, not converted to zero. The grid is a point estimate, not a reserve estimate.

Windows CI builds a development GeoBrainApp.exe, runs a numerical self-test and a native-window smoke test. No public binary release or installer. The full scientific modules, Ag, native Micromine import, updater GUI, legacy project compatibility and field validation are pending. Projects saved explicitly; an existing file is never overwritten.

Инициатор и автор геологической концепции: REAKTIV (Cheddankin). Лицензия Apache-2.0. Только синтетика в публичном репозитории.