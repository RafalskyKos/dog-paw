# Почему сделано так

1. **Качание от лопатки, а не от плечевого сустава.** У собак около двух третей шага передней лапы даёт лопатка. В v0.2 ось подняли до 320 мм, чтобы это повторить. **Отменено в v0.3, см. пункт 7.**
2. **Локоть уступает, а не запирается.** В v0.1 вес запирал локоть. В симуляции при опускании прямо вниз лапа давила в грудь с силой 7,4 веса собаки. Теперь локоть чуть позади линии нагрузки: резинка держит его на шаге, а при перегрузке он складывается. Цена решения: при резкой нагрузке лапа может подогнуться.
3. **Стопа под телом.** Предплечье наклонено внутрь на 30 мм. Момент, который крутит жилет, меньше примерно на 40% (3,4 против 6,0 Н·м при 60 Н).
4. **Без моторов.** Они добавляют вес, шум и поломки.
5. **Плечо не блокируем.** Идея v0.1 «сначала учиться с запертым плечом» отменена: давление на грудь при укладывании вырастает в несколько раз.
6. **Начинаем с короткой лапы и мягких резинок.** Сначала протез только касается земли, нагрузку добавляем постепенно.
7. **Крепление снизу, а не сбоку (v0.3).** Нагрузка идёт через нижний край груди в рёбра и грудину. Боковая пластина на мягком жилете работает как рычаг и отрывает его от тела, а высокий корпус тяжелее и мешает лежать на боку. Ось теперь на 256 мм, шаг даёт короткое качающееся звено.
8. **Ось не ниже 256 мм.** При 240 мм локоть оказывается ниже груди: лёжа собака опиралась бы на него половиной веса. При 256 мм остаётся 2%.

## Сравнение креплений
Каждый вариант настроен отдельно (540 проб), затем проверен на 60 вариантах с ошибками сборки (`sim/archive_v0.3/compare_mounts.py`). Это сравнение принципов, а не чужих изделий: настоящие размеры и пружины других протезов нам неизвестны.

| | Высоко сбоку | Низко, только локоть | Низко + качающееся звено |
|---|---|---|---|
| Средняя опора за шаг | 8% веса | 34% веса | 14% веса |
| Держит на шаге | 46 из 60 | 60 из 60 | 60 из 60 |
| Пик давления, если лёг прямо вниз | 0,7 веса | 4,8 веса | 0,9 веса |
| Мягко складывается с ошибками сборки | 60 из 60 | 0 из 60 | 20 из 60 |

Вывод: низкое крепление с качающимся звеном — компромисс. Оно держит лучше бокового, но мягкость при укладывании зависит от точной настройки.

## Решения v0.4–v0.9
- **Один файл размеров для деталей и симуляции.** Раньше они расходились, и ошибки не были видны.
- **Глубокий сгиб локтя (110°).** Если локоть упирается раньше, лапа под опускающейся собакой становится распоркой.
- **Стопа-пружина зигзагом.** Прежняя печатная стопа по расчёту в 9 раз жёстче, чем было заложено в симуляции (372 против 40 Н/мм). Новая — около 9 Н/мм.
- **Стопа на 14 мм впереди оси.** Когда собака ложится, лапа уезжает вперёд, а не встаёт колом. Пробовали 0–24 мм: дальше 14 мм распоров почти не меньше, но локоть чаще подгибается на шаге.
- **Резинка выноса снаружи пластин.** Внутренний штифт не давал локтю сложиться полностью. Выемка в предплечье под него снижала запас прочности до 0,3, от неё отказались.
- **Сплошное предплечье с широкой задней полкой.** Расчёт по настоящим сечениям показал запас около 1,0 вместо 1,6. Стало 1,5.
- **Жилет снизу и слева, окно в подкладке справа.** Нагрузка идёт в низ груди и рёбра, область шва не нагружена.

## Проверено после v0.13
- **Почему собака падает, когда ложится.** Если лапа стоит почти отвесно, резинка выноса и трение о пол держат её столбом. Она принимает около 0,65 веса, здоровая передняя лапа теряет опору, собака валится влево. Если лапа заранее чуть впереди, она складывается нормально. Сила резинки локтя на это не влияет.
- **Локоть с замком — отклонён.** Стоя и на шаге локоть и так 97% времени под нагрузкой лежит на упоре. Замок ничего не добавит, а складываться помешает.
- **Скользкая подошва — отклонена.** При трении 0,5 собака ложится без падений, но на ходьбе балл падает с 72 до 61.
- **Тугая резинка выноса — отклонена.** Ложится лучше, стоя поддерживает хуже.
- **Резиновый тормоз в плече — отклонён.** Выброс ноги меньше, общей пользы нет.
- **Пружина плеча со средним положением вместо резинки — сама по себе не помогла.** Протез несёт около 0,1 веса вместо 0,23, здоровая лапа нагружена сильнее.
- **Шагать по очереди лучше, чем приземляться вместе.** Пик на здоровой передней лапе около 0,9 веса против 1,25–1,37. Это наблюдение из симуляции; пригодится при обучении живой собаки, но сначала его должен оценить реабилитолог.

## Дуга и шар в плече (идея владельца собаки, 2026-12-24)
Живая лапа идёт по дуге, а протез качается в одной плоскости. Проверены ось, повёрнутая на 12°, и шар в резиновой втулке. Быстрая проба: 72 укладывания на вариант, ходьба с готовыми походками.

| | Боковая сила, доля веса | Неудач при укладывании из 72 |
|---|---|---|
| v0.14 | 0,17 | 7 |
| v0.14, вынос дугой наружу | 0,15 | 26 |
| v0.14, шар в жёсткой резине | 0,10 | 13 |
| Резинка локтя закреплена на неподвижной части (вариант T1) | 0,16 | 2 |
| T1 + шар | 0,12 | 7 |
| T1 + дуга наружу | 0,19 | 16 |

- **Дуга отклонена:** при выносе наружу собака часто падает, когда ложится; при выносе внутрь тяжелее идти.
- **Шар остаётся кандидатом:** боковая сила меньше, но падений больше, чем у той же лапы без шара.
- **Поправка:** строки с T1 посчитаны до того, как испытание начало проверять, разложилась ли лапа. Они недействительны, шар нужно проверить заново на v0.17.
- **Новое крепление резинки локтя — основной кандидат.** Во втором независимом поиске нашлась похожая лапа (T0), но у неё 12 неудач из 72: короткая проба из 6 укладываний это не показала.

## v0.16: неподвижный рычаг для резинки локтя
- Резинка локтя держится за алюминиевый рычаг 4 мм на неподвижной оси плеча. Ось 10 мм с двумя лысками закреплена в креплении к жилету, подшипники 10×19×5 стоят в вилке.
- Пластиковый рычаг на оси 8 мм отклонён: резинка скручивает ось моментом до 4,4 Н·м. Ограничение хода назад снизило его до 2,7 Н·м.
- Резинка идёт между вилкой и рычагом. Если вынести её наружу, штифт у груди удлиняется и упирается в жилет.
- **Найдена ошибка всех прошлых версий с упором 72°, включая v0.13:** при сильно отведённой назад ноге металлический штифт резинки касается жилета. В 72 укладываниях лапа не уходила назад дальше 40°, поэтому упор теперь 38°. Проверка добавлена в `cad/leg.py`.

**v0.16 отклонена, хотя набрала 77,6 балла.** Сложившись глубже 70–80°, лапа переходила мёртвую точку: резинка начинала держать её сложенной. В 57 случаях из 68 собака вставала, а лапа оставалась у морды. Балл за укладывание был высоким как раз потому, что лапа не мешала лежать. Испытание проверяло, встала ли собака, но не проверяло лапу. Нашлось при просмотре ролика.
- Теперь подъём засчитывается, только если лапа разложилась. Прошлые версии раскладываются всегда, их баллы не изменились.
- v0.17: локоть складывается не глубже 67°, до мёртвой точки. Упор — поперечина в вилке с резиновой накладкой 1,5 мм. На чертежах прошлых версий такого упора не было вовсе, он существовал только в симуляции.
- С тугими шарнирами (трение 0,25 Н·м) v0.17 ложится не лучше v0.13: 6–7 неудач из 72 против 6. Без трения 2–3 против 6.
- **v0.17 принята:** 78,3 балла против 71,7.

## Шар в плече, повторная проверка на v0.17
72 укладывания на вариант, ходьба с готовыми походками. Жёсткость — момент в Н·м на радиан наклона вбок / поворота.

| Вариант | Неудач из 72 | Боковая сила, доля веса |
|---|---|---|
| без шара | 3 | 0,16 |
| 2/1 | 23 | 0,08 |
| 5/2 | 22 | 0,10 |
| 10/4 | 23 | 0,11 |
| 20/8 | 14 | 0,11 |
| 40/16 | 10 | 0,10 |
| 80/30 | 5 | 0,12 |
| 160/60 | 7 | 0,13 |
| 300/120 | 2 | 0,13 |
| только наклон вбок, 80 | 9 | 0,12 |
| только поворот, 30 | 2 | 0,16 |

- **Мягкий шар отклонён:** собака чаще падает, когда ложится.
- **Поворот лапы вокруг своей оси ничего не даёт.** Боковую силу снижает только податливость вбок.
- **Очень жёсткий вариант (300) безвреден,** боковая сила ниже примерно на 20%. При такой жёсткости лапа отклоняется примерно на 1°. Напечатанные детали и жилет, вероятно, и сами гнутся не меньше (это оценка, на детали не измерено), поэтому отдельный шарнир не нужен. Измерить податливость вбок на первой напечатанной лапе.
- Разница в 2–4 неудачи из 72 — в пределах случайности.

## После v0.17: подгиб локтя и запас раскладывания
Быстрая проба: 72 укладывания на вариант и ходьба с готовыми походками. «Туго» — трение 0,25 Н·м в обоих шарнирах.

| Вариант | Подгиб на шаге | Неудач из 72 | Туго |
|---|---|---|---|
| v0.17: резинка 66 Н, локоть на 22 мм позади оси плеча | 6,0° | 3 | 6 |
| 80 Н, 24 мм | 3,1° | 1 | 2 |
| 85 Н, 25 мм | 3,1° | 1 | 2 |
| 85 Н, 27 мм | 4,4° | 1 | 2 |
| 95 Н, 22 мм | 7,5° | 0 | 5 |

- **Направление верное:** резинка туже и локоть немного дальше назад. Разница 1–3 неудачи сама по себе случайна, но все варианты с обоими изменениями дали 1–2, а с тугими шарнирами 2–3.
- **Риск:** чем дальше локоть назад, тем раньше мёртвая точка. При сгибе 67° и отвесной вилке момент раскладывания у v0.17 около нуля, у варианта 85 Н / 25 мм уже −0,11 Н·м.
- **Рычаг, повёрнутый назад, отклонён.** По геометрии он даёт запас раскладывания и меньше скручивает ось. В симуляции неудач 13 из 72 при повороте на 35°, 27–36 при 50°, 52–53 при 65° (сейчас 22°). Сильная резинка в сложенном положении не даёт собаке лечь.

