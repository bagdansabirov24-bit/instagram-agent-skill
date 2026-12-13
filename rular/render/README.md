# rular/render — «Қазақтың рулары» видео жасау құралдары

0. `make_voice.py <episode_dir> <work_dir>` — барлық кадрдың дауысы (ONLY=0,3 — тек көрсетілген кадрлар). `shots.json`-дағы `tempo`, `fx` (hooves/drums), `zhuz_line` кілттері қолданылады.
Құбыр (cloud sandbox, Blender/edge-tts қолжетімсіз болған жағдайға арналған):
1. `voice.py` — Piper (github.com/rhasspy/piper releases: `piper_linux_x86_64.tar.gz`, `v0.0.2/voice-kk-issai-high.tar.gz`), 1-спикер (ISSAI KazakhTTS M1, ер дауыс). Әр кадрға wav + сөз тайминг.
2. `render_episode.py <episode_dir> <work_dir> [--sample|--frames-only]` — 3D toon кадрлар (`3d/core3d.py` numpy/PIL cel-shading рендерері, `3d/assets.py` ассеттер, `scenes_rular.py` сахналар), субтитр, белгілер (`overlay.py`).
3. `audio.py <work_dir>` — дауыс өңдеу (HPF 80 Гц, EQ, компрессия, жеңіл reverb, +4% темп), домбыра/қобыз синтезі, жел, тұяқ, барабан, ducking, −14 LUFS.
4. Encode: `hqdn3d` + 2-pass x264 3.8 Мбит/с (≤50 МБ).
5. `cover.py <episode_dir> <out.jpg>` — мұқаба.
6. `frames_at.py <episode_dir> <work_dir> t1 t2 …` — көрсетілген уақыттардағы жеке кадрлар (`<work>/check/`), тексеру үшін.

Сахналар (№9 қосымшасы): `chronicle` — ашық қолжазба кітап (`assets.chronicle_book`), `tamga_at` сөзінде эмблема көтеріледі; `mausoleum_crane` — кесене, crane + orbit (түйесіз). Карта: `JALAIR_AREA`, Қаратал, Көксу өзендері.

Сахналар (№10 қосымшасы): `fortress_siege` — бекіністі айнала шапқан салт аттылар шеңбері (crane down → биік orbit, зорлықсыз); `fortress_year` енді `marks` (шкаладағы жылдар) кілтін қабылдайды; `tree_fan` — `wide` (бөлектелген бала болса да толық желпуіш orbit), `dist` (камера қашықтығы), 6+ балада радиусы кезектеседі. Карта: `SHEKTI_AREA` (Сырдың төменгі ағысы, Арал маңы, Ырғыз, Ақтөбе).

№11 қосымшасы: карта аймағы `KYPSHAK_AREA` (Торғай–Тобыл алабы, Қостанай облысы). Жаңа сахна жоқ — `tree_fan` (Орта жүз → 6, Қыпшақ → 4, Қарақыпшақ → 5), `chronicle` (ағартушы), `fortress_siege` қайта қолданылды.

№12 қосымшасы (Қаңлы): жаңа ассет `assets.cart` / `cart_wheel` — биік дөңгелекті ағаш арба (дөңгелектері жүрген жолға сай айналады, алдында салт атты). Жаңа сахна `cart_legend` — `mode: one` (бір арба: 3/4 dolly → дөңгелекке push-in) және `mode: caravan` (арба керуені, шөптен crane up). Карта аймақтары: `KANGLY_AREA` (Орта Сырдария–Қаратау–Талас–Ташкент), `KANGLY_TODAY_AREA` (Түркістан облысы + Жетісу).

№13 қосымшасы (Беріш): `assets.RIVERS["Еділ"]` (Еділдің төменгі ағысы, шекарадан батысқа), `BERISH_AREA` (Еділ–Жайық аралығы = Бөкей ордасы жері). Жаңа сахна жоқ — `map_area` (3 рет), `tree_fan` (`per_word`), `chronicle`, `yurt_night`, `fortress_siege`, `banner_word` қайта қолданылды.

№14 қосымшасы (Қоңырат): жаңа тамға `tamga: "bosaga"` — «босаға» (П тәрізді: екі жақтау + маңдайша). Карта аймақтары: `KONYRAT_AREA` (Қаратау–орта Сырдария–төменгі Шу), `TURKISTAN_AREA` (бүгінгі Түркістан облысы, стильдендірілген). `tree_two` енді көп сөзді атаулардың («Көктің ұлы») бірінші сөзін needle ретінде алады.
