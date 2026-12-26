# static-demo — генератор статического сайта ресторана

Статическая HTML+CSS-реплика публичного меню (`apps/public-menu`) для ресторана
love-eatery / «Noir & Ember»: 3 локали (`en/es/ru`) × 5 страниц
(`index`, `menu`, `contacts`, `reserve`, `language`). Дизайн-классы скопированы
из компонентов public-menu; CSS — развёрнутый tailwind-бандл (`site/assets/menu.css`)
+ кастомный `style.css`; JS — только enhancements (`site/assets/enhance.js`:
scroll-spy табов с lock во время плавного скролла, show success-формы брони).
Картинки блюд — внешние URL object-storage, так что `site/` самодостаточен.

## Запуск

```bash
cd apps/public-menu/static-demo
npm install          # lucide-static + simple-icons — источники SVG-иконок
python3 gen.py       # → site/{en,es,ru}/*.html
```

Входы: `menu.json` (дамп `GET /api/public/menu/love-eatery`: restaurant /
categories / items) + локали `../src/locales/{en,es,ru}.json` (секции
`publicMenu` и `publicReserve`). Кэш-басты `?v=N` в `<link>`/`<script>` бампятся
в `gen.py` вручную при правке `site/assets/*`.

## Заметка на будущее (не реализовано)

После **каждого сохранения меню владельцем ресторана** (edit menu в dashboard)
должен выполняться этот скрипт: новый дамп API → `menu.json` → `python3 gen.py`
→ обновлённый `site/` выкатывается на vps. Т.е. статический сайт ресторана
пересобирается тем же генератором, а не руками. Пока что генератор живёт здесь
как артефакт и референс дизайна; деплой демо — см. `qr-static-demo.conf`
(nginx, vps `/home/deploy/apps/qr-static-demo/current`, `Cache-Control: no-store`
на все ответы, server_name: iqrest.carta-digital.ru, iqrtest222222.iq-rest.com,
46.225.143.221).

## Структура

- `gen.py` — генератор (иконки берёт из `node_modules/{lucide-static,simple-icons}`);
- `menu.json` — дамп меню ресторана;
- `site/` — сгенерированный сайт (html + `assets/{menu.css,style.css,enhance.js}`);
- `qr-static-demo.conf` — nginx-конф демо-домена;
- `node_modules/` — не коммитится (gitignore), ставится `npm install`.