**v0.18 отклонена** (резинка 80 Н, локоть на 24 мм позади оси, упор 63°): 76,7 ± 0,3 балла против 78,3 ± 0,5 у v0.17, шесть собак.
- Подгиб локтя на шаге 12° вместо 14–16°: улучшение есть, но меньше, чем обещала быстрая проба.
- Лёжа протез сильнее давит на грудь: с упором 63° лапа складывается не до конца. Балл за укладывание 75 вместо 92.
- Расход сил тоже хуже: 43 балла против 51. Падений столько же, 3 и 3.
- **Урок:** проба `lie_sweep.py` печатает нагрузку лёжа (`rest`), она выросла с 0,057 до 0,08. Смотреть на неё надо до полных испытаний, а не только на число неудач.
- Правки на 1–3 мм вокруг v0.17 больше не дают роста. Дальше искать всей конструкцией сразу или новым принципом.

## Большой перебор вокруг схемы v0.17: победителя нет
1000 случайных лап той же схемы, затем два поиска, где лапа и походка подбираются вместе. Четыре финалиста (по два от каждого поиска) и v0.17 сравнены на новых сценах, шесть собак, все учились ходить заново.

| Лапа | Балл быстрой пробы | Разница с v0.17 | Неудач лёжа из 72 | То же, тугие шарниры |
|---|---|---|---|---|
| v0.17 | 76,1 | | 2 | 10 |
| резинка на оси плеча, 1 | 75,8 | −0,3 ± 0,8 | 14 | 17 |
| резинка на оси плеча, 2 | 77,3 | +1,2 ± 0,5 | 21 | 21 |
| короткий высокий рычаг, 1 | 74,4 | −1,7 ± 1,2 | 3 | 5 |
| короткий высокий рычаг, 2 | 73,4 | −2,7 ± 0,7 | 3 | 4 |

- **Все четыре отклонены.** Второй вариант выигрывает общий балл за счёт стояния, но с ним собака не может нормально лечь или встать почти в каждом третьем случае.
- **Короткий высокий рычаг лучше переносит тугие шарниры** (4–5 неудач против 10), но хуже держит стоящую собаку.
- **Разгрузка (57–58) и расход сил (35–40) почти не зависят от настройки лапы.** Дальше искать, что их ограничивает: `bench/fresh.py` с поочерёдным снятием отдельных потерь.
- **Урок:** шести укладываний в поиске мало. Он ставил ноль неудач лапам, у которых их 14–21 из 72.

## Что ограничивает собаку с v0.17
Пять собак, каждая учится заново; за раз меняется одно свойство, часть вариантов заведомо неосуществима. Разница с v0.17, баллы быстрой пробы.

| Что изменено | Общий балл | Разгрузка | Расход сил | Неудач лёжа из 60 (туго) |
|---|---|---|---|---|
| ничего (v0.17) | 75,9 | 60 | 39 | 3 (7) |
| лапа вдвое легче | +1,2 ± 1,0 | −12,0 ± 0,7 | +34,7 ± 0,9 | 3 (3) |
| жилет на 60% легче | +0,7 ± 0,5 | +1,0 ± 0,3 | +2,3 ± 0,2 | 1 (4) |
| жилет держит втрое жёстче | −3,1 ± 0,4 | −6,7 ± 0,6 | −5,9 ± 0,3 | 2 (2) |
| жилет держит в 2,5 раза мягче | −0,9 ± 1,6 | −12,6 ± 1,8 | +8,5 ± 1,9 | 5 (9) |
| стопа почти без потерь | −0,1 ± 0,5 | 0 | 0 | 3 (8) |
| подошва цепче в 1,5 раза | −2,1 ± 1,5 | −4,5 ± 1,5 | −1,7 ± 0,5 | 21 (19) |
| стопа на 15 мм дальше вбок | −0,6 ± 0,6 | −1,0 ± 0,3 | −2,8 ± 0,6 | 7 (19) |
| переноска лапы вперёд как у «резинки на оси» | −0,1 ± 0,7 | +2,4 ± 0,4 | +2,0 ± 0,5 | 4 (4) |

- **Самый сильный рычаг — вес самой лапы, а не жилета.** Расход сил падает резко, но разгрузка хуже: собака, похоже, переходит на другую походку. Общий выигрыш не доказан.
- **Не помогают:** более жёсткий жилет, стопа без потерь.
- **Слишком цепкая подошва вредна:** собака не может лечь в каждом третьем случае. Это требование к материалу подошвы.
- **Оговорка:** всё посчитано с походкой, где задние лапы идут почти вместе. После исправления ходьбы повторить строки про вес и жилет.

## Почему задние лапы идут вместе: виноват протез, а не модель
Проверка `sim3d/gait_check.py`: собака учится по тем же правилам, но может выбрать любой порядок лап.

| Собака | Задние лапы врозь, доля шага | Подскок корпуса | Усилие (меньше — лучше) |
|---|---|---|---|
| здоровая, свободный выбор | 0,49 | 4–6 мм | 2,2 |
| без протеза, свободный выбор | 0,23–0,46 | 20–31 мм | 4,2 |
| v0.17, свободный выбор | 0,11–0,27 | 30–36 мм | 3,7–4,0 |
| v0.17, шаг по очереди принудительно | 0,40–0,48 | 35–42 мм | 4,6 и 6,8 (одно падение) |

- **Контроль пройден:** здоровая собака сама выбирает обычный шаг, задние лапы строго по очереди.
- ~~С v0.17 обычный шаг для собаки тяжелее подскоков.~~ **Опровергнуто следующей проверкой:** собака просто недоучилась.

## «Идеальная» лапа, которая не задевает пол: не помогла
Усилие в пяти условиях, два запуска; здоровая собака 2,2.

| Лапа | Свободный выбор | Шаг по очереди |
|---|---|---|
| v0.17 | 3,80 и 3,34 | 3,34 и 3,42 |
| не задевает пол при переносе | 3,76 и 4,51 | 3,69 и 4,27 |
| вдвое легче | 3,77 и 3,72 | 3,82 и 3,77 |
| оба свойства | 3,23 и 3,40 | 5,99 и 5,64 (падения) |

- **v0.17 позволяет идти почти по очереди** (сдвиг 0,40, подскок 23 мм) с тем же усилием, что и прыжками. Раньше собака до этого шага не доучивалась: все готовые походки начинались с прыжков.
- **Гипотеза про перенос лапы не подтвердилась.** Локоть, который сгибается при переносе, не делаем.
- **Выигрыш от лёгкой лапы здесь тоже не виден.** Прежний вывод «вес лапы важнее всего» не подтверждён.
- **Главное:** разброс между запусками 0,4–0,8 больше различий между лапами. Сначала надёжное обучение (`learn_wide` в `sim3d/adapt.py`, проверка `sim3d/learn_check.py`), потом сравнение лап.

## Надёжное обучение ходьбе и честная разница v0.17 и v0.13
Долгое обучение (четыре вида походки, 24 шага поиска), проверка в четырёх условиях, где собака не тренировалась. Усилие, меньше — лучше; ± ошибка среднего.

| Лапа | Собак | Усилие | Подскок, мм |
|---|---|---|---|
| без протеза | 2 | 4,03 | 23–33 |
| v0.13 | 6 | 3,77 ± 0,07 | 27–66 |
| v0.17 | 6 | 3,46 ± 0,05 | 15–42 |

Подскок для лап — по трём собакам второй партии, все условия. У здоровой собаки усилие 2,2, но в других условиях, сравнение приблизительное.

- **v0.17 лучше v0.13 и в ходьбе:** разница 0,31 ± 0,09, больше трёх ошибок. При старом коротком обучении получалось 0,65: оно занижало v0.13.
- **Разброс между собаками 0,12–0,18.** Чтобы увидеть разницу 0,2, нужно не меньше шести собак на лапу.
- **Для v0.17 долгое обучение не лучше старого** (3,35 на трёх собаках). Старое начинало с походок, подобранных под похожие лапы. Долгое берём потому, что оно ровнее относится к разным лапам.
- **Задние лапы вместе у пяти собак из шести с v0.17 и у всех с v0.13** (сдвиг 0,01–0,12). Обычный шаг возможен, но не выгоднее прыжков.

## Разные темпы: на рыси v0.17 пока не помогает
Усилие, меньше — лучше. Лучшая из двух собак, поиск ещё не сошёлся, поэтому числа предварительные.

| Темп | Здоровая | Без протеза | v0.17 |
|---|---|---|---|
| спокойный шаг, 0,45 м/с | 1,50 | 3,65 | 3,10 |
| обычный шаг, 0,9 м/с | 2,78 | 4,62 | 4,07 |
| рысь, 1,5 м/с | 3,95 | 5,69 | 6,52 |
| бег, 2,2 м/с | 5,39 | 7,90 | 7,89 |

- **Контроль пройден на всех темпах.** Здоровая собака сама выбрала шаг по очереди (0,45 и 0,9 м/с), диагональную рысь с фазой полёта (1,5) и подобие галопа (2,2).
- **Протез помогает на шаге, на рыси, похоже, мешает,** на беге ничего не даёт. На рыси собака с ним мелко семенит (0,22 с на шаг, граница поиска): живые собаки такого размера так не умеют, граница поднята до 0,28 с.
- Дальше: что мешает на рыси — вес лапы, передний упор плеча, сила переноски, касание пола при переносе.

## Почему v0.17 мешает на рыси
Рысь 1,5 м/с, шаг 0,9 м/с, по три собаки на вариант, 20 шагов поиска. Усилие в условиях, где собака училась; ± ошибка среднего.

| Вариант | Шаг | Рысь |
|---|---|---|
| без протеза | 4,58 ± 0,08 | 5,61 ± 0,06 |
| v0.17 | 4,34 ± 0,31 | 6,17 ± 0,22 |
| вдвое легче | 3,94 ± 0,09 | 5,84 ± 0,32 |
| не касается пола при переносе | 4,36 ± 0,19 | 7,03 ± 0,26 |
| дальше вперёд (упор −28°) | 4,30 ± 0,14 | 5,95 ± 0,14 |
| сильнее пружина плеча | 4,56 ± 0,11 | 5,98 ± 0,37 |
| плечо как у A1 | 4,66 ± 0,13 | 6,28 ± 0,21 |

- **На рыси v0.17 тяжелее, чем без протеза:** на 0,56 ± 0,22. Две трети этой разницы (около 0,4) — наш штраф за лапу, которая не отрывается от пола; остальное — раскачка.
- **Собака не шагает протезом, а волочит его.** У двух собак из трёх с v0.17 стопа на полу всё время, плечо стоит у заднего упора.
- **Прежнее объяснение «лапа не успевает вперёд» не подтвердилось.** Если стопа не цепляет пол, лапа доходит до переднего упора, но собаке становится ещё тяжелее (+0,86 ± 0,34): толчки пассивной лапы раскачивают корпус.
- **Ни одно изменение не доказано:** отличия от v0.17 в пределах двух ошибок. Половинный вес лучше на обоих темпах, но это надо проверить на большем числе собак.
- **Без протеза рысь менее надёжна:** в новых условиях одна собака из трёх упала в двух пробах из трёх, с v0.17 падений нет.
- Дальше: поджатая лапа, которая на быстром ходу не касается пола, и половинный вес, вместе по шесть собак на v0.17 и на вариант без протеза.

## Ошибка счёта: собака опиралась на локоть, а мы этого не видели
Поджатая лапа дала рысь легче, чем без протеза, — лишний груз не может помогать, поэтому результат проверен отдельно (`sim3d/tuck_check.py`, `sim3d/other_check.py`).

