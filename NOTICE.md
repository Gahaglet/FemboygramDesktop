# NOTICE

Femboygram Desktop — неофициальный форк клиента Telegram для Windows.

## Происхождение

- База: [AyuGramDesktop](https://github.com/AyuGram/AyuGramDesktop), тег
  `v7.2.9`, коммит `d4b7546e77f93ac4c9bb53a3fcf7e9ffbbecf1b5`.
- AyuGramDesktop — форк [Telegram Desktop](https://github.com/telegramdesktop/tdesktop)
  версии 7.2.9 с открытым исходным кодом (GPL-3.0). В нём реализованы Ghost Mode,
  история удалённых и изменённых сообщений и расширенные настройки.
- Исходники базового клиента не входят в этот репозиторий. CI клонирует
  закреплённый тег отдельно и применяет overlay из `scripts/apply_overlay.py`.
- В интерфейсе унаследованные функции представлены под именем Femboygram.
  Названия AyuGram, exteraGram, exteraless, NagramX и Swiftgram используются
  только в документации для описания происхождения кода.

## Что изменено

- Брендинг приложения, установщика, ярлыков, AppUserModelID и каталога данных.
- Все 12 пресетов иконок заменены иконкой Femboygram; выбор иконки сведён к одной.
- Отключены удалённая конфигурация AyuGram, наследованные бейджи, донаты и
  определение даты регистрации через ботов.
- Языковые паки AyuGram зеркалированы в `langs/` и перебрендированы.
- Убраны `Updater.exe`, `d3dcompiler_47.dll` и подпись `SignTool=sha256` из
  установщика; автообновление и crash reports отключены.

Полный список правок и их причины — в [`docs/FEATURES.md`](docs/FEATURES.md) и
[`docs/BUILD.md`](docs/BUILD.md).

## Лицензия

Код Femboygram распространяется по лицензии **GNU General Public License
version 3.0** (GPL-3.0), как и AyuGramDesktop. Полный текст — в файле
[`LICENSE`](LICENSE).

## Товарные знаки

Telegram — товарный знак Telegram Messenger LLP. Femboygram не связан с Telegram,
AyuGram, exteraGram, NagramX или Swiftgram и не поддерживается ими.

## Сторонние компоненты

В сборке используются библиотеки Telegram Desktop, Qt 5.15.19 (LGPL-3.0),
OpenSSL, FFmpeg, tg_owt и другие компоненты с собственными лицензиями. Их тексты
поставляются вместе с исходниками соответствующих проектов и не изменяются этим
репозиторием.
