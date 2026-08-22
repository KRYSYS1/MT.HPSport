# KRYSYS.HPSport

Мод для **Tanki** (v1.44.0.0 и выше) — турнирное отображение HP команд и игроков.

## Возможности

- **Полосы HP в ушах** — HP-бары и числовые значения в строках панели игроков (синий — союзники, красный — враги)
- **Полосы общего HP команд** — непрозрачные полосы на основе нативного фраг-корреляционного бара (без прозрачности, присущей `GUI.Window`)
- **Сумма HP команд** — текстовые значения общего HP над полосами
- **Кастомные HP-плиты** — альтернативный верхний бар с текстурами DDS (опционально)
- **WGL-панель** — панель здоровья команд в стиле WGL (опционально)
- **Перекраска SWF** — `playersHealth.swf` и `TeamHealth.swf` перекрашиваются в турнирные цвета (синий/красный) при сборке и рантайме
- **Генерация DDS-текстур** — сплошные цветные DDS (союзники/враги/тёмная основа) создаются автоматически
- **Настройка цветов** — цвета союзников/врагов настраиваются через `config.json` или ModsSettingsAPI
- **Красящие стрелки превосходства** — опциональная тонировка стрелок превосходства в цвета команд
- **2 языка интерфейса**: Русский, English
- Работает без ModsSettingsAPI (fallback на `config.json`)

## Требования

- Tanki v1.44.0.0 (RU) или выше
- Python 2.7 (для сборки)
- [ModsSettingsAPI](https://github.com/izeberg/modssettingsapi/tree/master) v1.7.0 (опционально, но рекомендуется)

## Сборка

```powershell
.\build_hpsport.bat
```

или

```powershell
C:\Python27\python.exe build_hpsport.py
```

Скрипт компилирует `mod_HPSport.py` в `.pyc`, перекрашивает `playersHealth.swf` → `krysys_ears.swf` и `TeamHealth.swf` в турнирные цвета, генерирует DDS-текстуры и упаковывает всё в `.mtmod` (ZIP_STORED, без сжатия).

### Пути

По умолчанию скрипт использует:
- Игра: `E:\Games\Tanki`
- Версия: `1.44.0.0`

Переопределить через переменные окружения:

```powershell
$env:TANKI_DIR = "D:\Games\Tanki"
$env:TANKI_VERSION = "1.44.0.0"
.\build_hpsport.bat
```
### Скриншоты

<img width="1920" height="1080" alt="HPSport1" src="https://github.com/user-attachments/assets/943848bd-8cea-40a4-b25d-98b14de7771e" />

<img width="1920" height="1080" alt="HPSport2" src="https://github.com/user-attachments/assets/41d6546d-662d-4415-9d66-459a3032b448" />

<img width="1920" height="1080" alt="HPSport3" src="https://github.com/user-attachments/assets/79b30a6a-880d-4300-89c7-735a18cca8ef" />

### Структура исходников

```
mod_HPSport.py             # главный модуль (~2100 строк)
recolor_playersHealth.py   # перекраска playersHealth.swf (solids + bitmaps)
recolor_teamhealth.py      # перекраска TeamHealth.swf (ABC ints + strings + bitmaps)
build_hpsport.py           # сборка и деплой .mtmod
build_hpsport.bat          # обёртка запуска
swf/
  playersHealth.swf        # базовый SWF ушей (извлекается из игры)
  TeamHealth.swf           # SWF WGL-панели
config.example.json        # пример конфигурации
```

## Установка

Скопируйте `KRYSYS.HPSport_1.0.0.mtmod` в:

```
<...\Tanki>\mods\1.44.0.0\
```

При первом запуске мод создаст `config.json` со значениями по умолчанию:

```
<...\Tanki>\mods\configs\KRYSYS.HPSport\config.json
```

## Структура .mtmod

```
res/scripts/client/gui/mods/mod_HPSport.pyc
res/gui/flash/krysys_ears.swf
res/gui/flash/TeamHealth.swf
```

## Настройка

### config.json

Скопируйте `config.example.json` в `<...\Tanki>\mods\configs\KRYSYS.HPSport\config.json` и отредактируйте. Основные секции:

| Секция | Описание |
|--------|----------|
| `enable` | Глобальное включение/выключение мода |
| `nativebar` | Полосы общего HP команд на нативном фраг-баре (непрозрачные) |
| `ears` | HP-бары и числа в строках панели игроков |
| `top` | Текстовые суммы HP над полосами (GUI.Text) |
| `topbar` | Кастомные HP-плиты с DDS-текстурами (альтернатива nativebar) |
| `team` | WGL-панель здоровья команд (TeamHealth.swf) |

### ModsSettingsAPI

Откройте настройки игры → раздел модов → **HP Sport**:

- **Язык** — язык интерфейса мода
- **Включить мод** — глобальный переключатель
- **Цвет союзников** — цвет полос, ушей и стрелок превосходства
- **Цвет врагов** — цвет полос, ушей и стрелок превосходства
- **Красить стрелки превосходства** — тонировка стрелок в цвета команд
- **Полосы ХП в ушах** — включение HP-баров в панели игроков
- **Толщина полос** — толщина полос общего HP команд (px)
- **Ширина полос** — ширина полос общего HP команд (px)
- **Смещение полос союзников/врагов по X** — позиция полос
- **Отступы по Y** — ромбы, стрелки превосходства, счёт команд
- **Сбросить** — сброс всех настроек по умолчанию

## Технические детали

- Python 2.7 (встроенный в игру)
- UI Framework: Scaleform (CLIK) + Wulf
- **Уши**: `playersHealth.swf` перекрашивается в турнирные цвета (solids + bitmap hues), регистрируется как `PlayersHealthInjector`/`PlayersHealthUI` через `g_entitiesFactories.addSettings`
- **Рантайм-перекраска**: при входе в бой мод генерирует `krysys_ears_<hash>.swf` из base64-встроенного исходника, окрашенного по цветам из `config.json`; хеш зависит от цветов, файл пишется в `res_mods/<версия>/gui/flash/`
- **Fallback**: если рантайм-перекраска не удалась, грузится нативный `playersHealth.swf` (без перекраски)
- **Верхний бар**: нативные `allyTeamHealthBar`/`enemyTeamHealthBar` (непрозрачные Flash-объекты) рестайлятся через display-свойства; HP-суммы — `GUI.Text` (непрозрачные)
- **DDS-текстуры**: 4x4 сплошные DDS генерируются из base64-шаблона (white DDS, 192 байта) с заменой 16 BGRA-пикселей
- `settingsVersion` контролирует обновление шаблона в ModsSettingsAPI

## Автор

**KRYSYS**

## Лицензия

MIT