- **Что было не так.** «Поджатая» под 36° стопа проходила сквозь пол, и собака опиралась на предплечье протеза (18–40% веса). На быстром ходу она иногда опиралась и на собственный локоть (до 20%). Эта нагрузка нигде не учитывалась.
- **Что испорчено:** опыт с поджатой лапой целиком; весь бег; рысь у двух собак из восьми без протеза; слабее — «вдвое легче» и «не касается пола» на рыси.
- **Что в силе:** вся ходьба. Проверены 144 найденные походки: на шаге, у v0.13 и v0.17 на 0,6 м/с и на походках, по которым ставятся баллы, скрытой опоры нет.
- **Исправлено:** нагрузка на любую другую часть измеряется и сильно ухудшает оценку. Проверка: сумма всех опор равна весу.

Пересчёт по шести собакам, без нечестных прогонов (у собаки без протеза на рыси осталось четыре). Условия, где собака училась:

| | Шаг 0,9 м/с | Рысь 1,5 м/с |
|---|---|---|
| без протеза | 4,61 ± 0,04 | 5,79 ± 0,23 |
| v0.17 | 4,16 ± 0,16 | 6,14 ± 0,14 |
| вдвое легче | 3,97 ± 0,07 | 5,76 ± 0,16 (часть собак опиралась на локоть) |

- **Шаг:** v0.17 легче, чем без протеза, на 0,45 ± 0,17.
- **Рысь:** вред v0.17 больше не доказан: 0,35 ± 0,27. Прежние «0,56 ± 0,22» взяты назад.
- Рысь повторяется с исправленным счётом. Поджатая лапа проверяется честно: под 75°, где стопа почти не достаёт до пола.

## Рысь с исправленным счётом: лапа для бега не нужна, лапа для шага нужна
По четыре собаки, 1,5 м/с, 20 шагов поиска, те же правила для всех. Падений нет.

| | Где училась | В новых условиях |
|---|---|---|
| без протеза | 5,61 ± 0,05 | 5,95 ± 0,08 |
| v0.17 | 6,06 ± 0,24 | 6,27 ± 0,06 |
| вдвое легче | 6,33 ± 0,31 | 6,90 ± 0,52 |
| поджата под 75° | 6,08 ± 0,17 | 6,23 ± 0,18 |

- **v0.17 на рыси немного хуже, чем без протеза:** 0,32 ± 0,10 в новых условиях. Почти вся разница (0,4) — наш штраф за волочение стопы; без него они равны.
- **Фиксатор для бега не делаем:** поджатая лапа не лучше v0.17, а деталь сложная.
- **Малый вес на рыси не помог.** Проверяем его там, где он может помочь, — на шаге.
- **Решение:** лапа делается для шага, стояния и вставания. Рысь остаётся проверкой «не навредить». Волочение на рыси важно для износа подошвы и суставов.

## Вес лапы на шаге: облегчение доказано полезно
Обычный шаг 0,9 м/с, все прогоны с одинаковыми правилами, условия, где собака училась; ± ошибка среднего.

| | Собак | Усилие | Легче v0.17 на |
|---|---|---|---|
| v0.17 (качается 283 г) | 14 | 4,22 ± 0,08 | |
| вся лапа вдвое легче | 14 | 3,92 ± 0,05 | 0,31 ± 0,10 — доказано |
| вдвое легче только стопа | 8 | 4,06 ± 0,06 | 0,16 ± 0,10 — не доказано |

- С v0.17 четыре собаки из 14 волочат протез вместо шага; с облегчёнными лапами — ни одна из 22.
- Половинный вес — вопрос модели, а не готовая деталь. Настоящая цель: снять сколько можно, сохранив упругость и запас прочности.
- **Дальше:** лёгкая форма стопы (`cad/foot_shape.py`). У неё 127 г из 283, она дальше всех от плеча, а 13,8 мм пластика по бокам гнезда ничего не несут. Затем предплечье (104 г).

## Lighter foot and forearm (candidate v0.19, not accepted yet)
Weights of solid parts from the drawing, strength from the 3D check under the loads recorded for v0.17.
- Foot 127 → 93 g at the same width (44 mm) and the same spring (13.9 against 14.1 N/mm): thinner zig-zag plus sloped pockets beside the socket, where the plastic carried nothing. Narrowing to 32 mm would save almost nothing more, so the grip width stays.
- Forearm, window along the middle: 104 → 85 g, but safety fell from 4.6 to 1.9 (single load) and from 2.5 to 1.5 (a million steps). Rejected.
- Forearm, walls about 3.6 mm (4.9 mm at the sides) and sparse filling, rear flange 11 instead of 14 mm: 104 → 84 g, safety 3.2 and 2.1. Chosen. The filling is drawn as an empty core, a little smaller to pay for its weight, and is not counted as strength; `out/parts/v0.19/print/forearm.stl` is the outline for the slicer.
- Rule for accepting: walking easier than with v0.17 by more than two errors, trot not worse, no more falls, no weaker parts.

### v0.19, first walking test and the plan for the second (written before running it)
Walk .9 m/s, 12 dogs per leg: practised 4.13 ± .07 (v0.17) and 3.97 ± .08 (v0.19), difference .16 ± .11; unseen 4.19 and 4.05, difference .14 ± .14. No falls. **Not proven.** Dogs that drag the leg: 4 of 12 and 3 of 12, so the earlier impression that a light leg is never dragged was luck.
Adding dogs until the result pleases would be cheating. One more precise test instead (`sim3d/paired.py`): all 24 gaits found above are practised further with both legs, same start and random numbers, so the luck of the gait cancels. Decided in advance: the "easier to walk" claim needs more than two errors for the unseen conditions of this test; whatever it shows, it is not repeated for the same purpose.

