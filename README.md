# GRAVHOUNDS: русификатор

Неофициальный фанатский перевод GRAVHOUNDS (Steam 2440760) на русский: интерфейс, реплики персонажей, субтитры вступления и кириллица в шрифте игры.

## Установка

Скачайте архив из Releases и положите три файла из него в папку игры:

```
GravHounds/WFO/Content/Paks/zz_RussianLoc_P.pak
GravHounds/WFO/Content/Paks/zz_RussianLoc_P.utoc
GravHounds/WFO/Content/Paks/zz_RussianLoc_P.ucas
```

В настройках игры должен быть выбран English: мод подменяет английский язык, потому что список языков зашит в сборке. Чтобы вернуть оригинал, удалите эти три файла.

## Известные проблемы

- Текст приветствия на стартовом экране остаётся английским.
- Перевод проверен в игре только на стартовом экране. Остальное может не влезать в интерфейс или местами оставаться английским.
- Кириллица построена на Roboto и немного отличается по стилю от латиницы Saira.
- После обновления игры перевод может частично слететь, тогда его нужно пересобрать.

## Как устроен мод

- `.pak` версии 12 с `en/Game.locres`, шрифтами `.ufont` и `.srt`. Хеши исходных строк сохранены.
- Рядом обязателен пустой контейнер IoStore (`.utoc` и `.ucas`): без него игра не использует `.pak`.

## Сборка

Нужны своя копия игры, Linux x86-64, gcc, Python 3 и fontTools. Английские тексты игры в репозиторий не входят, они извлекаются из вашей копии.

`oodec.c` вызывает декодер Oodle из exe игры. Его адрес (`7eaaa20` в `extract.py`) подходит только для текущей сборки.

```bash
gcc -O1 -w -o oodec oodec.c
G=/путь/к/GravHounds
python3 -I extract.py "$G/WFO/Content/Paks/pakchunk0-Windows.pak" "$G/WFO/Binaries/Win64/WFOSteam-Win64-Shipping.exe" "$PWD" "$PWD/x" WFO/Content/Localization/Game/en/Game.locres
python3 -I work.py "$PWD" x/WFO/Content/Localization/Game/en/Game.locres
```

Затем извлеките тем же `extract.py` все `.ufont` Saira и `Engine/Content/Slate/Fonts/Roboto-{Regular,Medium,Bold,Black}.ttf` и соберите мод:

```bash
mkdir -p out/pak
python3 mkfonts.py x out/pak
python3 -I build.py "$PWD" "$PWD/out/zz_RussianLoc_P.pak" "$PWD/srt_ru.srt"
python3 -I mkutoc.py out/zz_RussianLoc_P
```

Номера строк в `tr/*.ru*.tsv` привязаны к порядку строк в `en/Game.locres`. Если обновление игры его изменит, переводы придётся сопоставлять заново.

## Лицензии

Saira распространяется по SIL Open Font License 1.1 (`OFL.txt`), изменённые шрифты в сборке идут на тех же условиях. Глифы кириллицы взяты из Roboto (Apache License 2.0). Игра и её тексты принадлежат Octopus Panic, Inc.; проект с ними не связан.
