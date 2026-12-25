# DotaGuide

A Dota 2 guide in Russian: every hero with abilities, popular items, counter-picks, the meta by position and tips for beginners.

- Website: https://cola129.github.io/dota2guide/
- The site is in the `docs/` folder and is served via GitHub Pages.
- Data updates automatically every 6 hours (tab Actions → «Обновление данных»). To run manually: Actions → «Обновление данных» → Run workflow.
- Heroes, abilities and items come from [dotaconstants](https://github.com/odota/dotaconstants); ability descriptions are the game's own Russian text.
- Win rates by rank, pro picks and bans, item popularity and matchups come from the [OpenDota](https://www.opendota.com) API.
- Counter-picks are calculated from public matches: how much more often a hero wins against another one than usual, adjusted for the fact that some heroes are simply stronger. Older matches gradually count less.
- Positions (1–5) where heroes are usually played are set by hand in `update.py` (`POS`).
- Draft helper: pick up to five enemy heroes and the site suggests the best answers.
- Favorite heroes and the selected rank are saved in the browser.
- Build the data yourself: `python update.py` (or `python update.py static` for heroes only).

# DotaGuide

Гайд по Dota 2 на русском: все герои со способностями, популярные предметы, контрпики, мета по позициям и советы новичкам.

- Сайт: https://cola129.github.io/dota2guide/
- Сайт лежит в папке `docs/` и раздаётся через GitHub Pages.
- Данные обновляются сами каждые 6 часов (вкладка Actions → «Обновление данных»). Запустить вручную: Actions → «Обновление данных» → Run workflow.
- Герои, способности и предметы — из [dotaconstants](https://github.com/odota/dotaconstants), описания способностей — родной русский текст из игры.
- Винрейты по рангам, пики и баны на про-сцене, популярные предметы и матчапы — из API [OpenDota](https://www.opendota.com).
- Контрпики считаются по публичным матчам: насколько чаще герой выигрывает против другого, чем обычно, с поправкой на то, что одни герои просто сильнее других. Старые матчи постепенно весят меньше.
- Позиции (1–5), на которых обычно играют героя, заданы вручную в `update.py` (`POS`).
- Помощник драфта: выбери до пяти вражеских героев — сайт подскажет лучшие ответы.
- Мета: «Кого брать» по позициям с основными предметами, «Что покупать» против разных угроз и полная таблица. Советы по предметам (`THREATS`) и сложность героев (`EASY`, `HARD`) заданы вручную в `docs/index.html`.
- Готовые сборки — предметы в инвентаре к концу игры в матчах про и высоких рангов, отдельно для коров и саппортов.
- Избранные герои и выбранный ранг сохраняются в браузере.
- Собрать данные у себя: `python update.py` (или `python update.py static` — только герои).