### v0.19, second walking test: not easier. Not accepted
24 gaits practised further with both legs in pairs. Practised conditions: v0.19 easier by .037 ± .031 (1.2 errors); unseen: harder by .19 ± .31 (falls weigh 20, so this is mostly falls). Falls 1 and 3 of 120, too few to tell apart. Dogs that drag the leg: 7 and 7 of 24.
- The .16 of the first test was mostly luck of the gait. A fifth less weight in the moving parts does not make walking measurably easier in this simulation. v0.17 stays the current version; the lighter foot and forearm stay in the drawing as options.
- The earlier "half the weight helps by .31" came from the unpaired method and also halved the vest; it should not be quoted as an expected gain until repeated in pairs.
- `sim3d/paired.py` is from now on the way to compare two legs.
- Next question: 7 of 24 dogs hold the leg against the rear stop and drag it all the time. Does a stronger forward swing band prevent it, and what does it cost the others?
Plan, written before the run: forward swing band of v0.17 made 1.5 and 2.2 times stronger (pull and stiffness together), started from 7 gaits that drag the leg and 7 that do not. The stronger band is worth a design change only if at most 2 of the 7 dragging dogs still drag, and the dogs that did swing do not get worse by more than two errors and do not start dragging.
Result: rejected on both counts. Dragging dogs that still drag: 4 of 7 with either stronger band (6 of 7 with the present one). Dogs that swung the leg got worse: .11 ± .05 and .13 ± .06, about 2.2 errors each. Falls 1, 3, 0 of 70. The present band stays.
Why the dogs drag: in the 24-dog walking test dragging dogs score about .3 worse, but nearly all of that is our own penalty for a leg that never leaves the floor. On a flat floor dragging costs the dog itself almost nothing, so nothing teaches it not to. A real floor has thresholds and roots. Next check: the same gaits over small steps.
Result of the plank check (`sim3d/step_check.py`, v0.17, 3 speeds per dog). Falls: dragging dogs 0 of 21, 0 of 21, 1 of 21 at 0, 10, 20 mm; swinging dogs 0, 0, 4 of 51. **Dragging does not make falls more frequent here.** At 10 mm the two groups look alike. At 20 mm dragging dogs rock more (30 against 20 degrees), keep less speed (.81 against .89) and load the prosthesis harder (1.06 against .79 body weight); 7 dogs, no error estimate yet, so an indication only.
Plan, written before the run: the same 7 dragging and 7 swinging dogs practise 8 rounds with v0.17 on the usual floor plus a 15 mm plank. On the flat floor alone 6 of 7 kept dragging. If at most 2 of 7 still drag, planks go into the learning of the next benchmark; otherwise dragging has to be solved in the leg.
Result: practice over a plank does not cure dragging, 6 of 7 still drag (6 of 7 without the plank), no falls in 70. So planks are not a cure through learning, and the leg itself has to change.
What the dragging dogs share: the shoulder of the prosthesis rests on its rear stop (38 degrees) nearly half of the time or more and the foot is on the floor all the time. The leg works as a trailing strut: load pushes it further back, the stop holds it, nothing lets it come forward.
Plan, written before the run: v0.17 with the rear stop at 26 and at 52 degrees, and 7 mm shorter; same 14 starts, 8 rounds, flat floor. Passing: at most 2 of 7 still drag, and the swinging dogs are not worse by more than two errors. Three changes are tried at once, so a pass is only a candidate and must be confirmed with new dogs.
Result: **no change of the stop or the length cures dragging, and the counter was wrong.** The counter asked how long the leg rests on its rear stop. With the stop at 52 degrees it said 0 of 7, but the same 6 dogs kept the foot on the floor for the whole stride at 31-50 degrees, just short of the stop. Counted honestly (foot on the floor more than 90 % of the time), of the 7 dragging starts still drag: 6 with v0.17, 6 with either stronger swing band (4 was reported above), 6 after plank practice, 6 with the stop at 26, 6 at 52, 5 with a leg 7 mm shorter. The band, the stop and the length stay as they are.
**Cost that was missing.** A leg that never leaves the floor brakes the dog with .133 ± .034 body weight on average (55 gaits); a leg that swings, .056 ± .014 (57 gaits). The sound legs must push that much harder, and the effort did not count it: energy came out equal, 1.59 and 1.58. Now counted (`braking` in `sim3d/adapt.py`): .6 x 4.7 x mean braking force, about .37 against .16.
- Scale from Gottschall and Kram 2003 (J Appl Physiol 94:1766): a horizontal pull of 10 % body weight cuts the net cost of walking to 53 % in people. Not measured in dogs. Cost of transport 10.7 M^-.32 J/kg/m (Taylor 1982, as cited by later work) with a muscle efficiency of .25 would give 8.5 instead of 4.7; the lower value is used.
- All earlier effort numbers are without this term and must not be compared with new ones. Benchmark v5 is closed; the next one must be scored again for every design.
Plan, written before the run: 12 new dogs learn with v0.17 from the same starts as before (4 of 12 dragged). If at most 1 drags, dragging was mostly a fault of the simulation; otherwise lower braking and lifting the foot become the target of the next leg.
Result: with braking counted 1 of 12 new dogs drags the leg (4 of 12 before, same starts), no falls in 36. By the rule above dragging was mostly a fault of the simulation. Twelve dogs are few: 4 and 1 could still differ by chance, so the share is watched in every later test. Two more dogs keep the foot down 70 % of the time.
**The leg itself looks weaker now.** v0.17 at .9 m/s: 4.46 ± .07 in unseen conditions. Dogs without a prosthesis scored 4.61 ± .04 earlier (no prosthesis, so braking does not change them, but other starts and fewer dogs). The gain would fall from about .4 to about .15, on the edge of proof.
Plan, written before the run: 12 dogs without a prosthesis from the same starts at .9 m/s; then 12 without and 12 with v0.17 at a calm .45 m/s. The leg "helps" at a pace only if the difference is more than two errors.
Result: **the leg helps at both paces, proven with braking counted.** 12 dogs each, same starts, no falls in 36 runs per group. Unseen conditions / practised:
- calm .45 m/s: none 3.87 ± .06 / 3.78 ± .04, v0.17 3.21 ± .04 / 3.14 ± .04. Easier by .66 ± .07. Peak load on the only sound front leg 1.51 → .87 body weight. No dog drags the leg.
- walk .9 m/s: none 4.83 ± .06 / 4.57 ± .03, v0.17 4.46 ± .07 / 4.31 ± .07. Easier by .37 ± .09. Peak load on the sound front leg 1.55 → 1.20.
The older 4.61 for "none" came from fewer dogs with other starts; the worry above came from comparing across runs. Compare only within the same starts.
Next: v0.13 and v0.19 from the same starts at both paces, so that every main version has a number under the new rules.
### Main versions under the new rules
12 dogs each, same starts, unseen conditions, no falls in 36 runs per group (lower is better):
| | none | v0.13 | v0.17 | v0.19 |
|---|---|---|---|---|
| calm .45 m/s | 3.87 ± .06 | 3.58 ± .06 | **3.21 ± .04** | 3.28 ± .05 |
| walk .9 m/s | 4.83 ± .06 | 4.49 ± .10 | 4.46 ± .07 | 4.59 ± .23 |
- v0.17 beats v0.13 at the calm walk by .37 ± .07; at the ordinary walk they are equal.
- v0.19 equals v0.17 at both paces (practised: 3.09 against 3.14 and 4.19 against 4.31, within errors) and is 54 g lighter with less spare strength. **v0.17 stays the base**, v0.19 stays the light option.
- Dogs that never lift the leg at .9 m/s: v0.13 0, v0.17 1, v0.19 2 of 12; at the calm walk none with v0.17 and v0.19, and 2 of 12 above 90 % with v0.13.
Next: a natural walk. With v0.17 at the calm walk the hind paws land .17 of a stride apart (.5 = in turn, as a sound dog), without a prosthesis .38. Plan, written before the run: 12 dogs with v0.17 at the calm walk, hind paws held to stepping in turn (`-turn 1`), same starts. If it costs less than two errors more, the habit is a matter of learning and training; if more, the terms that grow show what in the leg has to change.
Result: stepping in turn with v0.17 costs the dog .23 ± .09 more (3.44 ± .09 against 3.21 ± .04), 2.5 errors, no falls in 36. By the rule above the leg has to change. What grows: peak load on the sound front leg .87 → 1.25 body weight (.38 ± .08), the body moves up and down 21 → 31 mm, rocking a little. What falls: load on the hind legs. The elbow of the prosthesis folds 6 → 20 degrees on average over the stride. Still easier than no prosthesis with free choice (3.87).
Guess: when the hind paws step in turn the prosthesis has to hold the body alone for a moment; its elbow gives way, the body sinks and lands on the sound front leg.
Plan, written before the run: from the 12 gaits found in turn, v0.17 against an elbow band 1.3 and 1.6 times stronger, in pairs, hind paws in turn, calm walk, 8 rounds. The guess holds if a stronger band makes it easier by more than two errors in unseen conditions. Then it still has to pass free walking, lying down and the skin load, because this elbow is also what lets the dog crouch.
Result: the guess is wrong. 12 pairs, hind paws in turn, calm walk, unseen conditions: band x1.3 easier by −.014 ± .045 (no difference), band x1.6 harder by .127 ± .042 (3 errors). No falls in 60 each, nobody drags. The stronger band does fold less (20 → 13 degrees) but the peak on the sound front leg stays 1.19 and the body still moves 27–31 mm. The elbow band stays as in v0.17.
Correction: "the leg has to change" was said too early, a control was missing. It is not known what stepping in turn costs a dog without a prosthesis. Plan, written before the run: 12 dogs without a prosthesis, calm walk, hind paws in turn, same starts, against the free ones (3.87 ± .06). If it costs them as much as with v0.17 (.23 ± .09) or more, the price belongs to walking on a missing leg and not to this prosthesis; if clearly less (more than two errors), the prosthesis is to blame and the search in the leg goes on.
Result of the control: without a prosthesis stepping in turn costs .21 ± .08 (4.08 ± .05 against 3.87 ± .06), with v0.17 .23 ± .09: the same. By the rule above the price is not specific to this prosthesis, and the leg is not changed for it. In turn v0.17 is still easier than nothing by .64 ± .10. Limits of this answer: without a prosthesis the free dogs already stepped .37 of a stride apart and were moved only to about .41, with v0.17 from .16 to .42; and the price is paid differently (with v0.17 it is the peak on the sound front leg, .87 → 1.25). So "the same price" is an observation, not proof that the leg plays no part.
Next: the foot scuffs the floor on its way forward. Plan, written before the run: upper bound first. v0.17 against the same leg with an ideal foot that never touches the floor on its way forward, in pairs, 12 gaits learned with v0.17, free gait, calm and ordinary walk, 8 rounds. If the ideal foot is not easier by more than two errors at either pace, no lifting mechanism is worth its weight and scuffing is closed; if it is, that gain is the most a real mechanism can give.
Stopped after a few minutes and corrected before any result was read: the ideal foot let go of the floor only once it was already unloaded, so in a 3-dog trial it still scuffed .36 of the forward swing (.51 without it) and was no upper bound. Added `"clear": "lift"`: the foot leaves the floor as soon as the leg starts forward. Both are now run against v0.17, same plan and same rule; the better of the two is the upper bound.
Result: lifting the foot does not make walking easier. 12 pairs per pace, 60 trials per leg and pace; positive = easier than v0.17:
| | calm, practised | calm, unseen | walk, practised | walk, unseen |
|---|---|---|---|---|
| lets go once unloaded | .04 ± .04 | −.33 ± .26 (one fall) | −.04 ± .04 | −.14 ± .05 |
| lets go at once | .01 ± .05 | −.19 ± .07 | −.31 ± .06 | −.43 ± .10 |
Scuffing did fall (calm .21 → .11 and .07; walk .39 → .27 and .06), braking barely changed at the calm walk (.09 in all three) and little at the ordinary one (.16 → .13, .14). The foot that lets go early takes less weight (p_mean .23 → .17 at walk) and the peak on the sound front leg rises 1.18 → 1.37: the touching foot is still carrying. By the rule no lifting mechanism is built; closed for level floor. Limits: all dogs started from gaits learned with v0.17 and had 8 rounds to adapt; the floor is flat, so catching on rugs, grass and steps is not answered here (planks were only an indication).
Pattern: a stronger elbow, a stronger swing band, other stops, a shorter leg, less weight and a lifted foot all failed to beat v0.17 in walking. Next is not another variant but the yardstick: the benchmark still scores by the old effort. New version with braking, the calm and the ordinary walk, then crouching and lying, which walking tests do not see.
### Lying down and getting up
72 attempts per leg (3 dogs, two sets, down in 1.0–1.6 s), with free joints and with stiff ones (friction .5, dirt and hair). Fell or did not get up:
| | free | stiff | load on the leg while going down (body weights) |
|---|---|---|---|
| v0.13 | 6 | 6 | .39 |
| v0.17 | 3 | 6 | .40 |
| v0.19 | 3 | 6 | .40 |
All three let the dog lie down and get up in 66–69 of 72; these differences are too small to rank them. The three failures of v0.17 are falls to the side in three different attempts. Resting weight on the leg .06 of the body. v0.17 and v0.19 were started from the walks of v0.17, v0.13 from its own; the first row of the first run mixed v0.13 with a part of v0.17 and was thrown away.
### Benchmark v6
Fixed before any score was seen: v5 scenes, limits and weights; braking costs energy; longer learning over all families of walks; five dogs. Two sets for none, v0.13, v0.17, v0.19. Rule: a version leads only if it is ahead on both sets by more than the spread between its dogs; falls are read separately.
Result of v6, 690 scenes per version, set 1 / set 2 (five dogs each):
| | none | v0.13 | v0.17 | v0.19 |
|---|---|---|---|---|
| total | 25.4 / 24.6 | 67.0 / 67.8 | **73.8 / 73.2** | 71.6 / 71.5 |
| falls when pushed sideways, of 60 | 16 | 1 | 2 | 2 |
| falls on a 20 mm plank, of 50 | 4 | 0 | 6 | 0 |
| falls lying down or getting up, of 120 | 0 | 11 | 6 | 6 |
- v0.17 leads v0.13 on both sets by more than the spread between dogs. Against v0.19 the lead (2.2 and 1.7) is within the spread: no winner. About three points of v0.19's loss come from "lie down", where a single early fall counts as full weight on the leg, although both fell 6 times. v0.17 stays the base.
- Planks: 6 against 0 is a finding made after looking, from few falls, four of them on the same two scenes with two dogs. To be repeated on new scenes before anything is concluded.
- Energy: no gain over three legs with any leg. At walking scenes the muscles save 12 % with v0.17 (1.321 → 1.162), braking takes .179 back. Mean braking force .038 body weight. The factor for braking comes from people, so the size of the loss is uncertain, its direction is not.
Guess: the braking is made in stance by the swing band, which pulls the leg forward while the foot stands. Lifting the foot did not lower braking at the calm walk, which fits. Plan, written before the run: v0.17 against a swing band of .75 and .5 strength, in pairs, 12 gaits, free gait, calm and ordinary walk, 8 rounds. Accept a weaker band if at one pace it is easier by more than two errors in unseen conditions, at the other not harder by more than two, and no more dogs drag the leg.
Result: the swing band is not the cause. Easier than v0.17 in unseen conditions: x.75 .02 ± .06 calm, −.04 ± .06 walk; x.5 .00 ± .05 calm, −.10 ± .08 walk. Braking .09 → .09 and .08 at the calm walk, .16 → .15 and .15 at the ordinary one. No falls in 60 each, dragging unchanged. The band stays.
Two guesses about braking (scuffing, swing band) were wrong, so the next step is a measurement: at what moment of the stride and at which shoulder angle the braking arises (`sim3d/brake_where.py`, known gaits, a hint only). In the same run the plank finding of v6 is repeated on 400 new walks per version (`bench/plank.py`); rule: a real difference only if above two errors counted over dogs.
Result of the measurement (known gaits, 36 trials per row, no relearning; net fore-aft force of the prosthesis per unit of its load, minus = brakes):
| | calm | walk |
|---|---|---|
| v0.17 | −.20 | −.25 |
| front stop −8 / 0 | −.19 / −.20 | −.24 / −.26 |
| no joint friction | −.20 | −.25 |
| no swing band | −.17 | −.34 |
| elbow band fixed on the axle | −.17 | −.32 |
| foot 15 mm back | −.16 | −.18 |
| foot 30 mm back | −.13 | −.16 |
The leg brakes through the whole stance and practically never pushes. A foot placed further back is the only change that lowers it at both paces with nearly the same load carried. Now the foot is 28 mm in front of the shoulder axle.
Planks repeated, 400 new walks each: v0.17 25 falls (per dog .062 ± .026), v0.19 1 (.003 ± .002), none 12 (.030 ± .030, all one dog). The difference v0.17 − v0.19 is .060 ± .026, 2.3 errors: passes the rule, narrowly; 10 of the 25 falls are one dog. The dogs of each version learned their own walks, so it may be the walk and not the leg. A point for v0.19, not yet proof.
Plan, written before the run: v0.17 against the foot 15 and 30 mm back, in pairs, 12 gaits, free gait, calm and ordinary walk, 8 rounds. Accept if at one pace easier by more than two errors in unseen conditions and at the other not harder by more than two, no more falls and no more dragging. The printed forearm is not redrawn yet, its weight is taken from v0.17. If accepted: draw it on the light parts of v0.19, check strength, collisions, standing and lying, then the full benchmark.
Result: a foot 30 mm further back is accepted. Positive = easier than v0.17, 12 pairs:
| | calm, practised | calm, unseen | walk, practised | walk, unseen |
|---|---|---|---|---|
| 15 mm back | .03 ± .03 | .00 ± .03 | .04 ± .03 | −.02 ± .11 |
| 30 mm back | −.01 ± .03 | −.03 ± .04 | .12 ± .05 | .17 ± .07 |
Braking .09 → .06 calm, .16 → .11 walk; peak on the sound front leg at walk 1.18 → 1.09; the body moves 46 → 40 mm. No falls in 60 each, dragging unchanged (1 of 12). The gain at walk is 2.5 errors with two variants at two paces tried, so it is not certain; the full benchmark on new conditions has to confirm it.
Next, v0.20: foot 30 mm back on the light parts of v0.19. The foot now stands 20 mm in front of the elbow instead of 50, so the same elbow band resists folding about 2.5 times more. Checked before the benchmark: collisions, strength, lying down, with the band as it is and at .7 and .5.
Result: v0.20 (foot 30 mm back, light parts) is rejected at the first check. Collisions and strength are fine (forearm 2.9 once, 2.2 for a million steps), but the dog cannot lie down: bad attempts of 72, free joints:
| foot back, mm | 0 | 8 | 12 | 16 | 20 | 24 | 30 |
|---|---|---|---|---|---|---|---|
| bad | 3 | 9 | 14 | 21 | 25 | 33 | 42 |
With the foot nearly under the elbow the leg stands like a post, takes .6 of the body weight, pushes the dog back and it falls to the side (40 of the 42 are falls). An elbow band at .7 and .5 does not help (39, 42). Moving the elbow back too: 15 mm 11 bad, 30 mm 72 bad; moving the crank with it is worse. There is no foot position that brakes less and still lets the dog lie down as well as v0.17. The foot stays 28 mm ahead of the axle; the braking is the price of a leg that folds. Not to be retried without a different folding principle. In the simulation the dog lies down straight and does not learn to help itself; a real dog may, but that is not counted on.
Next: planks, leg or walk. Plan, written before the run: v0.17 and v0.19 on the same 400 plank walks, once all with the walks learned with v0.17, once all with those of v0.19. If v0.19 falls less by more than two errors (paired by dog) on both, it is the leg, and v0.19 becomes the base, being also lighter and equal in the benchmark. If the falls follow the walks, it is the walk and no reason to switch.
Result: it is the walk. Falls of 400 on the plank:
| | walks learned with v0.17 | walks learned with v0.19 |
|---|---|---|
| leg v0.17 | 25 | 0 |
| leg v0.19 | 42 | 1 |
By the rule written before the run v0.19 does not become the base; v0.17 stays. With the v0.17 walks the light leg even falls more often (.105 +- .039 against .062 +- .026 per dog, not proven). The earlier "point for v0.19" on planks is withdrawn: it was the luck of which walk was learned.
Next: what the safe walks have in common. If it is one plain feature, it is worth teaching to the real dog and worth asking of the leg.
Which feature of the walk (one number at a time in the four falling walks, 160 passes each): 23 falls as learned, 0 with all numbers from the safe walks, 0 with only the moment of the left hind paw changed. But that moment was both earlier and later than the safe value in the falling walks, and safe walks have it just as different. That is not a feature of a good walk but a coincidence, and the reason was found: **the plank always lies at 1.6 m and the speed is always .55 m/s, so a walk always meets the plank at the same moment of its stride.** The error is in the test. "The walk decides" is withdrawn, and so are all earlier plank comparisons, including the plank scenes inside benchmark v6 (5 of the scenes; v6 is not changed, a fix goes into the next benchmark version).
Fixed test: `plank.py -spread`, the plank is moved evenly over one whole stride, 40 places per walk. Plan, written before the run: both legs with both sets of walks, and no prosthesis. Leg against leg is judged in pairs by walk over all 20 walks, difference over two errors counts.
Result with the plank spread over the stride, falls of 400:
| | walks learned with v0.17 | walks learned with v0.19 |
|---|---|---|
| leg v0.17 | 13 | 10 |
| leg v0.19 | 22 | 16 |
| no prosthesis, own walks | 5 | |
v0.17 falls less than v0.19 by .019 +- .009 per pass (20 walks in pairs, 1.99 errors): by the rule not proven, but the sign is now against v0.19. Walks: .011 +- .010, no difference. v0.17 stays the base; the plank gives no reason to change the leg or to teach a special walk. A prosthesis makes a 20 mm plank somewhat riskier (13 against 5, about two errors): the leg does not see it.
The same flaw is in the sideways push of the benchmark: always at 2.6 s, so always at one moment of the stride. The 16/1/2/2 falls of 60 are not relied on until this is repeated. Fixed test: `shove.py`, 12 moments of the stride, both sides, 45, 60 and 75 N for .12 s, 10 dogs with their own walks. Plan, written before the run: none, v0.13, v0.17, v0.19. Questions: does the prosthesis really help against a push (more than two errors against none), and to which side is v0.17 weak. That side is what the next change of the leg has to help.
Result, share of falls over all pushes (10 dogs, 72 pushes each):
| | all | 45 N to the missing side / other | 60 N | 75 N | against none |
|---|---|---|---|---|---|
| none | .297 +- .031 | .11 / .08 | .38 / .25 | .51 / .46 | |
| v0.13 | .193 +- .018 | .03 / .01 | .19 / .09 | .54 / .30 | -.104 +- .034 |
| v0.17 | .247 +- .031 | .05 / .03 | .25 / .17 | .57 / .41 | -.050 +- .033 |
| v0.19 | .154 +- .028 | .02 / .03 | .13 / .10 | .35 / .29 | -.143 +- .030 |
The benchmark (16 against 1-2 of 60) exaggerated the help of the prosthesis. For v0.13 and v0.19 it is there, for v0.17 it is not proven. The weak side is the side of the missing leg. v0.19 looks better than v0.17, but every leg has its own learned walks here, so leg and walk are mixed again.
Next, written before the run: v0.17 and v0.19 each with the walks of the other. If v0.19 is better by more than two errors in pairs over all 20 walks, it is the leg. A foot further to the side is not tried: it was tested and rejected before.
Result with swapped walks, share of falls: walks of v0.17: leg v0.17 .247, leg v0.19 .233; walks of v0.19: leg v0.17 .174, leg v0.19 .154. Leg against leg in 20 pairs: v0.19 better by .017 +- .010, 1.7 errors: not proven, v0.17 stays the base. The .093 seen before was mostly the walks. Single walks differ from .01 to .50, far more than legs, so future push tests must give both legs the same walks.
What the 40 walks have in common (falls against each of 17 features, within each design): right hind paw set nearer the middle falls more (r .46 for the 30 walks with a prosthesis), left hind paw stepping later falls less (r -.51), but luck alone gives up to .52 when 17 are looked at. So nothing is proven.
Check by changing the walks, written before the run: the ten walks of v0.17 on new pushes, right hind paw 15 mm further out, left hind paw .06 of a stride later, both, and as a control the right hind paw 15 mm nearer the middle. A feature counts if falls drop by more than two errors in pairs.
Result, share of falls, ten walks of v0.17 on new pushes: as learned .210; right hind paw 15 mm out .182 (-.028 +- .009, 3 errors); 15 mm in .267 (+.057 +- .015, 3.8 errors); left hind paw later .207 (-.003 +- .021, nothing); both .163 (-.047 +- .015). The width of the right hind paw is confirmed in both directions, the moment of the left hind paw is not. It is a feature of the walk, not of the leg: goes to the training plan as something to watch, not to the design. The topic of walks is closed.

