# Sprite's paw — протез передней лапы для бигля

Правая передняя лапа ампутирована полностью, культи нет. Протез крепится к жилету на груди, моторов в нём нет.

> **Статус: v0.24, окончательная компьютерная модель. Не напечатана и не испытана. На собаку надевать нельзя.**

![v0.21](docs/media/v0.21/5_low_angle.png)

[Ролик: сверху v0.21, снизу v0.23: неудачное укладывание, удачное, ходьба](docs/media/v0.23/how_it_works.mp4)

| Что нужно | Где смотреть |
|---|---|
| Как устроена лапа, размеры, что купить | [docs/spec.md](docs/spec.md) |
| Почему сделано именно так | [docs/decisions.md](docs/decisions.md) |
| Исследования и источники | [docs/research.md](docs/research.md) |
| Оценка каждой версии | [bench/HISTORY.md](bench/HISTORY.md) |
| Материалы и прочность | [docs/materials.md](docs/materials.md) |
| Испытания на столе | [docs/bench-tests.md](docs/bench-tests.md) |
| Как приучать собаку, когда останавливаться | [docs/adaptation.md](docs/adaptation.md) |
| История версий и что показала проверка | [CHANGELOG.md](CHANGELOG.md) |

## Вернуться к прошлой версии
Готовые файлы каждой версии лежат архивом в [Releases](https://github.com/RafalskyKos/dog-paw/releases). Исходники: `git checkout v0.1`, обратно — `git checkout main`.

## Папки
`designs/` размеры каждой версии, из них строятся и детали, и симуляция · `cad/` детали и расчёт прочности · `sim3d/` объёмная симуляция собаки · `bench/` испытания и оценки · `.claude/skills/` порядок работы над версией · `sim/` старая плоская симуляция, только для истории · `blender/` сцена и ролик · `tools/` сборка и выпуск · `docs/` документы. Папка `out/` создаётся сборкой и в git не хранится.

## Собрать
```
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
tools/build.sh --video    # детали, проверки, симуляция, картинки, ролик; прошлая версия: DESIGN=v0.6 tools/build.sh
tools/release.sh v0.23 "что изменилось"
```
