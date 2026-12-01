# Сборка Femboygram Desktop

## Что понадобится

| Компонент | Версия |
| --- | --- |
| Windows | 10/11 x64 |
| Visual Studio | 2022 17.14 или 2026 с toolset **14.44** (`v143`-совместимый) |
| Windows SDK | `10.0.26100.0` |
| Python | 3.11+ |
| Git | любая актуальная |
| Inno Setup | 6.x (для установщика) |
| 7-Zip | для портативного архива |

Сборка идёт из **x64 Native Tools Command Prompt**. Для VS 2022:

```bat
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" -vcvars_ver=14.44
```

Для VS 2026 путь будет `...\Microsoft Visual Studio\18\...`.

## 1. Исходники и overlay

В репозитории нет исходников клиента — только overlay. Склонируйте закреплённый
тег и примените правки:

```bat
git clone --depth 1 --branch v7.2.9 https://github.com/AyuGram/AyuGramDesktop.git upstream
cd upstream
git submodule update --init --depth=1
cd ..
python scripts\apply_overlay.py --root upstream
```

`apply_overlay.py` проверяет, что `HEAD` совпадает с
`d4b7546e77f93ac4c9bb53a3fcf7e9ffbbecf1b5`, и завершится ошибкой на другом
коммите.

## 2. Зависимости

Подготовка библиотек и Qt занимает несколько часов и требует ~20 ГБ диска:

```bat
cd upstream
Telegram\build\prepare\win.bat silent
```

Overlay уже:

- исключил стадии `breakpad` и `stackwalk` (crash reports отключены, ATL не нужен);
- перевёл Qt 5.15.19 на сборку только `-release`;
- оставил `-force-debug-info` (PDB полезны для отладки).

Библиотеки складываются рядом с репозиторием:

```text
TBuild\
  FemboygramDesktop\   <- upstream + overlay
  Libraries\win64\     <- статические библиотеки и Qt-5.15.19
  ThirdParty\          <- msys64, python, rust, jom, NuGet
  DesktopPrivate\      <- заглушки ключей
```

### Заглушки DesktopPrivate

`Telegram/SourceFiles/config.h` включает `alpha_private.h` только в alpha-сборках
(`TDESKTOP_ALPHA_VERSION != 0`). Обычной сборке заглушка не нужна, но CI создаёт
её заранее — на случай, если конфигурация изменится:

```bat
mkdir ..\DesktopPrivate
echo static const char *AlphaPrivateKey = "stub"; > ..\DesktopPrivate\alpha_private.h
```

Для полной сборки Packer (в Femboygram он не собирается) дополнительно нужен
`packer_private.h`; CI создаёт и его.

## 3. Конфигурация и сборка

```bat
cd upstream\Telegram
call configure.bat x64 ^
  -D TDESKTOP_API_ID=2040 ^
  -D TDESKTOP_API_HASH=b18441a1ff607e10a989891a5462e627 ^
  -D CMAKE_CONFIGURATION_TYPES=Release ^
  -D DESKTOP_APP_SPECIAL_TARGET=win64 ^
  -D DESKTOP_APP_DISABLE_AUTOUPDATE=ON ^
  -D DESKTOP_APP_DISABLE_CRASH_REPORTS=ON
cmake --build ..\out --config Release --parallel 4
```

Пара `2040` / `b18441a1ff607e10a989891a5462e627` — публичные ключи Telegram
Desktop. Для собственного форка лучше зарегистрировать свои в
`my.telegram.org` и передать через `TDESKTOP_API_ID` / `TDESKTOP_API_HASH`.

Готовый бинарник: `upstream\out\Release\Femboygram.exe`.

## 4. Установщик и портативная версия

```bat
cd upstream\out\Release
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" ^
  /DMyAppVersion=7.2.9 ^
  /DMyAppVersionFull=7.2.9 ^
  /DMyBuildTarget=win64 ^
  /DReleasePath=%CD% ^
  ..\..\Telegram\build\setup.iss
```

Получится `femboygram-setup-x64.7.2.9.exe`.

Портативный архив:

```bat
mkdir portable\FemboygramDesktop\FemboygramForcePortable
copy Femboygram.exe portable\FemboygramDesktop\
type nul > portable\FemboygramDesktop\FemboygramForcePortable\.keep
"C:\Program Files\7-Zip\7z.exe" a -mx9 femboygram-portable-x64.7.2.9.zip .\portable\*
```

Маркер `FemboygramForcePortable` заставляет клиент хранить `tdata` рядом с
исполняемым файлом.

## CI

`.github/workflows/build.yml` состоит из трёх job'ов:

1. **deps** — клонирует upstream, применяет overlay, собирает `ThirdParty`,
   `Libraries` и Qt, чистит лишнее и сохраняет три кэша.
2. **build** — восстанавливает кэши, собирает приложение, печатает установщик и
   портативный ZIP, загружает артефакты.
3. **release** — по тегу или при `publish=true` создаёт GitHub Release и
   прикладывает установщик, ZIP и `SHA256SUMS.txt`.

Кэш-ключи привязаны к хэшу `scripts/apply_overlay.py` и закреплённому тегу,
поэтому изменение overlay автоматически пересобирает зависимости. Job'ы
ограничены 355 минутами — на холодную сборку Qt и `tg_owt` на 4 vCPU этого
хватает с запасом.

Если зависимости уже закэшированы, повторная сборка приложения занимает
существенно меньше времени.