## Vest pressure
The vest fails its own requirement: standing (41 N on the leg) the peak is 6.7 kPa against the guideline of 4.3 for lasting pressure, over 36 cm2. The place is the front lower edge on the breastbone, because the foot stands ahead of the chest and the shell dips forward. Strap tension (6.5-7.3 for 0-16 N), a bevelled edge (worse), a longer or wider shell (6.2-6.7) hardly matter. A pad that gets softer to the front does. Chosen: foam of full stiffness behind x = -80, falling evenly to .35 of it at the front edge: standing 4.1 kPa, step 9.9 to 6.4, bad lying down 26 to 15.5, nothing over 4.3 standing, vertical stiffness the same (35.4 N/mm), tilting 16 % softer (202 against 240 N m/rad). Price: pad and skin give 11.6 mm in the worst landing instead of 8.7, the pad is 14 mm, so nearly all of it. The chest is still a placeholder ellipsoid: this compares pads, it does not promise a pressure on the dog.
Check, written before the run: lying down (72 attempts, free and stiff joints) and walking in pairs, calm and walk. Accepted if nothing is worse by more than two errors.
Result: accepted. Lying down 3 and 7 bad of 72 (free, stiff) against 3 and 6 with the present pad. Walking, relearned in 12 pairs, new conditions: calm harder by .033 +- .040, walk easier by .047 +- .090, both no difference; no falls in 120. Foam that softens evenly cannot be bought, so next: two or three strips of different foam, or holes punched in the same foam; the peak standing must stay under 4.3 kPa also when the strips are 10 mm off and the foam is 20 % firmer or softer than ordered.
Strips: smooth softening gives 4.1 kPa standing; three strips .6 from x = -80 and .4 from x = -20 give 4.3 (step 6.6, bad lying 16.0), and up to 5.2 with strips 10 mm off and foam 20 % too firm twice over. The goal set before, under 4.3 with all errors, is **not met** by any of 32 cuts tried, nor by a pad of 18-26 mm at the front (worst 5.0-5.4), which would also need a new shell and cradle. Chosen all the same: three strips, 14 mm, because it costs nothing and takes a third off the peak; the foam is measured with a weight before cutting. In the worst landing of 165 N the front would be squeezed by 13.3 of 14 mm, that is flat; the landings of the simulation are mostly under 80 N.
**v0.21 = v0.17 with this pad.** Printed parts are the same. The benchmark cannot show the gain: its skin score is full from 5 kPa in walking.
Benchmark v6 of v0.21 (set 1 / set 2): 71.3 / 73.4 against 73.8 / 73.2 for v0.17; dog by dog -.4 +- .7, no difference. In set 1 the lying score lost 18.6 of 100 (1.9 points of the total) because one early fall sets "rest" to its worst value, the known artefact. Falls 13 of all scenes against 14. Skin peak in walking 4.3-4.6 to 3.2-3.5 kPa, highest moment 9.2 to 6.1-6.7. Lying with free and stiff joints 4 and 8 bad of 72 against 3 and 6: not a proven loss. v0.21 becomes the base for the pressure, not for the score.

## Joints against dirt and hair
Order: first how much extra friction the leg stands, then what protects it within that. Plan, written before the run: v0.21 lying down, 72 attempts each, with joint friction from 0 to 1 in the units of `joint_friction`; the limit is where bad attempts pass 6 of 72.
First sweep: bad 4, 4, 9, 7, 9, 8 of 72 for friction 0, .1, .2, .35, .7, 1 N m. That it stops mattering above .2 made no sense, so the friction itself was checked: with 3 N m the elbow still opened in .3 s under a band torque of .14 N m. **Joint friction in the simulation never held a joint, it only slowed it.** All earlier results "with stiff joints" (v0.13 6, v0.17 6, v0.19 6 of 72, and the pad tests) were too kind and are withdrawn. Fixed in `dog.py` (stiffer friction constraint), with its own check `sim3d/friction_check.py`. Without friction nothing changes, so benchmark v6 stands. The sweep is repeated.
Repeated with friction that holds (v0.21, 72 attempts each): 0, .02, .05, .1 N m all 4 bad; .2 N m 18 bad; .35 N m 42 bad. **The limit is .1 N m in each joint**, and beyond it the leg fails quickly. Reason: when fully folded the band opens the elbow with only .02 N m (.14 at 60 degrees), so a rubbing joint stays folded. Clean ball bearings are far below the limit; hair wound round an axle, a tight sleeve or a bent plate can pass it.
Consequences: a bench test with a weight, a check by the owner before every walk, and a loose sleeve instead of a tight one.
Next, written before the run: can the limit be raised by moving the fixed end of the elbow band (`biceps`), 5 and 10 mm in four directions, at friction 0 and .2. Worth drawing if bad attempts at .2 fall from 18 to 8 or fewer while those at 0 stay at 6 or fewer.
Result, bad of 72 at friction 0 / .2: now 4 / 18; end of the band 10 mm forward 2 / 0; 5 forward 2 / 3; 5 down 3 / 3; 10 down 0 / 0; 5 forward and 5 down 1 / 0. Backward or up is much worse. The press on the chest while lying also falls (mean .41 to .33-.35). The condition to go on is met several times over.
But these places also hold the straight leg less (torque .82 to about .70 N m), so the gain could be plain weakness, and walking could suffer. Next, before the run: the same places with the band made stronger until the straight leg is held as before, a control with the old place and a band of .85, friction 0, .2, .35.
Result, bad of 72 at friction 0 / .2 / .35, straight leg held as firmly as before: old place 4 / 18 / 42; old place, band .85: 4 / 10 / 33 (weakness alone helps little); 10 forward 0 / 1 / 69; 5 forward 5 down 0 / 0 / 38; **10 down 0 / 0 / 9**; 10 forward 5 down 0 / 14 / 70; 15 forward 0 / 72 / 71. Forward is a trap: it presses least while lying but then nothing opens the leg. Down wins everywhere.
**v0.22 = v0.21 with the end of the elbow band 10 mm lower and the band 1.24 times stronger.** The gain was found on the same 72 attempts for all, so it is confirmed on new ones. Plan: 1) parts, collisions, strength, band stretch; 2) lying on other dogs (walks of v0.21) at 0, .1, .2, .35; 3) walking in pairs against v0.21, calm and walk: accepted if not worse by more than two errors; 4) full benchmark.
v0.22 as drawn fails two hand checks: with the leg fully folded and swung forward the band pulls the elbow the wrong way (-.17 N m, v0.21 0.00), and the seat of the shoulder axle in the mount falls to 1.3 of the required 2 (twist 6.4 N m, limit 4.1); the band stretches 2.5 times instead of 2. And the explanation given above was wrong: the lower place opens the folded elbow less, yet fails less, so most failures must be falls on the way down, not a leg that stays folded. The lying test did not tell them apart.
New test `bench/reopen.py`: falls and "stays folded" apart, plus the leg let go folded in the air. Search over places of the band end and band softness, only where the twist is at most 4.1 N m and the stretch at most 2.4. To be chosen: opens in the air at .1 N m or more, and the fewest failures at friction 0 and .2.
Result: nearly every failure is a fall on the way down; "stays folded" is 0-2 of 72 everywhere, and in the air gravity opens every variant up to .2-.3 N m of friction. So friction hurts because a stiff leg does not give way when the dog goes down. Places that pass the hand limits and fail least (friction 0 / .2): 6 forward 2 down, soft band 1 / 0; 6 forward 1 up, stiff band 2 / 2; the same, soft band 0 / 3; 3 forward 2 down, stiff band 2 / 2. v0.21: 3 / 17.
They were picked among 15 places on the same 72 attempts, so now 144 new attempts at friction 0, .1, .2, .35 for these four and v0.21. Rule, written before the run: fewest failures over 0-.2 together, among those that do not collapse at .35 (at most half of v0.21) and that open in the air at .2.
Result on 144 new attempts, failures at friction 0 / .1 / .2 / .35: v0.21 9 / 11 / 18 / 75; 6 forward 2 down soft 2 / 2 / 4 / 99; 6 forward 1 up stiff 4 / 5 / 7 / 82; 6 forward 1 up soft 2 / 3 / 8 / 86; **3 forward 2 down stiff 4 / 5 / 7 / 14**. By the rule the three "6 forward" places drop out: at .35 the leg stays folded in half of the attempts. At 0-.2 they are not worse than the winner, so the choice rests on the reserve against dirt.
**v0.22 = v0.21 with the band end 3 mm forward and 2 mm down, and a stiffer band.** The first drawing (10 down) is dropped. Next: parts, collisions, strength; walking in pairs against v0.21, calm and walk, accepted if not worse by more than two errors; full benchmark.
v0.22 parts: collisions 0; axle seat in the mount 2.0 (v0.21 3.1, required 2: no reserve left), all other parts 2.7 or more; band stretch 1.8 times (v0.21 2.0). Weak point: fully folded and swung forward the band pulls the elbow the wrong way by up to .13 N m (v0.21 0.00). In the simulation gravity still opens the leg in the air at .3 N m of friction, but a dog lying on its side gets no such help: not tested. To be tested before v0.22 becomes the base. Walking in pairs is running.
Walking in pairs, 12 gaits learned on the old leg: v0.22 is worse. Calm: practised -.061+-.025, unseen -.144+-.066 (2.2 errors); walk: practised -.156+-.033 (4.7 errors, 0 of 12 pairs), unseen -.110+-.070. No falls. The elbow folds less while walking (21 against 27 degrees). **By the rule v0.22 does not pass.**
The test was incomplete: `paired.py` asks for starts in equal numbers from both legs, and all 12 were learned on the old one, which favours it. Second half, rule written before the run: 12 gaits learned from scratch on v0.22, same seeds, each pace; pairs v0.22 / v0.21 / "new place, old softness" (stretch 14.56 mm, tells the place from the stiffness). The verdict is taken on the two halves together, 24 pairs, same limit: worse by more than two errors in the unseen conditions or in practice at either pace = rejected. No third half.
Lying on its side (weight of the leg does not help), leg let go fully folded: v0.21, v0.22 and "place only" all open up to .1 N m of friction, the same as the limit already set for the joints. So the wrong-way pull of v0.22 when folded is no obstacle.
Second half (12 gaits learned on v0.22 itself) and both together, 24 pairs, v0.22 easier than v0.21: calm practised -.025+-.031, unseen -.058+-.052 (unproven); walk practised -.111+-.034 (3.3 errors worse), unseen -.330+-.160 (2.1 errors worse, 2 falls of 60 in the second half against 0). **v0.22 rejected** by the rule written before the run: it loses at the walk even with its own gaits. "Place only" with the old softness is no better at the walk (second half only: practised -.161+-.085, unseen -.137+-.132), so softening the band does not rescue the place.
Decision: v0.21 stays the base, the band end stays where it is; the topic is closed. The price: with stiff joints v0.21 fails more often while lying down (18 of 144 at .2 N m against 11 at .1), so the limit of .1 N m must be kept by sealed bearings, a loose sleeve and the daily check, not by the band.

## Benchmark v7, 2026-12-27
v0.21 released. Two flaws of v6 are fixed: planks and shoves now come at moments spread over the stride (10 and 12 per dog instead of 5 and 6), and one early fall no longer sets "rest" to 9. Limits, weights and learning are the same, so the dogs of v6 walk again without new learning (`-walks 6`); scenes that did not change must give the same numbers, this is the check of the change.
Versions: no prosthesis, v0.13, v0.17, v0.19, v0.21, both sets. Written before the run: the base changes only if another version leads v0.21 on both sets by more than the spread between dogs. Expected: v0.17, v0.19 and v0.21 stay equal.
Result, mean of 10 dogs: v0.13 70.4+-.5, v0.17 74.0+-.6, v0.19 74.2+-.6, v0.21 73.7+-.7; no prosthesis 26.0 and 25.5. Check of the change: of 2900 scenes that did not change 2899 are identical, one differs in the sixth digit and gives the old number when repeated. By the rule the base stays v0.21; v0.13 is behind, the other three are equal, as expected. Falls in planks per dog 0-10 %, no version stands out.
Seen in the groups: "energy" is 0 for every version (at the walk of the benchmark the prosthesis does not save strength compared with three legs), "relief of the sound legs" about half, "first steps" about 44, lower than without the prosthesis (53). Changing sizes no longer moves the total: v0.17, v0.19 and v0.21 cannot be told apart. The next gain must come from another place.
Next: metal parts weigh nothing in the simulation, though they are about 110 g of about 695. First the honest weight, then the rest.

## Honest weight, 2026-12-27
In the simulation the chest carried a rough .235 kg and the metal weighed nothing. New option `full_weight`: cradle, shell and pad by their drawings, axles, pins, cranks, bearings, screws, and 60 g for the straps (a guess). Plan, written before the run: v0.21 against v0.21 with full weight; lying, 72 attempts at friction 0 and .1; pairs at calm and walk, 12 gaits learned with the light leg (a small favour to the light one). If the difference is under two errors everywhere, the option is switched on for the next versions without a new benchmark number and old results stand; if not, benchmark v8 with full weight and every version again.
Result: full weight is 767 g against 517 in the old simulation (chest 424 / 235, upper link 90 / 52, forearm 126 / 104, foot the same). Lying, failures of 144 at friction 0 / .1: old 10 / 10, full 11 / 13: equal. Calm: no difference (-.015+-.040, unseen -.017+-.046). Walk: practised worse by .163+-.049 (3.3 errors), unseen by .256+-.140 (1.8). **By the rule: from here on full weight, benchmark v8.** Old comparisons between v0.17, v0.19 and v0.21 were made with too light a leg; the dogs of v6 have to learn anew.
Before the long benchmark two questions, one run, all with full weight unless said: which grams cost more (metal only on the chest / only on the leg), and is the lighter v0.19 better now that weight counts. Starts: 6 gaits learned on the leg of v0.17 and 6 on v0.19, calm and walk. Written before the run: v0.19 with the pad of v0.21 becomes the candidate v0.23 if it is easier by more than two errors at one pace, unseen conditions, and not worse by two at the other; else the lighter leg is closed.
Result, 12 pairs, easier than v0.21 (all with full weight). v0.19: walk practised .196+-.063 (3.1 errors), unseen .079+-.147 (.5); calm practised -.009+-.032, unseen .045+-.062 (.7). Metal only on the chest: walk practised .083+-.060, unseen .145+-.067 (2.2), calm none. Metal only on the leg: walk practised .124+-.068, unseen .113+-.090 (1.3); calm unseen .077+-.050 (1.5). No falls in 60 for any.
**By the rule the lighter leg is closed**: the gain of v0.19 at the walk is seen only in the practised conditions. No v0.23 from it, no repeat. Grams on the chest and on the leg cost about the same, no place stands out, so weight is to be saved wherever it is cheap. v0.21 stays the base. Next: benchmark v8, no prosthesis (gaits of v7) and v0.21 learned anew, both sets.

## Benchmark v8, 2026-12-27
Result (set 1 / set 2): no prosthesis 26.0 / 25.5, v0.21 72.9 / 73.9; mean of 10 dogs 73.4+-.5 against 73.7+-.7 in v7. The dogs learned anew, so this is not a paired comparison; the total does not show the cost that the pairs showed at the walk. Weak groups stay the same: energy 1.3 / 0, first steps 40 / 41 (without prosthesis 53 / 52), light 25.6. Note: "light" counts only the printed parts (585 g), not the full 767 g; it compares versions, it is not the weight on the dog. v0.21 with v8 is the reference for the next versions.

## Sleeve over the joints
Plan, written before the calculation: from the drawings, for every position of shoulder (-16..38) and elbow (0..67), the length of a taut thread along the front and the back between the two edges of the sleeve. The cloth must be longer than the longest one, then it never pulls. Compared with a stretch sleeve, which would be tight. Condition: at most .03 N m from the sleeve in each joint, a third of the .1 N m limit, the rest is left for bearings and dirt.
Result (`cad/sleeve.py`; sleeve from the rim of the mount, z = 285, to the forearm, z = 150). Back: 154 mm standing, 203 at most (leg forward, elbow folded). Front: 144 standing, 171 at most (leg back, elbow straight), 53 when folded. Tight sleeve of sport knit: up to .15 N m in the shoulder and .06 in the elbow, over the condition; neoprene 2 mm: 1.5 and .56, out of the question. Loose cloth that never pulls: .02 N m at most even soaked, condition met. Stiffness of the knits, friction of cloth (.5) and weight of the soaked cloth are assumptions.
**Chosen: loose bag of thin nylon, back 215 mm, front 180 mm**, held by hook-and-loop on the mount and by an elastic edge on the forearm, below the joint, so nothing elastic crosses a joint. Not covered by the calculation: about 12 cm of cloth gathers in the crook of the folded leg and may be nipped by the stop or the band. That is for the bench test. The simulation is not run again: .02 N m is inside the range (0-.1) where lying did not change.

## Grip of the sole
Question: is a rubber pad under the printed TPU foot worth it, or does more grip trip the leg. In the simulation `grip` multiplies the friction of the prosthesis foot only; the other paws stay as they are. Values .7 (bare TPU, worse than a paw), 1 (now), 1.3 and 1.6 (rubber). Plan, written before the run, v0.21 with full weight: lying, 144 new attempts, joint friction 0 and .1; walking in pairs against grip 1, calm and walk, 12 starts, grip .7, 1.3 and 1.6.
Rule: a grip is worse if it fails in lying more than two errors of the difference more often, or is harder by more than two errors in unseen conditions at either pace. The sole is to be made for the range in which nothing is worse; within it more grip is preferred only if it is easier by more than two errors at one pace. If .7 is no worse, the bare TPU foot stays and no pad is added.
Result, lying, failures of 144 at joint friction 0 / .1: grip .7 0 / 3, grip 1 11 / 13, grip 1.3 39 / 40, grip 1.6 64 / 62. **A sole that grips more trips the leg on the way down: 1.3 and 1.6 are rejected by the rule, no rubber pad.** Less grip than a paw removes almost all failures (3 against 24 of 288, about 4 errors).
Walking: mistake in the run. Only 6 of the 12 starts were used; `paired.py` silently dropped the six gaits labelled v0.19, because v0.19 was not among the compared legs. Six pairs: grip .7 at the walk practised .179+-.082 easier, unseen -.002+-.097; calm .039+-.065, unseen .111+-.123; grip 1.6 at the walk harder by .269+-.112 unseen. Not enough for a verdict on .7.
Again, on all 12 starts (the first six are the same and must give the same numbers), written before the run: grip .5, .7, .85, both paces; lying for .5 and .85 on the same 144. The verdict on .7 is taken on the 12 pairs by the rule above; .5 and .85 show how wide the good range is. An old test with an earlier leg lost 11 points of the benchmark at .5, so the lower end matters. If .7 passes: full benchmark v8 with it (turns, slopes, slippery floor, shoves), and the sole gets a target range of friction to be measured on the printed foot. `paired.py` now stops when starts are dropped.
Result, lying, failures of 144 at joint friction 0 / .1: grip .5 0 / 0, .7 0 / 3, .85 4 / 9, 1 11 / 13. Walking, 12 pairs, unseen conditions, easier than grip 1: walk .5 .142+-.107, .7 .267+-.089 (3.0 errors), .85 .236+-.079 (3.0); calm .5 **-.259+-.080 (3.2 errors worse)**, .7 -.019+-.063, .85 -.034+-.086. No falls. So .5 is too slippery for a calm walk, .7 and .85 pass, by the rule .7 is taken further.
Check that failed: the first six starts did not repeat the numbers of the first run. Cause: the learning library draws from one global stream of random numbers, so the legs of one run never had the same random numbers, contrary to what `paired.py` promised, and results moved with the number of legs compared. Earlier results are not biased by this, only noisier than they had to be, and the errors were computed from the real scatter, so verdicts stand. But legs compared in one run share one unchanged leg, whose luck enters all their results. Fixed: every start has its own stream; a leg against itself now gives exactly 0, with two and with three legs.
Averaging both runs for the six repeated starts, .7 at the walk is easier by about .22+-.08 unseen: the verdict holds.
Because the tool was changed, .7 is compared once more, 12 pairs, both paces. Written before the run: .7 goes on if it is not worse by more than two errors at either pace; "easier at the walk" is claimed only if it exceeds two errors again. Then benchmark v8, both sets, as **candidate v0.23 = v0.21 with a sole of grip .7**. It becomes the base if its total is not lower than that of v0.21 by more than the error of the difference in either set, and stays_up on slippery floor, slopes and shoves is not lower.
Result with the corrected tool, 12 pairs, .7 easier than 1: walk practised .091+-.065, unseen .084+-.112 (.8 errors); calm practised .015+-.035, unseen .164+-.077 (2.1). Not worse anywhere, passes. "Easier at the walk", seen before at 3 errors, is **not confirmed** and is not claimed; the 2.1 at calm was not predicted either. What stands is the lying.
Benchmark v8, v0.23 (set 1 / set 2): total 74.0 / 74.2 against 72.9 / 73.9; lying 99 / 99 against 90 / 92, first steps 45 / 45 against 40 / 41. But shoves: 5 falls of 120 against 0, slippery floor 1 of 40 against 0. **By the rule v0.23 does not become the base.**
Is it the sole or the walks these ten dogs happened to learn? Written before the run: the same walks with soles of grip .7, .85 and 1, on the walks of v0.21 and on those of v0.23 (20 dogs); shoves of 45 and 60 N at 12 moments, both sides; straight walking on floors of friction .35, .3 and .25, 12 disturbances. Falls are compared dog by dog, all 20 together. A sole that falls more by over two errors in either test is rejected. If .7 is rejected and .85 is not, .85 becomes the candidate and goes through benchmark v8. If .7 is not worse, the falls in the benchmark were the walks, and v0.23 becomes the base; this overrides the rule above and is said openly.
Result, same walks. Shoves of 45 and 60 N: on the walks of v0.21 grip .7 falls .002+-.011 more often than 1, on those of v0.23 .006+-.022 less: no difference. Slippery floors: no falls on the walks of v0.21 with any sole; on those of v0.23 grip .7 fell in .8 / 2.5 / 9.2 % on floors of .35 / .3 / .25, grip 1 never, .85 in 1.7 / 0 / 1.7 %; all from one dog of 20, so dog by dog .021+-.021, one error. The falls in the benchmark came from the walks, not from the sole.
**v0.23 is the new base.** The benchmark rule said no; it is overridden by the test on equal walks, as announced before that test. What it is better in: lying down (3 failures of 288 against 24). What is not proven: easier walking. What stays a risk: one walk fell on a very slippery floor with .7 and hardly with .85, so the target for the sole is a range, .7-.85 of a paw. In the simulation a paw has friction .7 on an ordinary floor, an assumption, so the foot should have .5-.6. Dry printed TPU 95A was measured at .50 as the lowest of several fillings (Technologies 2026, 14, 536, read only as an abstract); wet floors and dog pads: no number found. To be measured on the printed foot with a tilted board.

## First steps, 2026-12-27
Where the low score comes from: in these scenes the dog keeps its three-legged walk. Effort 4.00 without a prosthesis, 4.46 with v0.21, 4.28 with v0.23; it goes slower (.41 against .47 m/s) and nods more (6.3 against 4.3 degrees), because the foot meets the floor at the wrong moment. After learning the order turns round: 3.59 against 4.10. So this is a matter of getting used to it, not of the final shape. Question: is there a temporary setting of the same leg (spacer, softer bands) for the first weeks.
Plan, written before the run (`bench/first.py`, 10 dogs, 6 disturbances each): leg 5, 10, 15 mm shorter and 5 longer, elbow band .8 and .6, swing band .5 and 1.5. The best one is repeated with 12 new disturbances per dog and with lying down (144 attempts, two frictions). Taken into `docs/adaptation.md` if it is easier than v0.23 by more than two errors on the new ones, with no more falls, and lying does not get worse by two errors.
Result, effort of the first steps against v0.23 (minus = easier): 5 mm shorter -.055+-.032, **10 shorter -.149+-.049**, 15 shorter -.131+-.056, 5 longer +.069+-.028; elbow and swing bands no effect. On 12 new disturbances per dog 10 mm shorter: -.128+-.045 (2.8 errors), no falls; still harder than three legs (+.169+-.050, v0.23 +.297+-.033). Lying on 144 new attempts, failures at friction 0 / .1: 10 shorter 0 / 0, v0.23 1 / 5. **Passes: the first weeks go with a leg 10 mm shorter.** It takes away about two fifths of the extra effort, not all of it.
The spacer is only 6 mm thick, so 10 mm cannot be taken out of the present parts: the forearm has to be 10 mm shorter and the everyday spacer 16 mm.
Next question, written before the run: should the leg stay short for good. An old test found a shorter leg no better, but with too light a leg, a grippier sole and the uncorrected tool. Pairs, 10 shorter against v0.23, 12 starts, calm and walk. If it is not worse by more than two errors at either pace, unseen, the short leg goes through benchmark v8 as a candidate; if worse, the length changes after the first weeks.
Result, 12 pairs, 10 mm shorter against v0.23: walk practised -.003+-.080, unseen easier by .171+-.099 (1.7 errors); calm practised harder by .363+-.061 (5.9), unseen **harder by .365+-.089 (4.1)**. **By the rule the leg does not stay short.** Before drawing two spacers one gap: the first steps were tested only at .5 m/s, while the first days go at a calm walk, just where the short leg hurts the trained dog. Written before the run: first steps at the calm pace and slower (.35 and .25 m/s), 5 and 10 mm shorter, 12 new disturbances. The short spacer is made only if it is easier by more than two errors at .35 too, or no worse there; if it is harder at .35, it is dropped.
Result, 12 new disturbances per dog, against v0.23 (minus = easier): .35 m/s 5 shorter -.048+-.032, 10 shorter -.086+-.043 (2.0 errors, just at the limit); .25 m/s -.084+-.026 and -.117+-.034 (3.4). No falls. Not harder anywhere, so by the rule the short leg is made, for the first weeks only.
How: not with a spacer. With the forearm cut for a 16 mm spacer the foot bolt would sit 1 mm from its edge. Instead a second forearm, 10 mm shorter (`cad/short_forearm.py`, 99 g); foot, 6 mm spacer, elbow axle and bands are moved over. Collisions 0 in 26 positions, both stops work. Same sections and a shorter arm, so stresses are not higher; no separate strength run. Standing and shoves with the short leg were not tested.
When to change over cannot be read from the simulation: the sign is that the dog puts the leg down at every step by itself.

## Energy: where the saving goes, 2026-12-27
Walks of benchmark v8, 10 dogs. The muscles of the three sound legs need 1.14 with v0.23 against 1.32 without a prosthesis, 14 % less. But the prosthesis brakes with .037 body weights on average, which the sound legs have to push back: .17, and the total is 1.31. The whole saving is eaten by braking. (The price of braking, 4.7 per body weight, is taken from people walking and is uncertain.) Braking comes from the foot standing 28 mm ahead of the shoulder axle.
Moving the foot back was rejected as v0.20 because the dog could not lie down (42 of 72 for 30 mm). That was with a sole of grip 1; the sole of .7 removed nearly all those failures, which is a new reason to test it. Written before the run: foot 10 and 20 mm back, elbow band as it is and weakened so that the leg folds at the same load (x .8 and x .6), lying on 144 new attempts, friction 0 and .1. Those with no more failures than v0.23 plus two errors go to pairs, calm and walk, 12 starts; the best one unseen is a candidate if it is easier by more than two errors at one pace and not worse by two at the other, then benchmark v8.
Result, lying, failures of 288 (friction 0 and .1 together): v0.23 2, 10 back 10 (2.3 errors more, out), **10 back with the elbow band x .8: 2, passes**, 20 back 27 and 37 with the weak band, out. Resting takes a little longer pressed (.080 against .061). Pairs are running for "10 back, band .8" only.
Result, 12 pairs, "10 back, band .8" easier than v0.23: walk practised -.104+-.091, unseen -.042+-.107; calm practised -.037+-.026, unseen -.059+-.046. No falls. Braking falls a little (.10 to .08 at calm), but the leg also carries less. **Not easier anywhere: rejected, the foot stays.** All starts were gaits of the present leg, which favours it a little, but a second half could not turn this into a gain of two errors, so it is not run. Braking is not removed by moving the foot or, from earlier tests, by the swing band.

## Faster paces with the new sole
Do-no-harm check, written before the run: v0.23 against v0.21 (grip .7 against 1), pairs, trot 1.5 and run 2.2 m/s, starts from gaits learned with v0.17 (same shape) and, for the run, new ones. Harder by more than two errors unseen, or more falls: a warning goes into the adaptation guide and the lower limit of the sole's friction is reconsidered.
Result, 12 pairs, v0.23 against v0.21: trot practised -.021+-.155, unseen -.132+-.164, falls 2 and 1 of 60: no difference shown. Run practised -.573+-.650, unseen **-1.249+-.605 (2.1 errors harder)**, falls 32 against 25 of 60. The rule is met for the run: a warning goes into the guide. All starts were gaits of v0.21, which favours it, and new gaits for the run were poor (the dog falls about every second time with either leg), so the size of the difference is uncertain.
Lower limit of the sole's friction reconsidered: it stays. A grippier sole fails lying down (24 of 288 against 3), which happens every day; running is not allowed with either leg. No repeat with other starts: it would not change this decision.

## Shoves with the current leg, full weight
Written before the run: none, v0.21, v0.23, 10 dogs each with its own walks of benchmark v8, 12 moments of the stride, both sides, 45 and 60 N, new disturbances (seed 90000). Questions: does v0.23 protect against a shove better than no prosthesis (more than two errors), and is the side of the missing leg still the weak one. If v0.23 is not better than none, that becomes the next thing to improve; if it is, the topic is closed, because a foot further out was already tested and rejected. A first try with 9 moments ran out of its 4.5 minutes and gave no numbers.
Result, 480 shoves per leg, share of falls: none .208+-.031, v0.21 .077+-.028, v0.23 .081+-.022. v0.23 against none -.127+-.043 (3.0 errors): it protects. By side, v0.23: towards the missing leg .03 at 45 N and .17 at 60 N, the other way .04 and .08; none .17/.37 and .07/.23. The side of the missing leg is still the weaker one at 60 N, but there the falls are halved. By the rule the topic is closed. Every leg has its own learned walks, so this is leg and walk together, which is what a dog would have.

## Energy: closed for now
Tried against braking: foot 30 and 10 mm back, weaker and stronger swing band, other rear stops, a foot lifted higher, less weight. None made walking easier without spoiling lying down. The net saving stays about zero, and its size hangs on a factor measured on people. In walking no version has been proven easier than v0.17; later versions gained in pressure of the vest, lying down and first steps.

## v0.24: the leg could not be assembled, 2026-12-27
Found while writing the assembly guide: the shoulder axle was round at both ends and flat in the middle, the hole in the cradle is flat, so it could not be pushed in from either side. All versions with the fixed crank have this fault. Nothing checked it: collisions, strength and motion were tested with every part already in its place.
New check `cad/assemble.py`: every part is pulled out of its place in 8 straight directions against what is there when it goes in. Control: the old axle is reported as stuck. Of 20 steps only the axle failed; the foot bolt was also drawn .7 mm below its hole.
Change: flats along the whole axle, sleeves beside the bearings, screws M4 with washers in the ends of both axles, a 14 mm hole in the cradle for the inner screw. After it: all steps free, collisions 0, a screwdriver reaches all 8 vest screws. Strength of the cradle under the recorded loads of both sets: once 5.4 and 8.4 -> 4.4 and 5.1, a million steps 5.0 -> 3.3 and 3.2, target 2. Other printed parts unchanged. The benchmark is not repeated: shape, springs and printed weight (585 g) are the same; four screws, washers and sleeves add a few grams.


## Is there anything left to find? 2026-12-31
Changing sizes of the present scheme is finished: since v0.17 no version has been proven easier in walking. Two questions of another kind are still open.
1. **A rocker foot.** The leg brakes through the whole stance because the foot stands ahead of the shoulder. Moving the foot spoiled lying down. A curved sole rolls: the point of contact travels under the leg while it swings back, and the foot itself stays where it is. Never tried here.
2. **Do the conclusions hold for another dog?** Everything was found on one body: 14 kg, one height, one chest, one stiffness of the foot. If the advantage over three legs vanishes with a dog 15 % lighter or heavier, or with a foot 30 % softer or stiffer, the concept is not ready to be adapted to real measurements.

Plan for 1, written before the run: the bottom of the sole as an arc of radius 60, 100 and 160 mm, lowest point and length as now. Lying first, 144 new attempts, friction 0 and .1: at most two errors more failures than v0.24. Those that pass go to pairs, walk and calm, 12 starts. Accepted for drawing only if easier than v0.24 by more than two errors unseen at one pace and not harder by two at the other. If none passes, the foot stays flat and braking is not taken up again before tests on a real part.
Correction before any result: the present sole is not flat, its outline already has a radius of roughly 50 mm behind and 90-130 in front. So the question becomes whether a rounder or a flatter one is better: one arc of radius 45, 90 or 200 mm from x = 6 to 60, same number of contact points. Rules as above. Compared with v0.23, whose sole, springs and walks are those of v0.24. The first start stopped at once, for lack of walks filed under v0.24, and gave no numbers.
Result, lying, failures of 288: v0.23 4, radius 45 mm 6, 90 mm 7, 200 mm 15 (2.5 errors more, out). 45 and 90 went on to pairs.
Result, 12 pairs, easier than v0.23: radius 45 walk practised .045+-.087, unseen .190+-.118 (1.6 errors); calm practised .004+-.029, unseen -.059+-.051. Radius 90 walk practised .025+-.073, unseen -.307+-.328, 2 falls of 60 against 0; calm practised .017+-.031, unseen .033+-.056. Braking .16 -> .15 and .14 at the walk, unchanged at calm (.10). **Neither passes two errors: the sole stays as it is, and braking is not taken up again before a real part.** The 1.6 errors of radius 45 are not repeated: calm shows nothing in the same direction, and the rule was set beforehand.

Plan for 2, written before the run (`bench/otherdog.py`): v0.23, not retuned, against no prosthesis, walk and calm, 12 gaits each, 6 rounds of practice in the changed conditions, judged on new ones. Changes: dog 15 % lighter and heavier, foot .7 and 1.4 of its stiffness, vest and flesh .6 and 1.5, leg 10 mm too long and too short.
Reading: help = effort without the leg minus effort with it. A change is **dangerous** if the help is gone (zero or less) at either pace, or if the dog falls in more than 5 of 60 while without the leg it does not. No dangerous change: the concept holds for errors of this size and v0.24 is the final computer model. A dangerous one: this number has to be measured on the real dog or the leg has to be made insensitive to it, and that is the next work. With 8 changes at 2 paces one or two may look bad by chance, so a dangerous one is repeated with other random numbers before anything is concluded.
Not covered: another height or shape of chest, which needs a new drawing.

Result, help of v0.23 (effort without the leg minus effort with it, 12 gaits each, new conditions):

| | walk | calm |
|---|---|---|
| as assumed | .31+-.13 | .72+-.08 |
| dog 15 % lighter / heavier | .25+-.11 / .39+-.07 | .66+-.09 / .71+-.09 |
| foot .7 / 1.4 | .33+-.13 / .28+-.09 | .64+-.08 / .65+-.09 |
| vest .6 / 1.5 | .37+-.11 / .24+-.12 | .66+-.08 / .70+-.11 |
| leg 10 mm long / short | **.12+-.10** / .37+-.10 | .43+-.15 / .36+-.10 |

No falls in any. The peak on the sound front leg drops from about 1.5 to 1.17-1.28 body weights at the walk and .92-1.09 at calm. **No dangerous change. By the rule the concept holds for errors of this size, and v0.24 is the final computer model.**
The weakest is the length: with a leg 10 mm too long the help at the walk is not proven (1.2 errors), at calm an error of 10 mm either way costs up to half of it (.43 and .36 against .72). Weight, foot and vest shift the help by less than its error. So the length is the size to get right.
Limits: one change at a time, never several together; walking only, not lying down, shoves or first steps; all rows start from the same 24 gaits, so they are not independent confirmations; the price of braking in the effort comes from people; same height and chest throughout.
